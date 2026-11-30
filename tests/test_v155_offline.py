import unittest
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from formats import ini
import v155_offline_draft as mt
import promote_v155_machine_draft as promote
import v155_compose_glossary as composition
import audit_v155_machine_quality as quality
import v155_dual_draft_review as dual_review
import v155_domain_terms as domain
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
        # The preview is historical; newer entries may be adopted only via
        # separately validated exact-source review, not by importing the NMT preview.
        new_reviews=set(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch4.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch5.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch6.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch7.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch8.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch9.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch10.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch11.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch12.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch13.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch15.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch16.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch18.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch20.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch21.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch22.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch23.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch24.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch25.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch27.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch28.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch30.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch32.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch33.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch35.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-format-reviewed-batch36.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-format-reviewed-batch37.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-format-reviewed-batch38.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch39.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch40.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch41.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch42.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch43.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch44.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch45.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch46.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch47.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch48.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch49.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch50.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch51.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch52.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch53.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch54.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch56.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch60.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch65.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch66.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch67.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch68.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch69.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch70.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-localization-reviewed-batch71.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch73.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch74.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch75.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-rouge-reviewed-batch76.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch77.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch78.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch79.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch80.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch81.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-card-reviewed-batch82.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-season-reviewed-batch83.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-core-reviewed-batch97.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-season-reviewed-batch98.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-season-reviewed-batch99.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-season-reviewed-batch100.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-season-reviewed-batch101.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch102.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch104.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch201.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch202.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch203.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch204.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch205.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch206.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch207.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch208.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch209.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch210.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch211.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch212.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch213.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch214.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch215.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch216.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch217.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch218.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch219.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch220.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch221.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch222.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch223.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch224.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch225.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch226.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch227.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch228.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch229.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch230.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch231.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch232.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch233.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch234.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch235.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch236.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch237.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch238.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch239.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch240.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch241.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch242.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch243.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch244.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch245.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch246.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch247.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch248.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch249.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch250.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch251.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch252.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch253.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch254.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch255.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch256.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch257.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch258.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch259.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch260.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch261.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch262.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch263.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch264.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch265.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch266.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch267.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch268.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch270.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-format-reviewed-batch271.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch272.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch273.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch280.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch281.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch290.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch291.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch300.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch301.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch310.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch311.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch320.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch321.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch330.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch331.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch340.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch350.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch351.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch360.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch361.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch370.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch390.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch391.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch380.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch381.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch400.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch401.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch410.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch420.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch421.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch430.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch440.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch441.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch450.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch451.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch452.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch460.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch461.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch470.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch480.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch490.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch500.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch501.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch510.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch511.json"))
        for source in set(preview)&set(existing):
            self.assertIn(source,new_reviews)
            self.assertTrue(ini.valid(source,existing[source]))
            self.assertIsNone(catalog.assess(source,existing[source]))
        self.assertEqual(dict(Counter(x["status"] for x in draft["entries"])),manifest["statuses"])
        self.assertEqual(manifest["held_for_review"],19757-len(preview)-manifest["previously_reviewed_count"])
        for src,dst in preview.items():
            self.assertTrue(ini.valid(src,dst),src)
            self.assertIsNone(catalog.assess(src,dst),src)

    def test_independent_ui_comparison_metadata(self):
        report=tr.load(tr.ROOT/"reports/v155-dual-mt-ui-audit.json")
        self.assertEqual(report["checked_source_strings"],2772)
        self.assertEqual(report["stats"]["same_english_text"],99)
        self.assertEqual(report["stats"]["low_similarity"],644)
        self.assertEqual(report["stats"]["both_structural_valid"],2087)
        self.assertEqual(report["stats"]["reviewed_mapping_exists"],368)
        self.assertEqual(report["first_model_mapping_sha256"],
                         tr.filehash(tr.ROOT/"drafts/v155-offline-mt-candidates.json"))
        self.assertEqual(len(report["second_model_mapping_sha256"]),64)
        self.assertNotIn("entries",report)

    def test_published_domain_deltas_are_only_unreviewed_mapping_revisions(self):
        rows=tr.load(tr.ROOT/"drafts/v155-domain-terms-deltas.json")["entries"]
        report=tr.load(tr.ROOT/"reports/v155-domain-terms.json")
        baseline=tr.load(tr.ROOT/"drafts/v155-offline-mt-candidates.json")
        existing,_=tr.dictionary()
        bysource={row["source"]:row for row in baseline["entries"]}
        self.assertEqual(len(rows),report["machine_pairs_revised"])
        self.assertEqual(len({row["source"] for row in rows}),len(rows))
        self.assertEqual(report["source_pairs_examined"],len(baseline["entries"]))
        self.assertEqual(report["original_draft_sha256"],
                         tr.filehash(tr.ROOT/"drafts/v155-offline-mt-candidates.json"))
        new_reviews=set(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch4.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch5.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch6.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch7.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch8.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch9.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch10.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch11.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch12.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch13.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch15.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch16.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch18.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch20.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch21.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch22.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch23.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch24.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch25.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch27.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch28.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch30.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch32.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch33.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch35.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-format-reviewed-batch36.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-format-reviewed-batch37.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-format-reviewed-batch38.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch39.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch40.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch41.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch42.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch43.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch44.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch45.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch46.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch47.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch48.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch49.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch50.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch51.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch52.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch53.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch54.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch56.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch60.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch65.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch66.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch67.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch68.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch69.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch70.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-localization-reviewed-batch71.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch73.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch74.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch75.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-rouge-reviewed-batch76.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch77.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch78.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch79.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch80.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch81.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-card-reviewed-batch82.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-season-reviewed-batch83.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-core-reviewed-batch97.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-season-reviewed-batch98.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-season-reviewed-batch99.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-season-reviewed-batch100.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-season-reviewed-batch101.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch102.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-item-reviewed-batch104.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch201.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch202.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch203.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-gameplay-reviewed-batch204.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch205.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch206.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch207.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch208.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch209.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch210.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch211.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch212.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch213.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch214.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch215.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch216.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch217.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch218.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch219.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch220.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch221.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch222.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch223.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch224.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch225.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch226.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch227.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch228.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch229.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch230.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch231.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch232.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch233.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch234.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch235.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch236.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch237.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch238.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch239.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch240.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch241.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch242.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch243.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch244.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch245.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch246.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch247.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch248.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch249.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch250.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch251.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch252.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch253.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch254.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch255.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch256.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch257.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch258.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch259.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch260.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch261.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch262.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch263.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch264.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch265.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch266.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch267.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch268.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch270.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-format-reviewed-batch271.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch272.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch273.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch280.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch281.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch290.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch291.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch300.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch301.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch310.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch311.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch320.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch321.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch330.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch331.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch340.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch350.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch351.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch360.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch361.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch370.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch390.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch391.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch380.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch381.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch400.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch401.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch410.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch420.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch421.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch430.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch440.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch441.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch450.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch451.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-numeric-reviewed-batch452.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch460.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch461.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch470.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch480.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch490.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch500.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch501.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch510.json"))
        new_reviews.update(tr.load(tr.ROOT/"glossary/v155-ui-reviewed-batch511.json"))
        for row in rows:
            source=row["source"]
            if source in existing:
                # Prior machine revisions remain unreviewed; any later
                # accepted value has independent exact-source provenance.
                self.assertIn(source,new_reviews)
            self.assertEqual(bysource[source]["english"],row["previous_english"])
            self.assertTrue(row["rules"])
            self.assertEqual(row["semantic_status"],"UNREVIEWED MACHINE DRAFT")
            self.assertTrue(ini.valid(source,row["english"]))
            self.assertIsNone(catalog.assess(source,row["english"]))

    def test_anchored_domain_machine_normalization_is_not_accepted(self):
        source="对敌人造成额外伤害，收集碎片"
        text="The enemy takes an injury; collect debris"
        fixed,edits=domain.adapt(source,text)
        self.assertEqual(fixed,"The enemy takes damage; collect fragments")
        self.assertEqual(len(edits),2)
        self.assertEqual(domain.adapt("收到祝福",text)[0],text)
        self.assertEqual(domain.adapt("角色类型","Supported roles")[0],"Supported characters")
        self.assertTrue(ini.valid(source,fixed))
        self.assertIsNone(catalog.assess(source,fixed))

    def test_dual_model_comparison_never_approves_translations(self):
        a={"model":"First", "entries":[
            {"source":"测试文本一","english":"Test Text One"},
            {"source":"测试文本二","english":"Text 2"},
            {"source":"测试文本三","english":"A bad model guess"}]}
        b={"model":"Second", "entries":[
            {"source":"测试文本一","english":"Test Text One"},
            {"source":"测试文本二","english":"Test text two"},
            {"source":"测试文本三","english":"Another guess"}]}
        result,rows=dual_review.compare(a,b,{})
        self.assertEqual(result["checked_source_strings"],3)
        self.assertEqual(len(rows),3)
        self.assertEqual(result["stats"]["same_english_text"],1)
        self.assertEqual(result["stats"]["different_english_text"],2)
        self.assertTrue(all("category" in r for r in rows))
        self.assertIn("No output has been human approved",result["notice"])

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
