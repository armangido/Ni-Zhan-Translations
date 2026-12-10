import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import label_width as labels
import nzqq_tr as tr
import ui_install as ui
from formats import ini


class LabelWidthTests(unittest.TestCase):
    def test_width_and_label_detection(self):
        self.assertEqual(labels.width_units("中ＡA2ai l."), 488)
        self.assertTrue(labels.is_label("新排位赛"))
        self.assertTrue(labels.is_label("剩余9天"))
        self.assertFalse(labels.is_label("请确认。"))
        self.assertFalse(labels.is_label("一二三四五六七八九"))
        self.assertFalse(labels.is_label("武器%s"))
        self.assertTrue(labels.is_label("武器%s", {"武器%s"}))
        self.assertEqual(labels.width_units("<FONT>中</FONT>{0}%s\\n"), 100)

    def test_shipped_short_forms_fit_or_have_an_exact_exception(self):
        tables = ui.short_overrides(), ui.labelid_overrides(), ui.gfx_overrides()
        allowed = labels.allowances()
        used = set()
        for surface, pairs in [
            ("gfx", (*tables[0].items(), *tables[1].items(),
                     *((s, e) for s, e in tables[2].items() if labels.is_label(s)))),
            ("f4", [(row["source"], row["english"])
                    for row in tr.load(tr.ROOT / "overrides/bindings.json")]),
        ]:
            for source, english in pairs:
                with self.subTest(surface=surface, source=source):
                    self.assertEqual(ini.TOKEN.findall(source), ini.TOKEN.findall(english))
                    self.assertEqual(ini.NUMBER.findall(source), ini.NUMBER.findall(english))
                    label = labels.Label(surface, source, english, ())
                    if label.over_budget:
                        self.assertTrue(labels.is_allowed(label, allowed), label.report_row())
                        used.add(source)
        self.assertEqual(used, set(allowed))

    def test_f4_ranked_caption_uses_the_installers_exact_binding(self):
        glossary, bindings = tr.dictionary()
        text = "[TGLoginLobby]\nMyMatchBtnLabel=新排位赛\nOther=新排位赛\n"
        translated, count = ini.replace(
            text, lambda row: tr.lookup("Localization/CHT/UTGameUI.cht", row, glossary, bindings)
        )
        self.assertEqual(count, 2)
        self.assertIn("MyMatchBtnLabel=Ranked\n", translated)
        self.assertIn(f"Other={glossary['新排位赛']}\n", translated)

    def test_gfx_button_and_counter_fragments(self):
        translate = ui.make_translate()
        self.assertEqual(translate.label("开始匹配"), "Queue")
        self.assertEqual(translate.label("史诗套"), "Epics")
        self.assertEqual("256" + translate("件"), "256 items")
        self.assertEqual(translate("剩余") + "9" + translate("天"), "Left 9 days")
        self.assertEqual(translate("<FONT color='#FFFFFF'>开始匹配</FONT>"),
                         "<FONT color='#FFFFFF'>Queue</FONT>")

    def test_no_new_catalog_overflow_against_audit(self):
        report = tr.load(tr.ROOT / "reports/label-overflow-v155.json")
        known = {(row["source"], row["english"], path)
                 for row in report["remaining_overflow"] if row["surface"] == "f4"
                 for path in row["used_in"]}
        explicit = ui.short_overrides().keys() | ui.labelid_overrides().keys()
        allowed = labels.allowances()
        regressions = [label.report_row() for label in labels.catalog_labels(explicit)
                       if label.over_budget and not labels.is_allowed(label, allowed)
                       and any((label.source, label.english, path) not in known for path in label.used_in)]
        self.assertFalse(regressions, regressions[:20])


if __name__ == "__main__":
    unittest.main()
