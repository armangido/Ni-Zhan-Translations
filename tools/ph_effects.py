"""The result screen's "Mission success" / "Mission failed" animation, copied from Assault Fire PH.

PH and Ni Zhan have the same particle systems (P_GameOver_Win_001 / Failure_001).  PH's are set up for one
English line: the frames that fly in one Chinese character at a time are switched off and whole-word emitters
take their place.  Here every emitter PH has switched on is written into the Ni Zhan package as PH has it:
its modules, their numbers and their curves.  Only the references change (names and object numbers differ
between the two files).  No object is added to the package: the emitters that are no longer used give up their
objects to PH's.  Materials are Ni Zhan's own, picked by the same blend mode (overrides/ph-banners.json)."""
import struct

import upk_protected

OBJECT_TYPES = ("ObjectProperty", "ComponentProperty", "InterfaceProperty", "ClassProperty")
OBJECT_ARRAYS = ("Emitters", "LODLevels", "Modules", "SpawningModules", "UpdateModules", "SpawnModules")


class Source:
    def __init__(self, data):
        self.data = data
        self.pkg = upk_protected.parse(data)
        self.index = {}
        for i, name in enumerate(self.pkg.names):
            self.index.setdefault(name, i)

    def payload(self, i):
        e = self.pkg.exports[i - 1]
        return self.data[e["offset"]:e["offset"] + e["size"]]

    def class_of(self, i):
        c = self.pkg.exports[i - 1]["class_index"]
        return self.pkg.imports[-c - 1]["name"] if c < 0 else self.pkg.exports[c - 1]["name"]

    def name(self, i):
        return self.pkg.exports[i - 1]["name"]

    def path(self, ref):
        """The names of an object and of everything it is in, innermost first."""
        out = []
        while ref:
            item = self.pkg.exports[ref - 1] if ref > 0 else self.pkg.imports[-ref - 1]
            out.append(item["name"])
            ref = item["outer"]
            if len(out) > 16:
                raise ValueError("object nesting is too deep")
        return tuple(out)

    def inside(self, i, outer):
        while i > 0:
            i = self.pkg.exports[i - 1]["outer"]
            if i == outer:
                return True
        return False

    def system(self, name):
        for e in self.pkg.exports:
            if e["name"] == name and e["size"] and self.class_of(e["index"]) == "ParticleSystem":
                return e["index"]
        raise ValueError("%s is not there" % name)


def _no_name(i, number):
    raise ValueError("bad name")


def tags(buf, at, names, on_name=_no_name, on_ref=None):
    """Walk the tagged properties in buf from `at`, handing every name to on_name(offset) and every object
    reference to on_ref(offset) -> (end, [(key, type, value offset, size)])."""
    def name(at):
        i, number = struct.unpack_from("<ii", buf, at)
        if not (0 <= i < len(names) and 0 <= number < 100000):
            raise ValueError("bad name at %d" % at)
        on_name(at)
        return names[i]

    def ref(at):
        if on_ref:
            on_ref(at)

    found = []
    while True:
        key = name(at)
        at += 8
        if key == "None":
            return at, found
        kind = name(at)
        size = struct.unpack_from("<i", buf, at + 8)[0]
        at += 16
        if kind == "BoolProperty":
            found.append((key, kind, at, 1))
            at += 1
            continue
        if kind in ("StructProperty", "ByteProperty"):
            name(at)
            at += 8
        if not 0 <= size <= len(buf) - at:
            raise ValueError("property %s overruns its object" % key)
        if kind in OBJECT_TYPES:
            ref(at)
        elif kind == "NameProperty" or (kind == "ByteProperty" and size == 8):
            name(at)
        elif kind == "StructProperty":
            if _is_tagged(buf, at, size, names, 1):
                tags(buf, at, names, on_name, on_ref)
        elif kind == "ArrayProperty":
            count = struct.unpack_from("<i", buf, at)[0]
            if key in OBJECT_ARRAYS:
                for n in range(count):
                    ref(at + 4 + 4 * n)
            elif key != "LookupTable" and count and _is_tagged(buf, at + 4, size - 4, names, count):
                inner = at + 4
                for _n in range(count):
                    inner, _found = tags(buf, inner, names, on_name, on_ref)
        found.append((key, kind, at, size))
        at += size


