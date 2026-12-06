"""Importeur glTF 2.0 / GLB limité aux primitives triangulées statiques.

Les données sont converties en MeshData/Material sans contexte OpenGL. Les
buffers externes et data: URI sont acceptés ; les URI qui sortent du dossier
du modèle, les extensions non prises en charge et les primitives non triangles
sont refusées explicitement.
"""
from __future__ import annotations

import base64
import json
import math
from pathlib import Path
import struct
from dataclasses import dataclass
from urllib.parse import unquote, unquote_to_bytes, urlparse

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from engine.geometry import MeshData
from engine.material import Material
from engine.math import Vector3


_GLB_MAGIC = b"glTF"
_GLB_JSON = 0x4E4F534A
_GLB_BIN = 0x004E4942
_MAX_MODEL_BYTES = 512 * 1024 * 1024
_MAX_ELEMENTS = 2_000_000
_COMPONENTS = {
    5120: ("b", 1, True), 5121: ("B", 1, True),
    5122: ("h", 2, True), 5123: ("H", 2, True),
    5125: ("I", 4, True), 5126: ("f", 4, False),
}
_TYPE_WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


@dataclass(frozen=True, slots=True)
class ImportedPrimitive:
    """Primitive indépendante du GPU issue d'un mesh glTF."""

    name: str
    mesh: MeshData
    material: Material
    source_mesh_index: int
    primitive_index: int


class GltfImportError(ValueError):
    """Fichier glTF invalide ou contenant une fonction non prise en charge."""


