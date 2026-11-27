import unittest
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from formats import ini
import v155_offline_draft as mt
import promote_v155_machine_draft as promote
import v155_compose_glossary as composition
import audit_v155_machine_quality as quality
import nzqq_tr as tr
from formats import catalog
from collections import Counter


class MTUtilityTests(unittest.TestCase):
    def test_lossless_source_split(self):
        strings=[
            "道具{ItemName}可用%d次<br><font size='12'>已领取</font>",
            "武装伤害+$num$%\\n附加伤害",
            "<b>你好</b>\\\\n　高级商店　",
            "1.每次抽取消耗1枚钥匙。2.可获得附加奖励。"*40,
            "①碎片不足；②购买后可升级；③收益到账。",
            "A" * 120 + "角色" + "B" * 200
        ]
        for src in strings:
            chunks=mt.split_source(src)
            self.assertEqual(src,"".join(s for _,s in chunks))
            self.assertTrue(all(not ini.HAN.search(s) for k,s in chunks if k=="literal"))
            self.assertTrue(all(len(s)<=115 for k,s in chunks if k=="translate"))

    def test_compose_preserves_markup_and_runtime_markers(self):
        src="<font color='#ffffff'>你好{PlayerName}%d</font><br>剩余2次"
        parts=mt.split_source(src)
        cache={s:("Hello " if "你好" in s else "Remaining 2 uses") for k,s in parts if k=="translate"}
        result=mt.compose(parts,cache)
        self.assertIn("{PlayerName}%d</font><br>",result)
        self.assertTrue(mt.validate(src,result).startswith(("structurally_valid","catalog_numbers")))
        self.assertEqual(mt.validate(src,result),"structurally_valid_machine_draft")

    def test_validation_rejects_untrusted_model_breakage(self):
        self.assertEqual(mt.validate("消耗{ItemName}","Use something"),"catalog_format_tokens")
        self.assertEqual(mt.validate("翻译中文","Translated 中文"),"chinese_residual")
        self.assertEqual(mt.validate("2次获得3个","3 received 2 times"),"catalog_numbers")
        self.assertEqual(mt.validate("你好",""),"no_translation")

    def test_readonly_escaped_text(self):
        s=r"  提示\n角色: %s  "
        parts=mt.split_source(s)
        cache={x:"Hint" if "提示" in x else "Character" for k,x in parts if k=="translate"}
        out=mt.compose(parts,cache)
        self.assertTrue(out.startswith("  Hint"))
        self.assertTrue(out.endswith("  "))
        self.assertIn(r"\n",out)
        self.assertIn("%s",out)

    def test_machine_audit_does_not_promote_existing_or_unsafe_sources(self):
        sources=["测试新的合成台","受保护的参数{PlayerName}","道具AK47单次奖励"]
        queue={"entries":[
            {"source":x,"classification":"missing",
             "priority":"localization","occurrences":1}
            for x in sources
        ]}
        drafts={"entries":[
            {"source":sources[0],"english":"Test new crafting bench"},
            {"source":sources[1],"english":"Protected parameters"},
            {"source":sources[2],"english":"Single item reward"}
        ]}
        accepted,review,rows,count=promote.audit(queue,drafts)
        self.assertEqual(list(accepted),[sources[0]])
        self.assertEqual(count["content_format_tokens"],1)
        self.assertEqual(count["changed_identifier"],1)
        self.assertEqual(len(review),2)

    def test_machine_promotion_requires_english_text(self):
        src="罕见新标签"
        queue={"entries":[{"source":src,"classification":"missing",
                           "priority":"localization","occurrences":1}]}
        draft={"entries":[{"source":src,"english":"123"}]}
        accepted,review,full,status=promote.audit(queue,draft)
        self.assertFalse(accepted)
        self.assertEqual(status["no_english_text"],1)
        self.assertEqual(len(review),1)

    def test_safe_numeric_formatting_repair(self):
        self.assertEqual(promote.repair_safe_formatting("掉落5次","Drop five times"),
                         "Drop 5 times")
        self.assertEqual(promote.repair_safe_formatting("获得1000金币","Gain 1,000 gold"),
                         "Gain 1000 gold")
        self.assertTrue(ini.valid("掉落5次",
                                  promote.repair_safe_formatting("掉落5次","Drop five times")))

    def test_composed_exact_source_safety(self):
        known={"神剑":"Divine Sword","大弹夹":"Extended Magazine"}
        self.assertEqual(composition.candidates("神剑（3天）",known),
                         [("exact_base_duration","Divine Sword (3 days)")])
        self.assertEqual(composition.candidates("神剑（1天）",known),
                         [("exact_base_duration","Divine Sword (1 day)")])
        self.assertEqual(composition.candidates("神剑换肤卡",known),
                         [("exact_base_suffix","Divine Sword Skin Card")])
        self.assertEqual(composition.candidates("大弹夹3级",known),
                         [("exact_base_level","Extended Magazine (Level 3)")])
        self.assertEqual(composition.candidates("神剑（2小时）",known),
                         [("exact_base_hours","Divine Sword (2 hours)")])
        self.assertFalse(composition.candidates("神剑（3小时)",known))
        self.assertFalse(composition.candidates("返还碎片",{"返还":"Refund"}))
        for file in ("v155-composed-reviewed.json","v155-composed-levels.json"):
            mapping=tr.load(tr.ROOT/"glossary"/file)
            self.assertTrue(mapping)
            for src,dst in mapping.items():
                self.assertIsNone(catalog.assess(src,dst),src)
                self.assertTrue(ini.valid(src,dst),src)

    def test_full_machine_draft_delivered_but_not_active_glossary(self):
        draft=tr.load(tr.ROOT/"drafts/v155-offline-mt-candidates.json")
        preview=tr.load(tr.ROOT/"drafts/v155-machine-structural-preview.json")
        manifest=tr.load(tr.ROOT/"reports/v155-offline-mt-status.json")
        existing,_=tr.dictionary()
        self.assertEqual(len(draft["entries"]),19757)
        self.assertEqual(len({x["source"] for x in draft["entries"]}),19757)
        self.assertTrue(all(isinstance(x["english"],str) and x["english"] for x in draft["entries"]))
        self.assertEqual(len(preview),manifest["preview_strict_count"])
        self.assertFalse(set(preview)&set(existing))
        self.assertEqual(dict(Counter(x["status"] for x in draft["entries"])),manifest["statuses"])
        self.assertEqual(manifest["held_for_review"],19757-len(preview)-manifest["previously_reviewed_count"])
        for src,dst in preview.items():
            self.assertTrue(ini.valid(src,dst),src)
            self.assertIsNone(catalog.assess(src,dst),src)

    def test_machine_semantic_collision_diagnostics(self):
        entries=[
            {"source":"造化金轮","english":"Energy","priority":"localization",
             "occurrences":3,"status":"machine_preview_structurally_valid"},
            {"source":"元气宝珠","english":"Energy","priority":"localization",
             "occurrences":1,"status":"machine_preview_structurally_valid"},
            {"source":"试验","english":"Test","priority":"localization",
             "occurrences":1,"status":"machine_preview_structurally_valid"},
        ]
        summary,alerts=quality.signals({"entries":entries})
        self.assertEqual(summary["collision_groups"],1)
        self.assertEqual(summary["machine_candidates_needing_additional_semantic_review"],2)
        self.assertEqual(len(alerts),2)
        qa=tr.load(tr.ROOT/"reports/v155-mt-quality.json")
        self.assertEqual(qa["machine_validated_entries"],17904)
        self.assertEqual(qa["machine_candidate_sha256"],
                         tr.filehash(tr.ROOT/"drafts/v155-offline-mt-candidates.json"))



if __name__=="__main__":
    unittest.main()
