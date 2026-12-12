"""Quick GLB structure checks, using the standard library only."""

import struct, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def inspect_glb(path):
    raw = path.read_bytes()
    magic, version, length, js_size, tag = struct.unpack_from("<4sIII4s", raw)
    assert magic == b"glTF" and version == 2 and length == len(raw) and tag == b"JSON"
    doc = json.loads(raw[20 : 20 + js_size])
    n, typ = struct.unpack_from("<I4s", raw, 20 + js_size)
    assert typ == b"BIN\0" and 28 + js_size + n == len(raw)
    assert len(doc["buffers"]) == 1 and "uri" not in doc["buffers"][0]
    assert len(doc["meshes"]) == 9
    for buf in doc["bufferViews"]:
        assert buf.get("byteOffset", 0) + buf["byteLength"] <= n
    assert len(doc["images"]) >= 7
    assert all("bufferView" in im and "uri" not in im for im in doc["images"])
    assert all(
        "TEXCOORD_0" in p["attributes"] for m in doc["meshes"] for p in m["primitives"]
    )
    skin = next(m for m in doc["materials"] if m["name"].startswith("Fuji"))
    assert "metallicRoughnessTexture" in skin["pbrMetallicRoughness"]
    assert "normalTexture" in skin
    faces = sum(
        doc["accessors"][p["indices"]]["count"] // 3
        for m in doc["meshes"]
        for p in m["primitives"]
    )
    print(
        path.name,
        len(raw),
        "bytes",
        faces,
        "triangles",
        len(doc["images"]),
        "embedded textures",
    )
    return faces


if __name__ == "__main__":
    full = inspect_glb(ROOT / "models/fuji.glb")
    lite = inspect_glb(ROOT / "models/fuji-lite.glb")
    assert 0 < lite < full / 5