class GltfImporter:
    """Charge les attributs géométriques et les matériaux PBR principaux."""

    @classmethod
    def load(cls, filename: str | Path) -> tuple[ImportedPrimitive, ...]:
        from engine.geometry import MeshData
        path = Path(filename).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Modèle glTF introuvable : {path}")
        if path.stat().st_size > _MAX_MODEL_BYTES:
            raise GltfImportError("Le fichier modèle dépasse la limite de 512 Mio.")
        try:
            raw = path.read_bytes()
            if raw[:4] == _GLB_MAGIC:
                document, binary = cls._read_glb(raw)
            else:
                document = json.loads(raw.decode("utf-8-sig"))
                binary = None
        except (OSError, UnicodeError, json.JSONDecodeError, struct.error) as error:
            raise GltfImportError(f"Impossible de lire le modèle glTF : {error}") from error
        if not isinstance(document, dict) or document.get("asset", {}).get("version") != "2.0":
            raise GltfImportError("Seuls les fichiers glTF 2.0 sont pris en charge.")
        if document.get("extensionsRequired"):
            raise GltfImportError("Le modèle exige des extensions glTF non prises en charge.")
        buffers = cls._load_buffers(document, path.parent, binary)
        images = cls._image_paths(document, path.parent)
        materials = [cls._material(item, document, images) for item in document.get("materials", [])]
        meshes = document.get("meshes", [])
        if not isinstance(meshes, list):
            raise GltfImportError("La propriété meshes doit être une liste.")
        output: list[ImportedPrimitive] = []
        for mesh_index, mesh_def in enumerate(meshes):
            if not isinstance(mesh_def, dict):
                raise GltfImportError("Définition de mesh invalide.")
            primitives = mesh_def.get("primitives", [])
            if not isinstance(primitives, list):
                raise GltfImportError("La liste primitives est invalide.")
            for primitive_index, primitive in enumerate(primitives):
                if not isinstance(primitive, dict):
                    raise GltfImportError("Définition de primitive invalide.")
                if primitive.get("mode", 4) != 4:
                    raise GltfImportError("Seules les primitives TRIANGLES (mode 4) sont prises en charge.")
                if primitive.get("targets"):
                    raise GltfImportError("Les morph targets glTF ne sont pas encore pris en charge.")
                attributes = primitive.get("attributes", {})
                if not isinstance(attributes, dict) or "POSITION" not in attributes:
                    raise GltfImportError("Chaque primitive doit contenir POSITION.")
                positions_raw = cls._accessor(document, buffers, attributes["POSITION"], "VEC3")
                positions = tuple(Vector3(*map(float, item)) for item in positions_raw)
                if not positions or len(positions) > _MAX_ELEMENTS:
                    raise GltfImportError("Nombre de sommets vide ou supérieur à la limite.")
                normals_raw = None
                if "NORMAL" in attributes:
                    normals_raw = cls._accessor(document, buffers, attributes["NORMAL"], "VEC3")
                    if len(normals_raw) != len(positions):
                        raise GltfImportError("Le nombre de normales ne correspond pas aux positions.")
                uvs_raw = None
                if "TEXCOORD_0" in attributes:
                    uvs_raw = cls._accessor(document, buffers, attributes["TEXCOORD_0"], "VEC2")
                    if len(uvs_raw) != len(positions):
                        raise GltfImportError("Le nombre d'UV ne correspond pas aux positions.")
                if "indices" in primitive:
                    index_values = cls._accessor(document, buffers, primitive["indices"], "SCALAR")
                    indices = tuple(int(value[0]) for value in index_values)
                else:
                    indices = tuple(range(len(positions)))
                if not indices or len(indices) % 3 or len(indices) > _MAX_ELEMENTS * 3:
                    raise GltfImportError("Les indices doivent former des triangles valides.")
                if any(index < 0 or index >= len(positions) for index in indices):
                    raise GltfImportError("Un indice référence un sommet inexistant.")
                normals = (
                    tuple(Vector3(*map(float, item)) for item in normals_raw)
                    if normals_raw is not None else cls._generate_normals(positions, indices)
                )
                uvs = tuple(tuple(map(float, item)) for item in uvs_raw) if uvs_raw is not None else ()
                material_index = primitive.get("material")
                if material_index is None:
                    material = Material()
                elif (isinstance(material_index, bool) or not isinstance(material_index, int)
                      or not 0 <= material_index < len(materials)):
                    raise GltfImportError("Indice de matériau glTF invalide.")
                else:
                    material = materials[material_index]
                mesh_name = str(mesh_def.get("name") or f"Mesh_{mesh_index}")
                mesh_name = f"{mesh_name}_{primitive_index}"
                try:
                    mesh_data = MeshData(positions, indices, normals, uvs, mesh_name)
                except (TypeError, ValueError) as error:
                    raise GltfImportError(f"Géométrie invalide dans {mesh_name} : {error}") from error
                output.append(ImportedPrimitive(mesh_name, mesh_data, material, mesh_index, primitive_index))
        if not output:
            raise GltfImportError("Le fichier ne contient aucune primitive triangulée.")
        return tuple(output)

    @classmethod
    def dependencies(cls, filename: str | Path) -> tuple[Path, ...]:
        """Liste les buffers et images externes requis par un glTF/GLB."""
        path = Path(filename).expanduser().resolve()
        raw = path.read_bytes()
        if raw[:4] == _GLB_MAGIC:
            document, _ = cls._read_glb(raw)
        else:
            document = json.loads(raw.decode("utf-8-sig"))
        if not isinstance(document, dict) or document.get("asset", {}).get("version") != "2.0":
            raise GltfImportError("Seuls les fichiers glTF 2.0 sont pris en charge.")
        dependencies: list[Path] = []
        for collection in ("buffers", "images"):
            for entry in document.get(collection, []):
                uri = entry.get("uri") if isinstance(entry, dict) else None
                if uri is None or (isinstance(uri, str) and uri.startswith("data:")):
                    continue
                if not isinstance(uri, str):
                    raise GltfImportError("URI de dépendance invalide.")
                parsed = urlparse(uri)
                decoded = unquote(parsed.path)
                if parsed.scheme or parsed.netloc or not decoded or "\\" in decoded:
                    raise GltfImportError("URI de dépendance externe invalide.")
                relative = Path(decoded)
                if relative.is_absolute() or any(part in ("", ".", "..") for part in relative.parts):
                    raise GltfImportError("URI de dépendance sortant du dossier du modèle.")
                candidate = (path.parent / relative).resolve()
                try:
                    candidate.relative_to(path.parent.resolve())
                except ValueError as error:
                    raise GltfImportError("Dépendance externe hors du dossier du modèle refusée.") from error
                if not candidate.is_file():
                    raise GltfImportError(f"Dépendance glTF manquante : {decoded}")
                dependencies.append(candidate)
        return tuple(dict.fromkeys(dependencies))

    @staticmethod
    def _read_glb(raw: bytes) -> tuple[dict, bytes | None]:
        if len(raw) < 20:
            raise GltfImportError("En-tête GLB tronqué.")
        magic, version, declared_length = struct.unpack_from("<4sII", raw, 0)
        if magic != _GLB_MAGIC or version != 2 or declared_length != len(raw):
            raise GltfImportError("En-tête GLB invalide (magic, version ou longueur).")
        offset, document, binary = 12, None, None
        while offset < len(raw):
            if offset + 8 > len(raw):
                raise GltfImportError("En-tête de chunk GLB tronqué.")
            length, kind = struct.unpack_from("<II", raw, offset)
            offset += 8
            end = offset + length
            if end > len(raw):
                raise GltfImportError("Chunk GLB tronqué.")
            chunk = raw[offset:end]
            offset = end
            if kind == _GLB_JSON and document is None:
                document = json.loads(chunk.rstrip(b" \t\r\n\x00").decode("utf-8"))
            elif kind == _GLB_BIN and binary is None:
                binary = chunk
        if document is None:
            raise GltfImportError("Chunk JSON absent du GLB.")
        return document, binary

    @classmethod
    def _load_buffers(cls, document: dict, directory: Path, binary: bytes | None) -> tuple[bytes, ...]:
        result = []
        for index, definition in enumerate(document.get("buffers", [])):
            if not isinstance(definition, dict):
                raise GltfImportError("Définition de buffer invalide.")
            uri = definition.get("uri")
            if uri is None:
                if index != 0 or binary is None:
                    raise GltfImportError("Buffer sans URI mais chunk BIN absent.")
                data = binary
            elif isinstance(uri, str) and uri.startswith("data:"):
                try:
                    header, payload = uri.split(",", 1)
                    data = base64.b64decode(payload, validate=True) if ";base64" in header else unquote_to_bytes(payload)
                except (ValueError, base64.binascii.Error) as error:
                    raise GltfImportError("Data URI de buffer invalide.") from error
            elif isinstance(uri, str):
                decoded = unquote(uri)
                candidate = (directory / decoded).resolve()
                try:
                    candidate.relative_to(directory.resolve())
                except ValueError as error:
                    raise GltfImportError("URI de buffer hors du dossier du modèle refusée.") from error
                if not candidate.is_file() or candidate.stat().st_size > _MAX_MODEL_BYTES:
                    raise GltfImportError(f"Buffer externe absent ou trop volumineux : {decoded}")
                data = candidate.read_bytes()
            else:
                raise GltfImportError("URI de buffer invalide.")
            declared = definition.get("byteLength")
            if isinstance(declared, bool) or not isinstance(declared, int) or declared < 0 or len(data) < declared:
                raise GltfImportError("Longueur de buffer invalide ou données tronquées.")
            result.append(data)
        return tuple(result)

    @staticmethod
    def _image_paths(document: dict, directory: Path) -> list[str | None]:
        paths: list[str | None] = []
        for image in document.get("images", []):
            uri = image.get("uri") if isinstance(image, dict) else None
            if not isinstance(uri, str) or uri.startswith("data:"):
                paths.append(None)
                continue
            candidate = (directory / unquote(uri)).resolve()
            try:
                candidate.relative_to(directory.resolve())
            except ValueError as error:
                raise GltfImportError("URI d'image hors du dossier du modèle refusée.") from error
            paths.append(str(candidate) if candidate.is_file() else None)
        return paths

    @classmethod
    def _material(cls, definition: dict, document: dict, images: list[str | None]) -> Material:
        pbr = definition.get("pbrMetallicRoughness", {})
        base = pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0])
        if not isinstance(base, list) or len(base) != 4:
            raise GltfImportError("baseColorFactor doit contenir RGBA.")
        emissive = definition.get("emissiveFactor", [0.0, 0.0, 0.0])
        if not isinstance(emissive, list) or len(emissive) != 3:
            raise GltfImportError("emissiveFactor doit contenir RGB.")
        texture_path = None
        texture = pbr.get("baseColorTexture")
        if texture is not None:
            texture_index = texture.get("index")
            textures = document.get("textures", [])
            if isinstance(texture_index, bool) or not isinstance(texture_index, int) or not 0 <= texture_index < len(textures):
                raise GltfImportError("Indice de texture baseColor invalide.")
            source = textures[texture_index].get("source")
            if isinstance(source, int) and 0 <= source < len(images):
                texture_path = images[source]
        try:
            return Material(
                base_color=tuple(float(value) for value in base[:3]),
                metallic=float(pbr.get("metallicFactor", 1.0)),
                roughness=float(pbr.get("roughnessFactor", 1.0)),
                emissive=tuple(float(value) for value in emissive),
                texture_path=texture_path,
            )
        except (TypeError, ValueError) as error:
            raise GltfImportError(f"Paramètres PBR invalides : {error}") from error

    @classmethod
    def _accessor(cls, document: dict, buffers: tuple[bytes, ...], index: int, expected_type: str):
        accessors = document.get("accessors", [])
        views = document.get("bufferViews", [])
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(accessors):
            raise GltfImportError("Indice d'accessor invalide.")
        accessor = accessors[index]
        if not isinstance(accessor, dict) or accessor.get("type") != expected_type:
            raise GltfImportError(f"Accessor attendu de type {expected_type}.")
        if "sparse" in accessor:
            raise GltfImportError("Les accessors sparse ne sont pas encore pris en charge.")
        count, component_type = accessor.get("count"), accessor.get("componentType")
        if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= _MAX_ELEMENTS:
            raise GltfImportError("Nombre d'éléments d'accessor invalide.")
        if isinstance(component_type, bool) or not isinstance(component_type, int) or component_type not in _COMPONENTS:
            raise GltfImportError("Type de composant d'accessor inconnu.")
        fmt, size, integer = _COMPONENTS[component_type]
        width = _TYPE_WIDTH[expected_type]
        view_index = accessor.get("bufferView")
        if isinstance(view_index, bool) or not isinstance(view_index, int) or not 0 <= view_index < len(views):
            raise GltfImportError("bufferView absent ou invalide.")
        view = views[view_index]
        buffer_index = view.get("buffer")
        if isinstance(buffer_index, bool) or not isinstance(buffer_index, int) or not 0 <= buffer_index < len(buffers):
            raise GltfImportError("Référence de buffer invalide.")
        data = buffers[buffer_index]
        view_offset = view.get("byteOffset", 0)
        accessor_offset = accessor.get("byteOffset", 0)
        stride = view.get("byteStride", size * width)
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in (view_offset, accessor_offset)):
            raise GltfImportError("Offset de buffer invalide.")
        if isinstance(stride, bool) or not isinstance(stride, int) or stride < size * width or stride > 252:
            raise GltfImportError("ByteStride invalide.")
        view_length = view.get("byteLength")
        if isinstance(view_length, bool) or not isinstance(view_length, int) or view_length < 0:
            raise GltfImportError("ByteLength de bufferView invalide.")
        start = view_offset + accessor_offset
        last = start + (count - 1) * stride + size * width
        if last > view_offset + view_length or last > len(data):
            raise GltfImportError("Accessor hors des limites du bufferView.")
        normalized = accessor.get("normalized", False)
        if not isinstance(normalized, bool):
            raise GltfImportError("normalized doit être booléen.")
        if normalized and not integer:
            raise GltfImportError("Un accessor flottant ne peut pas être normalisé.")
        unpack = struct.Struct("<" + fmt * width).unpack_from
        output = []
        for element in range(count):
            values = unpack(data, start + element * stride)
            if normalized:
                maximum = {5120: 127.0, 5121: 255.0, 5122: 32767.0, 5123: 65535.0, 5125: 4294967295.0}[component_type]
                values = tuple(max(-1.0, value / maximum) if component_type in (5120, 5122) else value / maximum for value in values)
            output.append(values)
        return output

    @staticmethod
    def _generate_normals(positions: tuple[Vector3, ...], indices: tuple[int, ...]) -> tuple[Vector3, ...]:
        accum = [Vector3.ZERO for _ in positions]
        for offset in range(0, len(indices), 3):
            a, b, c = (positions[indices[offset + i]] for i in range(3))
            normal = (b - a).cross(c - a)
            if normal.length_squared() <= 1e-16:
                continue
            for index in indices[offset:offset + 3]:
                accum[index] = accum[index] + normal
        result = []
        for normal in accum:
            if normal.length_squared() <= 1e-16:
                raise GltfImportError("Impossible de générer une normale pour un sommet isolé ou dégénéré.")
            result.append(normal.normalized())
        return tuple(result)
