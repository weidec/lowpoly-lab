"""Binary glTF 2.0 (GLB) and Wavefront OBJ/MTL exporters using only stdlib."""

from __future__ import annotations

import json
import struct
from typing import Any

from .mesh import Mesh, corner_key
from .palettes import PALETTES, ROLE_FINISH, ROLE_ORDER, hex_to_linear, hex_to_rgb

GENERATOR = "LowPoly Lab 1.0.0"
GLB_MAGIC = 0x46546C67
GLB_JSON_CHUNK = 0x4E4F534A
GLB_BIN_CHUNK = 0x004E4942


def _role_order(roles: set[str]) -> list[str]:
    return [role for role in ROLE_ORDER if role in roles]


def _pad4(binary: bytearray, fill: int = 0) -> None:
    while len(binary) % 4:
        binary.append(fill)


def export_glb(mesh: Mesh, palette_id: str, asset_name: str) -> bytes:
    """Serialize a Mesh as a self-contained, spec-shaped binary glTF 2.0 file."""
    palette = PALETTES[palette_id]
    used_roles = _role_order(mesh.used_roles())
    binary = bytearray()
    buffer_views: list[dict[str, Any]] = []
    accessors: list[dict[str, Any]] = []
    materials: list[dict[str, Any]] = []
    primitives: list[dict[str, Any]] = []

    def add_view(payload: bytes, target: int) -> int:
        _pad4(binary)
        offset = len(binary)
        binary.extend(payload)
        buffer_views.append(
            {
                "buffer": 0,
                "byteOffset": offset,
                "byteLength": len(payload),
                "target": target,
            }
        )
        return len(buffer_views) - 1

    for material_index, role in enumerate(used_roles):
        # Local per-role vertex dedup on (position, flat normal, shade).
        local: dict[tuple[object, ...], int] = {}
        positions: list[float] = []
        normals: list[float] = []
        colors: list[float] = []
        indices: list[int] = []
        for face in mesh.faces:
            if face.role != role:
                continue
            for corner in range(3):
                key = corner_key(mesh, face, corner)
                found = local.get(key)
                if found is None:
                    found = len(local)
                    local[key] = found
                    px, py, pz = mesh.vertices[face.indices()[corner]]
                    positions.extend((px, py, pz))
                    normals.extend(face.normal)
                    colors.extend((face.shade, face.shade, face.shade))
                indices.append(found)

        vertex_count = len(local)
        if vertex_count == 0 or not indices:
            continue
        if vertex_count > 65535:
            index_component = 5125
            index_bytes = struct.pack(f"<{len(indices)}I", *indices)
        else:
            index_component = 5123
            index_bytes = struct.pack(f"<{len(indices)}H", *indices)

        pos_bytes = struct.pack(f"<{len(positions)}f", *positions)
        norm_bytes = struct.pack(f"<{len(normals)}f", *normals)
        color_bytes = struct.pack(f"<{len(colors)}f", *colors)

        pos_view = add_view(pos_bytes, 34962)
        norm_view = add_view(norm_bytes, 34962)
        color_view = add_view(color_bytes, 34962)
        index_view = add_view(index_bytes, 34963)

        xs, ys, zs = positions[0::3], positions[1::3], positions[2::3]
        pos_accessor = len(accessors)
        accessors.append(
            {
                "bufferView": pos_view,
                "componentType": 5126,
                "count": vertex_count,
                "type": "VEC3",
                "min": [min(xs), min(ys), min(zs)],
                "max": [max(xs), max(ys), max(zs)],
            }
        )
        norm_accessor = len(accessors)
        accessors.append(
            {
                "bufferView": norm_view,
                "componentType": 5126,
                "count": vertex_count,
                "type": "VEC3",
            }
        )
        color_accessor = len(accessors)
        accessors.append(
            {
                "bufferView": color_view,
                "componentType": 5126,
                "count": vertex_count,
                "type": "VEC3",
            }
        )
        index_accessor = len(accessors)
        accessors.append(
            {
                "bufferView": index_view,
                "componentType": index_component,
                "count": len(indices),
                "type": "SCALAR",
            }
        )

        roughness, metallic, emissive_strength = ROLE_FINISH[role]
        rgb = hex_to_linear(palette["colors"][role])
        material: dict[str, Any] = {
            "name": role,
            "pbrMetallicRoughness": {
                "baseColorFactor": [rgb[0], rgb[1], rgb[2], 1.0],
                "metallicFactor": metallic,
                "roughnessFactor": roughness,
            },
            "doubleSided": True,
            "extras": {"role": role, "displayColor": palette["colors"][role]},
        }
        if emissive_strength > 0:
            material["emissiveFactor"] = [
                rgb[0] * emissive_strength,
                rgb[1] * emissive_strength,
                rgb[2] * emissive_strength,
            ]
        materials.append(material)
        primitives.append(
            {
                "attributes": {
                    "POSITION": pos_accessor,
                    "NORMAL": norm_accessor,
                    "COLOR_0": color_accessor,
                },
                "indices": index_accessor,
                "material": material_index,
                "mode": 4,
            }
        )

    if not primitives:
        raise ValueError("cannot export an empty mesh")

    _pad4(binary)
    gltf: dict[str, Any] = {
        "asset": {
            "version": "2.0",
            "generator": GENERATOR,
            "extras": {"palette": palette_id, "asset": asset_name},
        },
        "scene": 0,
        "scenes": [{"name": asset_name, "nodes": [0]}],
        "nodes": [{"name": asset_name, "mesh": 0}],
        "meshes": [{"name": asset_name, "primitives": primitives}],
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(binary)}],
    }
    json_bytes = json.dumps(gltf, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    json_pad = (4 - len(json_bytes) % 4) % 4
    json_chunk = json_bytes + b" " * json_pad

    total_length = 12 + 8 + len(json_chunk) + 8 + len(binary)
    header = struct.pack("<III", GLB_MAGIC, 2, total_length)
    json_header = struct.pack("<II", len(json_chunk), GLB_JSON_CHUNK)
    bin_header = struct.pack("<II", len(binary), GLB_BIN_CHUNK)
    return header + json_header + json_chunk + bin_header + bytes(binary)


def parse_glb(data: bytes) -> tuple[dict[str, Any], bytes]:
    """Read a GLB back into (json, binary). Handy for smoke checks and tests."""
    if len(data) < 20:
        raise ValueError("GLB is too short")
    magic, version, total = struct.unpack_from("<III", data, 0)
    if magic != GLB_MAGIC or version != 2:
        raise ValueError("not a glTF 2.0 binary")
    if total != len(data):
        raise ValueError("GLB length header does not match file size")
    offset = 12
    gltf: dict[str, Any] | None = None
    binary = b""
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError("truncated GLB chunk header")
        chunk_len, chunk_type = struct.unpack_from("<II", data, offset)
        offset += 8
        chunk = data[offset : offset + chunk_len]
        if len(chunk) != chunk_len or chunk_len % 4:
            raise ValueError("invalid GLB chunk length")
        offset += chunk_len
        if chunk_type == GLB_JSON_CHUNK:
            gltf = json.loads(chunk.decode("utf-8"))
        elif chunk_type == GLB_BIN_CHUNK:
            binary = chunk
    if gltf is None:
        raise ValueError("GLB has no JSON chunk")
    if gltf.get("asset", {}).get("version") != "2.0":
        raise ValueError("unexpected glTF asset version")
    return gltf, binary


def export_mtl(mesh: Mesh, palette_id: str) -> str:
    palette = PALETTES[palette_id]
    lines = [f"# LowPoly Lab materials for palette {palette_id}", ""]
    for role in _role_order(mesh.used_roles()):
        hex_color = palette["colors"][role]
        r, g, b_ = hex_to_rgb(hex_color)
        roughness, metallic, emissive = ROLE_FINISH[role]
        ns = max(8.0, (1.0 - roughness) * 180.0)
        ks = 0.12 + metallic * 0.5
        lines.extend(
            [
                f"newmtl {role}",
                f"Ka 0.08 0.08 0.08",
                f"Kd {r:.6f} {g:.6f} {b_:.6f}",
                f"Ks {ks:.4f} {ks:.4f} {ks:.4f}",
                f"Ns {ns:.2f}",
                f"Pm {metallic:.3f}",
                "d 1.0",
                "illum 2",
            ]
        )
        if emissive > 0:
            lines.append(f"Ke {r * emissive:.6f} {g * emissive:.6f} {b_ * emissive:.6f}")
        lines.append("")
    return "\n".join(lines) + "\n"


def export_obj(mesh: Mesh, palette_id: str, asset_name: str, mtl_filename: str) -> str:
    """Wavefront OBJ with shared position indices, flat normals and usemtl groups."""
    lines = [
        "# LowPoly Lab - procedural low-poly asset",
        f"# asset: {asset_name}",
        f"# palette: {palette_id}",
        f"mtllib {mtl_filename}",
        f"o {asset_name}",
    ]
    for x, y, z in mesh.vertices:
        lines.append(f"v {x:.6f} {y:.6f} {z:.6f}")

    normal_lookup: dict[tuple[float, float, float], int] = {}
    normal_list: list[tuple[float, float, float]] = []
    face_normal_indices: list[int] = []
    for face in mesh.faces:
        key = (round(face.normal[0], 5), round(face.normal[1], 5), round(face.normal[2], 5))
        index = normal_lookup.get(key)
        if index is None:
            index = len(normal_list)
            normal_lookup[key] = index
            normal_list.append(face.normal)
        face_normal_indices.append(index)
    for nx, ny, nz in normal_list:
        lines.append(f"vn {nx:.6f} {ny:.6f} {nz:.6f}")

    face_lookup = list(zip(mesh.faces, face_normal_indices))
    for role in _role_order(mesh.used_roles()):
        lines.append(f"g {role}")
        lines.append(f"usemtl {role}")
        for face, n_idx in face_lookup:
            if face.role != role:
                continue
            a, b_, c = face.indices()
            n = n_idx + 1
            lines.append(f"f {a + 1}//{n} {b_ + 1}//{n} {c + 1}//{n}")
    return "\n".join(lines) + "\n"
