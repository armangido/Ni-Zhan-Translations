"""Data-driven incoming translations: translations/<version>/incoming/*.json.

Schema (schema 1):
  {"schema":1,"version":"v155","batch":"name","entries":[
     {"file":"Config/X.ini","section":"S","key":"K","occurrence":1,
      "source":"<exact Chinese>","english":"...","note":"optional",
      "field":"optional quoted attribute name inside a structured value"}]}
Without "field" an entry is an exact INI value binding.  With "field" it
replaces only FieldName="source" inside that record's value.
"""
import re
from formats import ini, catalog

# UE3 array lines may start with +, - or . (e.g. +TGMapMappings=(...)); the key keeps
# that prefix, so occurrences of "+Key" and "Key" are counted separately.
FIELD_KEY = re.compile(r"[ \t]*([.+-]?[A-Za-z_][\w.\[\]()+-]*)[ \t]*=")
KEYS = {"file", "section", "key", "occurrence", "source", "english", "note", "field"}


def incoming_dir(tr, version):
    return tr.ROOT / "translations" / version / "incoming"


def validate(doc, version, name="incoming"):
    if not isinstance(doc, dict) or doc.get("schema") != 1 or doc.get("version") != version:
        raise ValueError(name + ": schema/version mismatch")
    rows = doc.get("entries")
    if not isinstance(rows, list):
        raise ValueError(name + ": entries must be a list")
    out = []
    for i, e in enumerate(rows):
        where = "%s entry %d" % (name, i)
        if not isinstance(e, dict) or set(e) - KEYS:
            raise ValueError(where + ": unknown or malformed fields")
        for k in ("file", "section", "key", "source", "english"):
            if not isinstance(e.get(k), str) or not e[k]:
                raise ValueError(where + ": missing " + k)
        occ = e.get("occurrence", 1)
        if type(occ) is not int or occ < 1:
            raise ValueError(where + ": bad occurrence")
        if e.get("field") is not None and not re.fullmatch(r"[A-Za-z_]\w*", e["field"]):
            raise ValueError(where + ": bad field name")
        if not ini.HAN.search(e["source"]):
            raise ValueError(where + ": source has no Chinese")
        if not ini.valid(e["source"], e["english"]) or catalog.assess(e["source"], e["english"]) is not None:
            raise ValueError(where + ": english fails format/numeric/placeholder checks")
        out.append(dict(e, occurrence=occ, field=e.get("field")))
    return out


def load_all(tr, version, directory=None):
    d = directory or incoming_dir(tr, version)
    entries, seen = [], set()
    if d.is_dir():
        for p in sorted(d.glob("*.json")):
            for e in validate(tr.load(p), version, p.name):
                ident = (e["file"], e["section"], e["key"], e["occurrence"], e["field"], e["source"])
                if ident in seen:
                    raise ValueError("duplicate incoming entry: %r in %s" % (ident, p.name))
                seen.add(ident)
                entries.append(e)
    return entries


def summary(entries):
    """Manifest record binding a staged tree to the exact incoming entries used."""
    import hashlib, json
    blob = json.dumps(sorted(json.dumps(e, sort_keys=True, ensure_ascii=False) for e in entries), ensure_ascii=False)
    return {"count": len(entries), "entries_sha256": hashlib.sha256(blob.encode("utf-8")).hexdigest()}


def merge_bindings(bindings, entries):
    """Add simple entries to the binding table; conflicts are errors."""
    merged = dict(bindings)
    for e in entries:
        if e["field"] is not None:
            continue
        k = (e["file"], e["section"], e["key"], e["occurrence"], e["source"])
        if k in merged and merged[k] != e["english"]:
            raise ValueError("incoming entry conflicts with existing override: %r" % (k,))
        merged[k] = e["english"]
    return merged


def apply_fields(rel, text, entries):
    """Replace FieldName="source" in identified records; returns (text, count)."""
    wanted = {}
    for e in entries:
        if e["field"] is not None and e["file"] == rel:
            wanted.setdefault((e["section"], e["key"], e["occurrence"]), []).append(e)
    if not wanted:
        return text, 0
    lines = text.splitlines(keepends=True)
    section = ""
    counts = {}
    n = 0
    for i, line in enumerate(lines):
        body = line.rstrip("\r\n")
        m = ini.SECTION.fullmatch(body)
        if m:
            section = m.group(1)
            continue
        m = FIELD_KEY.match(body)
        if not m:
            continue
        key = m.group(1)
        counts[(section, key)] = counts.get((section, key), 0) + 1
        for e in wanted.get((section, key, counts[(section, key)]), ()):
            pat = re.compile(r'(\b' + re.escape(e["field"]) + r'\s*=\s*")' + re.escape(e["source"]) + '"')
            new, k = pat.subn(lambda mm: mm.group(1) + e["english"] + '"', lines[i], count=1)
            if k:
                lines[i] = new
                n += k
    return "".join(lines), n
