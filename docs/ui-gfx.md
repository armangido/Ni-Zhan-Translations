# UI (Scaleform gfx) text

* `tools/upk_protected.py` - reader/rebuilder for the Tencent protected package container
  (tag `0x3E27A8FF`). 125 byte prefix, plain name/import/export tables, footer = copy of the
  117 byte summary. The summary is never decoded or changed. Anything that does not validate is refused.
* `tools/gfx_writer.py` - text-only editor for SWF/GFX (DefineEditText initial text, AS1/2 constant pool
  and push strings, AVM2 string constants, HTML text nodes). Recomputes tag, sprite and movie lengths.
* `tools/ui_package.py` - finds the movie property (`size=L+4, index 0, count=L, bytes`) in an export,
  rewrites it, updates the export table (in place if it fits, otherwise appended before the footer; the
  old payload is zeroed).
* `tools/ui_install.py` - glossary translator, manifest/report builder, install plan (original hash check,
  re-scan verification). Installed through `transactions.apply_plan` (backup, rollback, uninstall).
* `versions/<v>/ui-manifest.json` - sha256 of the original UI packages that contain translatable text.
  Rebuild: `python tools/ui_install.py manifest --game-dir <TGame> --version v155 --report <out.json>`.
