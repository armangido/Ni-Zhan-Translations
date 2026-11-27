import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import export_f4_localizations as exporter
import audit_structured_strings as structured
import build_v155_review_queue as queues
import nzqq_decrypt_f4_ini as f4
import nzqq_tr as tr
from formats import ini,catalog


class F4WorkflowTests(unittest.TestCase):
    def test_synthetic_roundtrip(self):
        if os.name!="nt" and not shutil.which("openssl"):
            self.skipTest("OpenSSL needed for Linux synthetic encryption")
        if os.name=="nt":
            self.skipTest("Encryption fixture uses OpenSSL binary")
        text="[UI]\r\nTitle=你好\r\n".encode("utf-16-le")
        plaintext=b"\xff\xfe"+text
        payload=struct.pack("<I",len(plaintext))+zlib.compress(plaintext)
        payload+=b"\0"*(-len(payload)%16)
        encrypted=subprocess.run(["openssl","enc","-aes-128-ecb","-e","-nopad",
                                  "-K",f4.KEY.hex()],input=payload,
                                 stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout
        self.assertEqual(f4.decode_f4(f4.MAGIC+encrypted),plaintext)
        self.assertEqual(ini.decode(f4.decode_f4(f4.MAGIC+encrypted))[0],
                         "[UI]\r\nTitle=你好\r\n")

    def test_export_does_not_overwrite_and_records_failures(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            source=base/"source"
            path=source/"Config"/"sample.ini"
            path.parent.mkdir(parents=True)
            good=f4.MAGIC+b"good"; path.write_bytes(good)
            bad=f4.MAGIC+b"bad"
            (source/"Config"/"bad.ini").write_bytes(bad)
            (source/"Config"/"notf4.ini").write_text("[UI]\nTitle=你好",encoding="utf-8")
            original={p.name:p.read_bytes() for p in path.parent.iterdir()}
            files={}
            for p in path.parent.iterdir():
                data=p.read_bytes()
                files[p.relative_to(source).as_posix()]={"sha256":hashlib.sha256(data).hexdigest(),"size":len(data)}
            reference=base/"reference.json"
            reference.write_text(json.dumps({"files":files}))
            def decode(data):
                if data==bad:
                    raise zlib.error("synthetic damaged container")
                self.assertEqual(data,good)
                return b"\xff\xfe"+"[UI]\nTitle=你好\n".encode("utf-16-le")
            with patch.object(exporter.f4,"decode_f4",side_effect=decode):
                self.assertEqual(exporter.export(source,base/"output",reference),0)
            result=json.loads((base/"output"/"f4-export-audit.json").read_text())
            self.assertEqual(result["counts"],{"invalid_f4_payload":1,"plain_ini":1,"skipped_non_f4":1})
            self.assertEqual(result["failures"][0]["path"],"Config/bad.ini")
            self.assertEqual(ini.decode((base/"output"/"Config"/"sample.ini").read_bytes())[0],
                             "[UI]\nTitle=你好\n")
            for p in path.parent.iterdir():
                self.assertEqual(p.read_bytes(),original[p.name])

    def test_source_destination_guards(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            source=root/"source"
            (source/"Config").mkdir(parents=True)
            (source/"Config"/"x.ini").write_bytes(f4.MAGIC+b"x")
            with self.assertRaises(ValueError):
                exporter.export(source,source/"private")
            out=root/"private"
            out.mkdir()
            (out/"existing").write_text("do not overwrite")
            with self.assertRaises(ValueError):
                exporter.export(source,out)

    def test_structured_record_inventory_only(self):
        row=r'ItemDatas=(ItemChineseName="雷明顿MSR", Description="命中\"怪物\"后", Power=100)'
        candidates=list(structured.discover(row))
        self.assertEqual(len(candidates),2)
        self.assertEqual(candidates[0],("quoted_field","ItemDatas","ItemChineseName","雷明顿MSR"))
        self.assertEqual(candidates[1][-1],r'命中\"怪物\"后')
        self.assertEqual(list(structured.discover(".ChatTypes=[系统]")),
                         [("bracketed_scalar",".ChatTypes","","[系统]")])
        self.assertEqual(list(structured.discover(";Name=中文")),[])
        self.assertEqual(list(structured.discover("Help=中文; inline comment")),[])

    def test_structured_audit_uses_context_without_modifying_source(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            f=root/"Config"/"A.ini"
            f.parent.mkdir(parents=True)
            content='[ITEM]\nItemDatas=(ItemChineseName="测试新物品XYZ", Price=10)\n.ChatTypes=[系统]\n;Note=不要翻译\n'
            f.write_text(content,encoding="utf-8")
            inventory={"unparsed_lines":[{"file":"Config/A.ini","line":2},
                                         {"file":"Config/A.ini","line":3},
                                         {"file":"Config/A.ini","line":4}]}
            result=structured.audit(root,inventory)
            self.assertEqual(len(result["entries"]),2)
            self.assertEqual([r["kind"] for r in result["entries"]],
                             ["quoted_field","bracketed_scalar"])
            self.assertEqual(result["entries"][0]["section"],"ITEM")
            self.assertEqual(f.read_text(),content)

    def test_source_queue_deduplicates_and_prioritizes_ui(self):
        plain={"rows":[
            {"file":"Localization/CHT/UI.cht","section":"Hud","key":"Title",
             "occurrence":1,"source":"新提示","english":None,"state":"missing"},
            {"file":"Config/DefaultWeapon.ini","section":"Weapon","key":"Description",
             "occurrence":1,"source":"新提示","english":None,"state":"missing"},
            {"file":"Config/DefaultUI.ini","section":"Hud","key":"Prompt",
             "occurrence":1,"source":"有疑问","english":"Question","state":"review"},
            {"file":"Localization/CHT/UI.cht","section":"Hud","key":"Cancel",
             "occurrence":1,"source":"取消","english":"Cancel","state":"covered"}
        ]}
        structured={"entries":[
            {"file":"Config/DefaultItemLibrary.ini","section":"Items","outer_key":"ItemDatas",
             "field":"ItemChineseName","line":10,"kind":"quoted_field","source":"新提示","state":"missing"},
            {"file":"Config/DefaultItemLibrary.ini","section":"Items","outer_key":"ItemDatas",
             "field":"ItemChineseName","line":11,"kind":"quoted_field","source":"新物品","state":"missing"},
            {"file":"Config/DefaultWeapon.ini","section":"Weapon","outer_key":"Data",
             "field":"Description","line":30,"kind":"quoted_field","source":"取消","state":"suggested"}
        ]}
        result=queues.build(plain,structured)
        self.assertEqual(result["counts"]["unique_pending"],3)
        self.assertEqual(result["counts"]["pending_occurrences"],5)
        by_source={row["source"]:row for row in result["entries"]}
        self.assertEqual(by_source["新提示"]["occurrences"],3)
        self.assertEqual(by_source["新提示"]["priority"],"localization")
        self.assertEqual(by_source["有疑问"]["classification"],"review")
        self.assertEqual(by_source["新物品"]["priority"],"item_catalog")
        self.assertNotIn("取消",by_source)

    def test_v155_report_contains_only_counts_hashes_and_paths(self):
        report=tr.load(tr.ROOT/"reports/v155-f4-coverage.json")
        inventory=tr.load(tr.ROOT/"versions/v155/manifest.json")
        engine=tr.load(tr.ROOT/"versions/v155/engine-f4-source-manifest.json")
        self.assertEqual(report["version"],"v155")
        self.assertEqual(report["f4"]["TGame"]["input_count"],390)
        self.assertEqual(report["f4"]["TGame"]["exported"],382)
        self.assertEqual(report["f4"]["TGame"]["integrity_failures"],8)
        self.assertEqual(report["f4"]["Engine"]["exported"],23)
        self.assertEqual(report["input_manifest_sha256"],tr.filehash(tr.ROOT/"versions/v155/manifest.json"))
        self.assertEqual(report["original_decoder_sha256"],tr.filehash(tr.ROOT/"tools/nzqq_decrypt_f4_ini.py"))
        self.assertEqual(report["exporter_sha256"],tr.filehash(tr.ROOT/"tools/export_f4_localizations.py"))
        self.assertEqual(len([x for x in inventory["files"].values() if x["format"]=="f4_container"]),390)
        self.assertEqual(len(engine["files"]),23)
        for name,record in engine["files"].items():
            self.assertTrue(name.startswith(("Config/","Localization/")))
            self.assertEqual(record["format"],"f4_container")
            self.assertEqual(len(record["sha256"]),64)
            self.assertGreater(record["size"],0)
        mapping=tr.load(tr.ROOT/"glossary/v155-reviewed.json")
        self.assertEqual(report["new_exact_source_mappings"]["count"],len(mapping))
        self.assertEqual(report["review_queue"]["unique_pending"],19757)
        self.assertNotIn("rows",report)
        self.assertNotIn("entries",report)

    def test_reviewed_v155_phrases_remain_exact_safe_and_audited(self):
        mapping=tr.load(tr.ROOT/"glossary/v155-reviewed.json")
        provenance=tr.load(tr.ROOT/"reports/v155-new-mapping-provenance.json")
        self.assertEqual({x["source"] for x in provenance},set(mapping))
        for row in provenance:
            source,target=row["source"],row["english"]
            self.assertEqual(mapping[source],target)
            self.assertIn(row["method"],{"manual_exact_phrase","ascii_model_duration"})
            self.assertGreater(row["source_occurrences_in_v155"],0)
            self.assertTrue(ini.valid(source,target))
            self.assertIsNone(catalog.assess(source,target))


if __name__=="__main__":
    unittest.main()
