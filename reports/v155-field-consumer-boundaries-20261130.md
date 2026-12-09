# v155 field consumer boundaries — 30 November 2026

The private decoded city-line configuration contains 34 province records,
each with separate ProvinceId and ProvinceName fields, and 369 city entries,
each with separate CityId and CityName fields. Separate IDs do not establish
whether the names are used only for display: local source searches did not
establish their consumer behavior. Keep these names held pending authenticated
consumer evidence or a controlled test.

The upgrade writer edits only exact approved item-ID and source-label pairs.
Among 334 parsed records, 47 IDs have multiple distinct original labels.
Batch 800 has 29 name-field occurrences, none matching an existing active
override; eight occurrences use IDs with multiple labels. They are therefore
not staged by that writer. A future extension needs record and field context
and consumer evidence; do not infer that an ID alone is unique.

The fragment writer changes approved AwardPropName fields and preserves
FragmentType. No consumer evidence establishes that FragmentType is safe to
translate. Global glossary acceptance does not itself establish safe staging.

Map and mode arrays likewise contain names beside numeric IDs, but their
consumers are unverified. In particular, `MapName` is a Chinese label in
one Engine mapping and a map-package name in Game settings. Loading settings
also contain an asset `TexName`. The generic INI writer skips these compound
arrays; the first-win writer is limited to its own validated records and does
not establish safety for other arrays. Preserve package and asset identifiers
and require field-specific evidence before extending staging.