def _is_tagged(buf, at, size, names, count):
    """Whether these bytes are `count` tagged structs (and not plain numbers, like a vector)."""
    end = at + size
    try:
        for _n in range(count):
            at, _found = tags(buf[:end], at, names, lambda offset: None)
        return at == end
    except (ValueError, struct.error, IndexError):
        return False


def start(source, i):
    """(where an export's properties begin, where its NetIndex is).  Distributions are components: the class that
    owns the template comes first (an object reference), then the NetIndex."""
    return (8, 4) if source.class_of(i).startswith("Distribution") else (4, 0)


def properties(source, i):
    """-> {key: (type, value offset, size)} of an export."""
    end, found = tags(source.payload(i), start(source, i)[0], source.pkg.names, lambda offset: None)
    return {key: (kind, at, size) for key, kind, at, size in found}


def references(source, i):
    """The objects an export points at, in the order they appear."""
    buf, refs = source.payload(i), []
    at, net = start(source, i)
    if net:
        refs.append(struct.unpack_from("<i", buf, 0)[0])
    tags(buf, at, source.pkg.names, lambda offset: None,
         lambda at: refs.append(struct.unpack_from("<i", buf, at)[0]))
    return refs


def emitters(source, system):
    buf = source.payload(system)
    _kind, at, _size = properties(source, system)["Emitters"]
    count = struct.unpack_from("<i", buf, at)[0]
    return list(struct.unpack_from("<%di" % count, buf, at + 4))


def switched_on(source, emitter):
    buf = source.payload(emitter)
    _kind, at, _size = properties(source, emitter)["LODLevels"]
    lod = struct.unpack_from("<i", buf, at + 4)[0]
    flag = properties(source, lod).get("bEnabled")
    return flag is None or bool(source.payload(lod)[flag[1]])


def translate(ph, nz, i, ref_of):
    """PH export i's payload with this package's names and object numbers (same length; NetIndex left 0)."""
    buf = ph.payload(i)
    out = bytearray(buf)
    at, net = start(ph, i)
    out[net:net + 4] = bytes(4)

    def on_name(at):
        name = ph.pkg.names[struct.unpack_from("<i", buf, at)[0]]
        if name not in nz.index:
            raise ValueError("the name %r is not in this package" % name)
        struct.pack_into("<i", out, at, nz.index[name])

    def on_ref(at):
        struct.pack_into("<i", out, at, ref_of(struct.unpack_from("<i", buf, at)[0]))

    if net:
        on_ref(0)
    end, _found = tags(buf, at, ph.pkg.names, on_name, on_ref)
    if end != len(buf):
        raise ValueError("%s has data this cannot translate" % ph.name(i))
    return out


def material_of(source, emitter):
    """The name of the material an emitter draws with ("" when it has none)."""
    lod = struct.unpack_from("<i", source.payload(emitter), properties(source, emitter)["LODLevels"][1] + 4)[0]
    for key in ("RequiredModule",):
        module = struct.unpack_from("<i", source.payload(lod), properties(source, lod)[key][1])[0]
        found = properties(source, module).get("Material")
        if found:
            ref = struct.unpack_from("<i", source.payload(module), found[1])[0]
            return source.path(ref)[0] if ref else ""
    return ""


def _reach(source, starts, system):
    """Everything inside `system` that these objects point at, the objects themselves included, in order."""
    objects, todo = [], list(starts)
    while todo:
        i = todo.pop(0)
        if i in objects:
            continue
        objects.append(i)
        todo += [r for r in references(source, i) if r > 0 and source.inside(r, system)]
    return objects


def _find(nz, name, kind):
    """This package's object of that name and class: its own, or one it uses from another package."""
    for e in nz.pkg.exports:
        if e["name"] == name and e["size"] and nz.class_of(e["index"]) == kind:
            return e["index"]
    for n, item in enumerate(nz.pkg.imports):
        if item["name"] == name and item["class_name"] == kind:
            return -n - 1
    return None


