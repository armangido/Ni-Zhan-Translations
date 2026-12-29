"""Copy the parts of Assault Fire PH that the translation draws from into overrides/ph-art, so players need no copy.

    python tools/ph_bundle.py --ph-dir <PH's TGame folder> --game-dir <Ni Zhan's TGame folder>

Run it again after adding a picture or an animation to overrides/ph-banners.json.  Both games are only read.
Each package keeps PH's name, import and export tables, and the data of the used objects alone: the pictures
listed in "sources", everything inside the particle systems listed in "animations", and one picture per dog tag
that Ni Zhan also has."""
import argparse
import struct
import sys
from pathlib import Path

import dogtags
import ph_banners
import ph_effects
import ph_folder
import upk_protected


def pare(data, keep):
    """-> the package with the data of the exports in `keep` only; every other export is left empty."""
    pkg = upk_protected.parse(data)
    out = bytearray(data[:pkg.depends_off + 4 * len(pkg.exports)])
    for e in pkg.exports:
        size = offset = 0
        if e["index"] in keep and e["size"]:
            size, offset = e["size"], len(out)
            out += data[e["offset"]:e["offset"] + e["size"]]
        struct.pack_into("<2i", out, e["entry"] + 32, size, offset)
    return bytes(out) + bytes(data[pkg.data_end:])


def wanted(ph_dir, game_dir):
    """-> {package: set of export indexes to keep}."""
    table = ph_banners.table()
    keep = {}
    names = {}                                   # package -> texture names
    for spec in table["sources"].values():
        names.setdefault(spec["package"], set()).add(spec["name"])
    for rel, textures in names.items():
        data = (ph_dir / rel).read_bytes()
        found = {name: e["index"] for name, e in ph_banners._texture_exports(data, upk_protected.parse(data))}
        missing = sorted(textures - set(found))
        if missing:
            raise ValueError("%s: not there: %s" % (rel, missing))
        keep.setdefault(rel, set()).update(found[name] for name in textures)
    for rel, systems in table["animations"].items():
        for system, spec in systems.items():
            package = spec.get("package", rel)
            source = ph_effects.Source((ph_dir / package).read_bytes())
            root = source.system(spec.get("from", system))
            keep.setdefault(package, set()).update(
                [root] + [e["index"] for e in source.pkg.exports if source.inside(e["index"], root)])
    ours = dogtags.Plates((game_dir / dogtags.PACKAGE).read_bytes())
    theirs = dogtags.Plates((ph_dir / dogtags.PACKAGE).read_bytes())
    keep.setdefault(dogtags.PACKAGE, set()).update(
        theirs.exports[card][0]["index"] for card in theirs.exports if card in ours.exports)
    return keep


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ph-dir", type=Path, required=True)
    p.add_argument("--game-dir", type=Path, required=True)
    p.add_argument("--out", type=Path, default=ph_folder.ART)
    a = p.parse_args(argv)
    total = 0
    for rel, keep in sorted(wanted(a.ph_dir, a.game_dir).items()):
        data = pare((a.ph_dir / rel).read_bytes(), keep)
        path = a.out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        total += len(data)
        print("%s: %d objects, %d bytes" % (rel, len(keep), len(data)))
    print("total %d bytes" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
