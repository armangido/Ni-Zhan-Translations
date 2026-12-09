# v155 UI quoted-source audit — 30 November 2026

The original queue contains quoted scalar array records in `DefaultUI.ini`
that the read-only compound inventory reports with their outer quotes. The
simple INI reader intentionally excludes keys beginning with `.` and does
not treat these array records as ordinary scalar values. The manual catalog
review rejects unescaped quotes in targets. No current validated writer was
found for the array keys below, so translating the apparent text alone does
not make these records safe to stage.

- `GfxMovie_WebWindow.NewUITitleArray`: field and source names suggest window
  titles. Confirm usage and develop an occurrence-specific, quote-preserving
  writer before staging; do not activate global mappings containing the quote
  delimiters.
- `TGOnlineChatManager.ChatZoneProvince` and `LinkedColorKeywordArray`:
  names suggest region and keyword values, but they may participate in routing
  or matching. Retain original values until their consumers are checked.
- Player-detail `BPBossNameArray`, `MechaNameArray`, and `SetNameArray` also
  have display-like names, but their consumer behavior is not established.
- `EquipListConfig` has an apparent instruction label; verify its consumer and
  exact array grammar before enabling a field-specific writer.

The chat online/offline messages are separate numbered parts with a leading
`0`; the available resource lines do not prove whether that character is a
literal or a control marker, nor the runtime concatenation order. Single
characters in story-tip arrays are fragments. Keep both groups held pending
consumer evidence. The massacre-talent stamina text has malformed Chinese and
does not establish whether the stated percentage is an increase or a final
value. Do not infer the mechanic from nearby numbers.

Batch 760 reviews two unquoted Jade Rabbit skin names using existing item-name
terminology. The review tool validates the exact mappings, but this does not
establish that the associated structured fields are staged or rendered.