def brought(ph, nz, system_name, spec):
    """PH's emitters that this package can take: switched on, one of spec["bring"] if that is given, and drawing
    with something the package already has (PH's sparks are not in every package)."""
    materials, out = spec["materials"], []
    for e in emitters(ph, ph.system(spec.get("from", system_name))):
        name = material_of(ph, e)
        if not switched_on(ph, e) or ("bring" in spec and name not in spec["bring"]):
            continue
        wanted = materials.get(name, name)
        if name and not any(x["name"] == wanted for x in nz.pkg.imports + nz.pkg.exports):
            continue
        out.append(e)
    return out


def _plan(ph, nz, system_name, spec):
    """-> ({nz export: ph export} for every object brought over, the retyped ones, the system, its new emitters).

    With spec["drop"] only the emitters drawing those materials go, and PH's take their place among the others;
    without it the system's emitters all become PH's."""
    materials = spec["materials"]
    theirs, ours = ph.system(spec.get("from", system_name)), nz.system(system_name)
    wanted = brought(ph, nz, system_name, spec)
    if not wanted:
        raise ValueError("nothing of Assault Fire PH's animation fits here")
    present = emitters(nz, ours)
    dropped = [e for e in present if material_of(nz, e) in spec["drop"]] if "drop" in spec else present
    kept = [e for e in present if e not in dropped]
    if not dropped:
        raise ValueError("the lettering to replace is not there")
    objects = _reach(ph, wanted, theirs)
    if "drop" in spec:                           # only what the emitters that go were using
        held = set(_reach(nz, kept, ours))
        mine = [j for j in _reach(nz, dropped, ours) if j not in held]
    else:
        mine = [e["index"] for e in nz.pkg.exports if e["size"] and nz.inside(e["index"], ours)]
    mapping, used = {}, set()                    # ph -> nz

    def claim(i, j):
        mapping[i] = j
        used.add(j)

    by_name = {(nz.path(j)[:-len(nz.path(ours))], nz.class_of(j)): j for j in mine}
    for i in objects:                            # the same object in both, where there is one
        j = by_name.get((ph.path(i)[:-len(ph.path(theirs))], ph.class_of(i)))
        if j and j not in used:
            claim(i, j)
    for i in objects:                            # else one of the same kind that nothing needs any more
        if i not in mapping:
            for j in mine:
                if j not in used and nz.class_of(j) == ph.class_of(i):
                    claim(i, j)
                    break
    retyped = {}
    for i in objects:                            # else a spare module or curve, turned into that kind
        if i not in mapping:
            kind = ph.class_of(i)
            family = next((f for f in ("ParticleModule", "Distribution") if kind.startswith(f)), None)
            model = next((e for e in nz.pkg.exports if e["size"] and nz.class_of(e["index"]) == kind), None)
            spare = next((j for j in mine if family and j not in used and nz.class_of(j).startswith(family)
                          and nz.class_of(j) != "ParticleModuleRequired"), None)
            if model is None or spare is None:
                raise ValueError("no spare object for a %s" % kind)
            claim(i, spare)
            retyped[spare] = model["index"]

    def ref_of(ref):
        if ref == 0:
            return 0
        if ref > 0 and ref in mapping:
            return mapping[ref]
        path = ph.path(ref)
        if ref < 0:
            for n, item in enumerate(nz.pkg.imports):
                if item["name"] == path[0] and nz.path(-n - 1) == path:
                    return -n - 1
        kind = ph.class_of(ref) if ref > 0 else ph.pkg.imports[-ref - 1]["class_name"]
        name = materials.get(path[0], path[0])
        found = _find(nz, name, kind)
        if found is None:
            raise ValueError("%s is not in this package" % name)
        return found

    changes = {mapping[i]: (translate(ph, nz, i, ref_of), i) for i in objects}
    order = [mapping[e] for e in wanted]
    if "drop" in spec:
        at = present.index(dropped[0])
        before = [e for e in present[:at] if e in kept]
        order = before + order + [e for e in kept if e not in before]
    return changes, retyped, ours, order


def _with_emitters(nz, system, order):
    buf = bytearray(nz.payload(system))
    _kind, at, size = properties(nz, system)["Emitters"]
    value = struct.pack("<%di" % (len(order) + 1), len(order), *order)
    struct.pack_into("<i", buf, at - 8, len(value))
    buf[at:at + size] = value
    return bytes(buf)


