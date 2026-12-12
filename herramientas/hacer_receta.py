"""Construye el ZIP público a partir de la ROM y la versión local de prueba."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import zipfile


ROM_MATCH = 8  # Dos palabras MIPS alineadas.
MODS = {
    "conker_participant_vectors": "conkerxl_mod",
    "conker_numeric_pilot": "conkerxl_menu_mod",
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def word_index(image):
    index = {}
    for start in range(0, len(image) - ROM_MATCH + 1, 4):
        index.setdefault(image[start:start + ROM_MATCH], start)
    return index


def encode_recipe(target, image, index):
    if len(target) % 4:
        raise ValueError("Se esperaba un binario de palabras MIPS alineadas")
    operations = []
    literal = bytearray()

    def flush():
        if literal:
            operations.append(["L", base64.b64encode(literal).decode("ascii")])
            literal.clear()

    pos = 0
    while pos < len(target):
        source = index.get(target[pos:pos + ROM_MATCH])
        if source is None:
            literal.extend(target[pos:pos + 4])
            pos += 4
            continue
        count = ROM_MATCH
        while (pos + count < len(target) and source + count < len(image)
               and target[pos + count] == image[source + count]):
            count += 1
        count -= count % 4
        flush()
        operations.append(["C", source, count])
        pos += count
    flush()

    rebuilt = bytearray()
    copied = 0
    for operation in operations:
        if operation[0] == "L":
            data = base64.b64decode(operation[1])
            if any(data[i:i + ROM_MATCH] in index for i in range(0, len(data) - ROM_MATCH + 1, 4)):
                raise ValueError("La receta dejaría palabras de la ROM en un tramo literal")
        else:
            source, size = operation[1:]
            data = image[source:source + size]
            copied += size
        rebuilt.extend(data)
    if rebuilt != target:
        raise ValueError("La receta no reconstruye el binario original")
    return {"bytes": len(target), "sha256": sha256(target),
            "bytes_desde_rom": copied, "operaciones": operations}


def make_exe_patch(official, patched):
    if len(official) != len(patched):
        raise ValueError("Los ejecutables originales y modificados tienen tamaños distintos")
    patches = []
    pos = 0
    while pos < len(official):
        if official[pos] == patched[pos]:
            pos += 1
            continue
        start = pos
        while pos < len(official) and (
            official[pos] != patched[pos] or (
                pos + 1 < len(official) and official[pos + 1] != patched[pos + 1]
                and pos - start < 64
            )
        ):
            pos += 1
        patches.append([start, patched[start:pos].hex()])
    rebuilt = bytearray(official)
    for start, encoded in patches:
        data = bytes.fromhex(encoded)
        rebuilt[start:start + len(data)] = data
    if rebuilt != patched:
        raise ValueError("El parche no reproduce el ejecutable de prueba")
    return {"formato": "CONKERXL-PARCHE-EXE-1", "sha256_oficial": sha256(official),
            "sha256_parcheado": sha256(patched),
            "bytes_cambiados": sum(len(code) // 2 for _, code in patches), "parches": patches}


def serialize(value):
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def package_contents(repo, native_test, metadata, official, image, version):
    index = word_index(image)
    generated = {}
    recipes = {}
    semver = version if version.count(".") == 2 else version + ".0"
    main_manifest = json.loads(metadata.read_bytes())
    main_manifest["version"] = semver

    for mod, prefix in MODS.items():
        with zipfile.ZipFile(native_test / "mods" / (mod + ".nrm")) as source:
            manifest = json.loads(source.read("mod.json"))
            if mod == "conker_numeric_pilot":
                manifest.update(version=semver, display_name="Conker XL - menu", authors=["AdictCoffee"],
                                enabled_by_default=True,
                                short_description="Menu numerico de jugadores de Conker XL / Conker XL numeric player menu.",
                                description="Opciones numericas del menu multijugador que usa Conker XL. / Numeric multiplayer menu options used by Conker XL.")
            else:
                manifest = main_manifest
            generated[prefix + "_syms.bin"] = source.read("mod_syms.bin")
            generated[prefix + ".json"] = serialize(manifest)
            recipes[mod] = encode_recipe(source.read("mod_binary.bin"), image, index)

    generated["conker_host_hooks.dll"] = (native_test / "mods" / "conker_host_hooks.dll").read_bytes()
    for name, data in generated.items():
        if name.endswith((".dll", ".bin")):
            # These files contain native code or symbol metadata. Check larger
            # matches to avoid misidentifying common numeric constants.
            if any(data[i:i + 32] in image for i in range(0, len(data) - 32 + 1, 4)
                   if len(set(data[i:i + 32])) >= 12):
                raise ValueError(f"{name} contiene una secuencia de la ROM")

    generated["recetas-mods.json"] = serialize({
        "formato": "CONKERXL-RECETAS-2", "imagen_sha1": hashlib.sha1(image).hexdigest(),
        "archivos": {name: sha256(data) for name, data in generated.items()}, "mods": recipes,
    })
    generated["parche-exe.json"] = serialize(
        make_exe_patch(official.read_bytes(), (native_test / "ConkerRecomp.exe").read_bytes())
    )
    files = {"datos/" + name: data for name, data in generated.items()}
    for name in ("INSTALAR.bat", "instalar.ps1", "JUGAR CONKER XL.bat", "LEEME - COMO INSTALAR.txt"):
        files[name] = (repo / "instalador" / name).read_bytes()
    files["LICENSE-GPL-3.0.txt"] = (repo / "LICENSE").read_bytes()
    files["CREDITOS.md"] = (repo / "CREDITOS.md").read_bytes()
    return files, recipes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    for name in ("rom", "native_test", "official_exe", "mod_json"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", args.version):
        parser.error("Usa una versión numérica como 1.0")

    repo = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(repo / "codigo/cbfd-native-source/recomp"))
    import unpack_rom
    image = bytes(unpack_rom.unpack(args.rom.read_bytes()))
    files, recipes = package_contents(repo, args.native_test, args.mod_json, args.official_exe, image, args.version)

    release = repo / "release"
    release.mkdir(exist_ok=True)
    package = "ConkerXL-" + args.version + "-Instalador"
    output = release / (package + ".zip")
    with tempfile.TemporaryDirectory(prefix=".conkerxl-", dir=release) as temp:
        candidate = Path(temp) / output.name
        with zipfile.ZipFile(candidate, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for name, data in sorted(files.items()):
                archive.writestr(package + "/" + name, data)
        with zipfile.ZipFile(candidate) as archive:
            if archive.testzip() is not None:
                raise ValueError("El ZIP generado no pasó su prueba de integridad")
        shutil.move(candidate, output)
    for name, recipe in recipes.items():
        print(f"{name}: {recipe['bytes_desde_rom']} de {recipe['bytes']} bytes se reconstruyen desde la ROM")
    print(f"ZIP verificado: {output}")


if __name__ == "__main__":
    main()
