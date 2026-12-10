"""Build the historical batch-5 glossary without future additions."""
import nzqq_tr as tr


BATCH5_FILES = (
    "catalog.json", "items.json", "ui.json", "v155-composed-levels.json",
    "v155-composed-reviewed.json", "v155-numeric-reviewed-batch5.json",
    "v155-numeric-reviewed.json", "v155-reviewed.json",
    "v155-ui-reviewed-batch4.json",
)


def batch5_glossary():
    result = {}
    for name in BATCH5_FILES:
        entries = tr.load(tr.ROOT / "glossary" / name)
        if result.keys() & entries.keys():
            raise ValueError("duplicate source in historical glossary")
        result.update(entries)
    # Reconstruct the wording used by the historical snapshots before the
    # later strict-format review corrected these catalog entries in place.
    for row in tr.load(tr.ROOT / "reports/v155-strict-format-resolved-20261209.json")["accepted"]:
        if row["source"] in result:
            if result[row["source"]] != row["english"]:
                raise ValueError("strict-format provenance does not match current glossary")
            result[row["source"]] = row["prior_english"]
    # Later format reviews move held catalog entries into a reviewed file.
    # Restore their original wording when reconstructing the batch-5 snapshot.
    for row in tr.format_corrections():
        if row["source"] in result:
            raise ValueError("historical format source unexpectedly retained")
        result[row["source"]] = row["previous_english"]
    return result


def batch6_glossary():
    result = batch5_glossary()
    entries = tr.load(tr.ROOT / "glossary/v155-ui-reviewed-batch6.json")
    if result.keys() & entries.keys():
        raise ValueError("duplicate source in historical glossary")
    result.update(entries)
    return result


def batch7_glossary():
    result = batch6_glossary()
    entries = tr.load(tr.ROOT / "glossary/v155-ui-reviewed-batch7.json")
    if result.keys() & entries.keys():
        raise ValueError("duplicate source in historical glossary")
    result.update(entries)
    return result


def batch8_glossary():
    result = batch7_glossary()
    entries = tr.load(tr.ROOT / "glossary/v155-ui-reviewed-batch8.json")
    if result.keys() & entries.keys():
        raise ValueError("duplicate source in historical glossary")
    result.update(entries)
    return result