def copy_systems(data, ph_data, systems):
    """-> the package with each listed system animated as PH's.  systems: {name: spec}; a spec has "materials"
    (PH material -> ours), and optionally "from" (PH's system, when its name differs), "bring" and "drop"."""
    ph = Source(ph_data)
    for name, spec in sorted(systems.items()):
        nz = Source(data)
        changes, retyped, system, order = _plan(ph, nz, name, spec)
        replaced = {}
        for j, (blob, _i) in changes.items():
            net = start(ph, _i)[1]
            blob[net:net + 4] = nz.payload(j)[start(nz, j)[1]:][:4]       # this object's own NetIndex stays
            replaced[j] = bytes(blob)
        replaced[system] = _with_emitters(nz, system, order)
        out = bytearray(data)
        for j, model in retyped.items():         # the export's class and default object
            entry, like = nz.pkg.exports[j - 1]["entry"], nz.pkg.exports[model - 1]["entry"]
            out[entry:entry + 4] = data[like:like + 4]
            out[entry + 20:entry + 24] = data[like + 20:like + 24]
        data = upk_protected.rebuild(bytes(out), replaced)
    return data


def describe(data, system_name, materials=None, only=None):
    """What a system plays, free of object numbers, so two packages can be compared.  only: a set of emitters."""
    source = Source(data)
    system = source.system(system_name)

    def value(i, seen):
        buf = bytearray(source.payload(i))
        at, net = start(source, i)
        buf[net:net + 4] = bytes(4)
        words = []

        def on_name(at):
            words.append((at, source.pkg.names[struct.unpack_from("<i", buf, at)[0]]))

        def on_ref(at):
            ref = struct.unpack_from("<i", buf, at)[0]
            if ref > 0 and source.inside(ref, system) and ref not in seen:
                words.append((at, (source.class_of(ref), value(ref, seen + (ref,)))))
            else:
                name = source.path(ref)[0] if ref else ""
                words.append((at, (materials or {}).get(name, name)))

        if net:
            on_ref(0)
        tags(source.payload(i), at, source.pkg.names, on_name, on_ref)
        for at, word in words:
            buf[at:at + 4] = bytes(4)
        return (bytes(buf), tuple(word for _at, word in words))

    return [value(e, (e,)) for e in emitters(source, system)
            if switched_on(source, e) and (only is None or e in only)]


def plays_as_ph(data, ph_data, system_name, spec):
    """Whether what was brought over reads back as PH's."""
    ph, new = Source(ph_data), Source(data)
    wanted = brought(ph, new, system_name, spec)
    theirs = describe(ph_data, spec.get("from", system_name), spec["materials"], set(wanted))
    drawn = {spec["materials"].get(m, m) for m in (material_of(ph, e) for e in wanted)}
    ours = describe(data, system_name, only={e for e in emitters(new, new.system(system_name))
                                             if "drop" not in spec or material_of(new, e) in drawn})
    return ours == theirs


def set_lifetime(data, system_name, materials, seconds):
    """-> the package with the emitters drawing these materials (brought over, so nothing else shares their
    modules) gone after `seconds`.  Same size: only numbers change."""
    source, out = Source(data), bytearray(data)
    changed = 0
    for emitter in emitters(source, source.system(system_name)):
        if material_of(source, emitter) not in materials:
            continue
        for module in _reach(source, [emitter], source.system(system_name)):
            if source.class_of(module) != "ParticleModuleLifetime":
                continue
            base = source.pkg.exports[module - 1]["offset"]
            buf = source.payload(module)
            _kind, at, _size = properties(source, module)["Lifetime"]
            _end, found = tags(buf, at, source.pkg.names, lambda offset: None)
            inner = {key: (value, size) for key, _k, value, size in found}
            table, size = inner["LookupTable"]
            for n in range((size - 4) // 4):
                struct.pack_into("<f", out, base + table + 4 + 4 * n, seconds)
            curve = struct.unpack_from("<i", buf, inner["Distribution"][0])[0]
            constant = properties(source, curve).get("Constant")
            if constant:
                struct.pack_into("<f", out, source.pkg.exports[curve - 1]["offset"] + constant[1], seconds)
            changed += 1
    if not changed:
        raise ValueError("no lifetime to set")
    return bytes(out)
