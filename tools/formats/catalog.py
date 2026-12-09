"""Plain JSON localization exchange, independent of game asset formats."""
from collections import Counter
import re
import json
from . import ini

def numeric_signature(text):
    """Normalize decimal digit width and unambiguous thousands grouping only."""
    text=text.translate(str.maketrans("０１２３４５６７８９","0123456789"))
    text=re.sub(r"(?<![0-9])\d{1,3}(?:[,，]\d{3})+(?!\d)",lambda m:m.group().replace(",","").replace("，",""),text)
    return ini.NUMBER.findall(text)

def format_signature(text):
    return ["%" if token=="％" else token for token in ini.TOKEN.findall(text)]

def item_text_array(source, target):
    """Recognize the historical ItemText-only JSON list; require an exact skeleton."""
    if not source.startswith("["):
        return None
    try:
        original=json.loads(source)
    except (ValueError,TypeError):
        return None
    if not isinstance(original,list) or not original or not all(isinstance(row,dict) and isinstance(row.get("ItemText"),str) for row in original):
        return None
    try:
        translated=json.loads(target)
    except (ValueError,TypeError):
        return "structured_json"
    if not isinstance(translated,list) or len(translated)!=len(original):
        return "structured_json"
    labels=[]
    for a,b in zip(original,translated):
        if not isinstance(b,dict) or not isinstance(b.get("ItemText"),str):
            return "structured_json"
        if {k:v for k,v in a.items() if k!="ItemText"} != {k:v for k,v in b.items() if k!="ItemText"}:
            return "structured_json"
        result=assess(a["ItemText"],b["ItemText"]) if ini.HAN.search(a["ItemText"]) else (None if a["ItemText"]==b["ItemText"] else "structured_json")
        if result:
            return result
        labels.append(b["ItemText"])
    values=iter(labels)
    try:
        rewritten,count=re.subn(r'("ItemText"\s*:\s*)"(?:\\.|[^"\\])*"',lambda m:m.group(1)+json.dumps(next(values),ensure_ascii=False),source)
    except StopIteration:
        return "structured_json"
    if count!=len(labels) or rewritten!=target:
        return "structured_json"
    return "ok"

def assess(source, target):
    """Validate language content independently of INI serialization syntax."""
    if not isinstance(target, str) or not target:
        return "missing_translation"
    if "\x00" in target:
        return "null_character"
    structured=item_text_array(source,target)
    if structured is not None:
        return None if structured=="ok" else structured
    if format_signature(source) != format_signature(target):
        return "format_tokens"
    if source[:len(source)-len(source.lstrip())] != target[:len(target)-len(target.lstrip())]:
        return "leading_whitespace"
    if source[len(source.rstrip()):] != target[len(target.rstrip()):]:
        return "trailing_whitespace"
    if [c for c in source if ord(c)<32] != [c for c in target if ord(c)<32]:
        return "control_characters"
    # Matching markup is protected above, so only visible text is inspected.
    if ini.HAN.search(re.sub(r"<[^<>]*>", "", target)):
        return "chinese_residual"
    if numeric_signature(source) != numeric_signature(target):
        return "numbers"
    return None

def translate(doc, version, glossary, bindings, historical=None, numeric_reviews=None):
    if not isinstance(doc,dict) or doc.get("version")!=version:
        raise ValueError("catalog version mismatch")
    rows=doc.get("entries")
    if not isinstance(rows,list):
        raise ValueError("catalog must have an entries list")
    seen=set()
    output=[]
    historical=historical or {}
    numeric_reviews=numeric_reviews or {}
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
        reviewed=False
        if reason=="numbers" and numeric_reviews.get(source)==selected:
            reason=None
            reviewed=True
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
        entry.pop("validation",None)
        entry.pop("historical_candidate",None)
        entry.update(state=state,reason=reason if state not in ("covered","not_chinese") else None,translation_origin=origin)
        if state=="covered":
            entry["english"]=selected
            if reviewed:
                entry["validation"]="reviewed_numeric_equivalence"
        elif selected is not None:
            entry["suggested_english"]=selected
        if state=="review_historical_context":
            entry["historical_candidate"]=candidate
        output.append(entry)
    return {"version":version,"entries":output,"counts":dict(Counter(r["state"] for r in output))}
