"""Plain JSON localization exchange, independent of game asset formats."""
from collections import Counter
from . import ini

def assess(source, target):
    """Validate language content independently of INI serialization syntax."""
    if not isinstance(target, str) or not target:
        return "missing_translation"
    if "\x00" in target:
        return "null_character"
    if ini.TOKEN.findall(source) != ini.TOKEN.findall(target):
        return "format_tokens"
    if ini.NUMBER.findall(source) != ini.NUMBER.findall(target):
        return "numbers"
    if source[:len(source)-len(source.lstrip())] != target[:len(target)-len(target.lstrip())]:
        return "leading_whitespace"
    if source[len(source.rstrip()):] != target[len(target.rstrip()):]:
        return "trailing_whitespace"
    if [c for c in source if ord(c)<32] != [c for c in target if ord(c)<32]:
        return "control_characters"
    # Matching markup is protected above, so only visible text is inspected.
    import re
    if ini.HAN.search(re.sub(r"<[^<>]*>", "", target)):
        return "chinese_residual"
    return None

def translate(doc, version, glossary, bindings, historical=None):
    if not isinstance(doc,dict) or doc.get("version")!=version:
        raise ValueError("catalog version mismatch")
    rows=doc.get("entries")
    if not isinstance(rows,list):
        raise ValueError("catalog must have an entries list")
    seen=set()
    output=[]
    historical=historical or {}
    for row in rows:
        if not isinstance(row,dict):
            raise ValueError("catalog entries must be objects")
        source=row.get("source")
        identifier=row.get("id")
        if not isinstance(source,str) or not source or not isinstance(identifier,str) or not identifier:
            raise ValueError("every entry requires nonempty id and source strings")
        if identifier in seen:
            raise ValueError("duplicate catalog entry id: "+identifier)
        seen.add(identifier)
        context=tuple(row.get(k) for k in ("file","section","key","occurrence"))
        if any(x is not None for x in context):
            if not all(isinstance(x,str) and x for x in context[:3]) or type(context[3]) is not int or context[3]<1:
                raise ValueError("incomplete context selector: "+identifier)
        else:
            context=None
        selected=None
        candidate=None
        origin=None
        if context:
            selected=bindings.get((*context,source))
            if selected is not None: origin="override"
            old=historical.get((context[0],context[1],context[2],source),[])
            if len({r["english"] for r in old})==1:
                candidate=old[0]["english"]
        if selected is None:
            selected=glossary.get(source)
            if selected is not None: origin="glossary"
        reason=assess(source,selected)
        if not ini.HAN.search(source):
            state="not_chinese"; selected=None; origin=None
        elif candidate is not None and candidate!=selected and origin!="override":
            state="review_historical_context"; reason="historical_candidate_differs"
        elif selected is None:
            state="missing"
        elif reason:
            state="review"
        else:
            state="covered"
        entry=dict(row)
        entry.pop("english",None)
        entry.pop("suggested_english",None)
        entry.update(state=state,reason=reason if state not in ("covered","not_chinese") else None,translation_origin=origin)
        if state=="covered":
            entry["english"]=selected
        elif selected is not None:
            entry["suggested_english"]=selected
        if state=="review_historical_context":
            entry["historical_candidate"]=candidate
        output.append(entry)
    return {"version":version,"entries":output,"counts":dict(Counter(r["state"] for r in output))}
