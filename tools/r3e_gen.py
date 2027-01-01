"""Génère vendor/r3e/r3e_struct.py (structures ctypes) depuis vendor/r3e/r3e.h (API officielle RaceRoom, domaine public).
Usage : uv run python tools/r3e_gen.py"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
src = (ROOT / "vendor/r3e/r3e.h").read_text(encoding="utf-8")
src = re.sub(r"//[^\n]*", "", src)
src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
consts = {m.group(1): int(m.group(2)) for m in re.finditer(r"\b(R3E_\w+)\s*=\s*(-?\d+)", src)}
enums = set(re.findall(r"typedef enum\s*\{[^}]*\}\s*(\w+)\s*;", src))
BASE = {"r3e_int32": "C.c_int32", "r3e_float32": "C.c_float", "r3e_float64": "C.c_double", "r3e_u8char": "C.c_uint8"}
out = [
    '"""Généré par tools/r3e_gen.py depuis r3e.h (RaceRoom, domaine public). Ne pas modifier à la main."""',
    "",
    "import ctypes as C",
    "",
]
out += [f"{k} = {v}" for k, v in consts.items()] + [""]
for body, name in re.findall(r"typedef struct\s*\{(.*?)\}\s*(\w+)\s*;", src, re.S):
    fields = []
    for decl in body.split(";"):
        decl = " ".join(decl.split())
        if not decl:
            continue
        m = re.match(r"(\w+)\s+(\w+)((?:\[\w+\])*)$", decl)
        if not m:
            raise SystemExit(f"déclaration non comprise dans {name} : {decl!r}")
        typ, field, dims = m.groups()
        t = BASE.get(typ) or ("C.c_int32" if typ in enums else typ)
        for d in reversed(re.findall(r"\[(\w+)\]", dims)):
            t = f"({t} * {d})"
        fields.append(f'        ("{field}", {t}),')
    out += [f"class {name}(C.Structure):", "    _pack_ = 1", "    _fields_ = ["] + fields + ["    ]", "", ""]
(ROOT / "vendor/r3e/r3e_struct.py").write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
print("ok", len(out), "lignes")
