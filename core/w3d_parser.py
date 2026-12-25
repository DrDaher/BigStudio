import struct
from dataclasses import dataclass, field
import numpy as np

from core.w3d_shader import W3DShader, parse_shaders

W3D_CHUNK_MESH = 0x00000000
W3D_CHUNK_VERTICES = 0x00000002
W3D_CHUNK_VERTEX_NORMALS = 0x00000003
W3D_CHUNK_MESH_HEADER3 = 0x0000001F
W3D_CHUNK_TRIANGLES = 0x00000020
W3D_CHUNK_HIERARCHY = 0x00000100
W3D_CHUNK_HIERARCHY_HEADER = 0x00000101
W3D_CHUNK_PIVOTS = 0x00000102
W3D_CHUNK_HLOD = 0x00000700
W3D_CHUNK_HLOD_HEADER = 0x00000701
W3D_CHUNK_HLOD_LOD_ARRAY = 0x00000702
W3D_CHUNK_HLOD_SUB_OBJECT = 0x00000704
W3D_CHUNK_SHADERS = 0x00000029
W3D_CHUNK_SHADER_IDS = 0x0000003A
W3D_CHUNK_TEXTURES = 0x00000030
W3D_CHUNK_TEXTURE = 0x00000031
W3D_CHUNK_TEXTURE_NAME = 0x00000032
W3D_CHUNK_MATERIAL_PASS = 0x00000038
W3D_CHUNK_TEXTURE_STAGE = 0x00000048
W3D_CHUNK_TEXTURE_IDS = 0x00000049
W3D_CHUNK_STAGE_TEXCOORDS = 0x0000004A
W3D_CHUNK_VERTEX_INFLUENCES = 0x0000000E
W3D_MESH_FLAG_GEOMETRY_TYPE_MASK = 0x000F0000
W3D_MESH_FLAG_GEOMETRY_TYPE_SKIN = 0x00020000

@dataclass
class W3DPivot:
    name: str
    parent: int
    translation: np.ndarray
    rotation: np.ndarray

@dataclass
class W3DAttachment:
    name: str
    pivot_index: int

@dataclass
class W3DMesh:
    name: str
    vertices: np.ndarray
    normals: np.ndarray
    triangles: np.ndarray
    texture_name: str = ""
    texcoords: np.ndarray | None = None
    bone_indices: np.ndarray | None = None
    is_skinned: bool = False
    original_vertices: np.ndarray | None = None
    original_normals: np.ndarray | None = None
    shaders: list[W3DShader] = field(default_factory=list)
    shader_ids: np.ndarray | None = None

    @property
    def shader(self):
        if not self.shaders:
            return None

        if self.shader_ids is not None and self.shader_ids.size:
            index = int(self.shader_ids[0])
        else:
            index = 0

        if 0 <= index < len(self.shaders):
            return self.shaders[index]

        return None

@dataclass
class W3DModel:
    meshes: list[W3DMesh]
    skeleton_name: str = ""
    skeleton: list[W3DPivot] | None = None
    attachments: list[W3DAttachment] = field(default_factory=list)

@dataclass
class W3DChunk:
    chunk_id: int
    data: bytes
    has_children: bool

def read_chunks(data):
    offset = 0
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError("Incomplete W3D chunk header")
        chunk_id, size_flags = struct.unpack_from("<II", data, offset)
        has_children = bool(size_flags & 0x80000000)
        size = size_flags & 0x7FFFFFFF
        start = offset + 8
        end = start + size
        if end > len(data):
            raise ValueError("Invalid W3D chunk size")
        yield W3DChunk(chunk_id, data[start:end], has_children)
        offset = end

def parse_mesh(data):
    name = "Unnamed Mesh"
    vertices = np.empty((0, 3), dtype=np.float32)
    normals = np.empty((0, 3), dtype=np.float32)
    triangles = np.empty((0, 3), dtype=np.uint32)
    texture_names = []
    texture_id = -1
    texcoords = None
    bone_indices = None
    is_skinned = False
    shaders = []
    shader_ids = None
    for chunk in read_chunks(data):
        if chunk.chunk_id == W3D_CHUNK_MESH_HEADER3:
            if len(chunk.data) >= 24:
                attributes = struct.unpack_from("<I", chunk.data, 4)[0]
                is_skinned = (attributes & W3D_MESH_FLAG_GEOMETRY_TYPE_MASK) == W3D_MESH_FLAG_GEOMETRY_TYPE_SKIN
                name = chunk.data[8:24].split(b"\x00", 1)[0].decode("ascii", errors="replace")
        elif chunk.chunk_id == W3D_CHUNK_VERTICES:
            vertices = np.frombuffer(chunk.data, dtype="<f4").reshape(-1, 3).copy()
        elif chunk.chunk_id == W3D_CHUNK_VERTEX_NORMALS:
            normals = np.frombuffer(chunk.data, dtype="<f4").reshape(-1, 3).copy()
        elif chunk.chunk_id == W3D_CHUNK_VERTEX_INFLUENCES:
            records = np.frombuffer(chunk.data, dtype="<u2").reshape(-1, 4)
            bone_indices = records[:, 0].copy()
        elif chunk.chunk_id == W3D_CHUNK_TRIANGLES:
            records = np.frombuffer(chunk.data, dtype="<u4").reshape(-1, 8)
            triangles = records[:, :3].copy()
        elif chunk.chunk_id == W3D_CHUNK_SHADERS:
            shaders = parse_shaders(chunk.data)
        elif chunk.chunk_id == W3D_CHUNK_TEXTURES:
            texture_names = parse_texture_names(chunk.data)
        elif chunk.chunk_id == W3D_CHUNK_MATERIAL_PASS:
            if texcoords is None:
                texture_id, texcoords = parse_material_pass(chunk.data)

                for item in read_chunks(chunk.data):
                    if item.chunk_id == W3D_CHUNK_SHADER_IDS:
                        if len(item.data) % 4 == 0:
                            shader_ids = np.frombuffer(
                                item.data,
                                dtype="<u4"
                            ).copy()
                        break
    if triangles.size and triangles.max() >= len(vertices):
        raise ValueError(f"Invalid triangle indices in mesh: {name}")
    texture_name = ""
    if 0 <= texture_id < len(texture_names):
        texture_name = texture_names[texture_id]
    if texcoords is not None and len(texcoords) != len(vertices):
        texcoords = None
    if bone_indices is not None and len(bone_indices) != len(vertices):
        raise ValueError(f"Invalid bone influences in mesh: {name}")
    return W3DMesh(
        name, vertices, normals, triangles,
        texture_name, texcoords, bone_indices, is_skinned,
        vertices.copy(), normals.copy(),
        shaders, shader_ids
    )

def parse_w3d(data):
    meshes = []
    pivots = []
    attachments = []
    skeleton_name = ""
    for chunk in read_chunks(data):
        if chunk.chunk_id == W3D_CHUNK_MESH:
            mesh = parse_mesh(chunk.data)
            if mesh.vertices.size and mesh.triangles.size:
                meshes.append(mesh)
        elif chunk.chunk_id == W3D_CHUNK_HIERARCHY:
            pivots = parse_hierarchy(chunk.data)
        elif chunk.chunk_id == W3D_CHUNK_HLOD:
            attachments = parse_hlod(chunk.data)
            skeleton_name = parse_skeleton_name(chunk.data)
    if not meshes:
        raise ValueError("No renderable meshes found in W3D file")
    if pivots:
        if attachments:
            apply_hierarchy(meshes, pivots, attachments)
        apply_skinning(meshes, pivots)
    if pivots and not skeleton_name:
        skeleton_name = parse_hierarchy_name(data)
    return W3DModel(meshes, skeleton_name, pivots or None, attachments)

def parse_hierarchy_name(data):
    for chunk in read_chunks(data):
        if chunk.chunk_id == W3D_CHUNK_HIERARCHY:
            for sub in read_chunks(chunk.data):
                if sub.chunk_id == W3D_CHUNK_HIERARCHY_HEADER:
                    if len(sub.data) >= 20:
                        return sub.data[4:20].split(b"\x00", 1)[0].decode("ascii", errors="replace")
    return ""

def parse_skeleton(data):
    for chunk in read_chunks(data):
        if chunk.chunk_id == W3D_CHUNK_HIERARCHY:
            pivots = parse_hierarchy(chunk.data)
            if pivots:
                return pivots
    raise ValueError("No skeleton hierarchy found in W3D file")

def parse_hierarchy(data):
    pivots = []
    for chunk in read_chunks(data):
        if chunk.chunk_id != W3D_CHUNK_PIVOTS:
            continue
        if len(chunk.data) % 60 != 0:
            raise ValueError("Invalid W3D pivot data")
        for offset in range(0, len(chunk.data), 60):
            name, parent, *values = struct.unpack_from("<16si10f", chunk.data, offset)
            name = name.split(b"\x00", 1)[0].decode("ascii", errors="replace")
            translation = np.array(values[0:3], dtype=np.float32)
            rotation = np.array(values[6:10], dtype=np.float32)
            pivots.append(W3DPivot(name, parent, translation, rotation))
    return pivots

def parse_skeleton_name(data):
    for chunk in read_chunks(data):
        if chunk.chunk_id == W3D_CHUNK_HLOD_HEADER:
            if len(chunk.data) >= 40:
                return chunk.data[24:40].split(b"\x00", 1)[0].decode("ascii", errors="replace")
    return ""

def parse_hlod(data):
    attachments = []
    for chunk in read_chunks(data):
        if chunk.chunk_id != W3D_CHUNK_HLOD_LOD_ARRAY:
            continue
        for sub in read_chunks(chunk.data):
            if sub.chunk_id != W3D_CHUNK_HLOD_SUB_OBJECT:
                continue
            if len(sub.data) != 36:
                raise ValueError("Invalid W3D attachment data")
            pivot_index, name = struct.unpack("<I32s", sub.data)
            name = name.split(b"\x00", 1)[0].decode("ascii", errors="replace")
            attachments.append(W3DAttachment(name, pivot_index))
        break
    return attachments

def quaternion_matrix(rotation):
    x, y, z, w = rotation
    norm = np.linalg.norm(rotation)
    if norm < 1e-8:
        return np.eye(3, dtype=np.float32)
    x, y, z, w = rotation / norm
    return np.array([
        [1 - 2*(y*y + z*z), 2*(x*y - z*w), 2*(x*z + y*w)],
        [2*(x*y + z*w), 1 - 2*(x*x + z*z), 2*(y*z - x*w)],
        [2*(x*z - y*w), 2*(y*z + x*w), 1 - 2*(x*x + y*y)]
    ], dtype=np.float32)

def build_pivot_transforms(pivots):
    transforms = {}
    visiting = set()
    def resolve(index):
        if index in transforms:
            return transforms[index]
        if index in visiting or not 0 <= index < len(pivots):
            raise ValueError("Invalid W3D pivot hierarchy")
        visiting.add(index)
        pivot = pivots[index]
        local = np.eye(4, dtype=np.float32)
        local[:3, :3] = quaternion_matrix(pivot.rotation)
        local[:3, 3] = pivot.translation
        if pivot.parent == -1:
            transforms[index] = local
        else:
            transforms[index] = resolve(pivot.parent) @ local
        visiting.remove(index)
        return transforms[index]
    for index in range(len(pivots)):
        resolve(index)
    return transforms

def apply_skinning(meshes, pivots):
    transforms = build_pivot_transforms(pivots)
    for mesh in meshes:
        if not mesh.is_skinned or mesh.bone_indices is None:
            continue
        for index in np.unique(mesh.bone_indices):
            if index not in transforms:
                raise ValueError(f"Invalid bone index: {index}")
            mask = mesh.bone_indices == index
            transform = transforms[index]
            rotation = transform[:3, :3]
            translation = transform[:3, 3]
            mesh.vertices[mask] = mesh.vertices[mask] @ rotation.T + translation
            if len(mesh.normals) == len(mesh.vertices):
                mesh.normals[mask] = mesh.normals[mask] @ rotation.T

def apply_hierarchy(meshes, pivots, attachments):
    transforms = build_pivot_transforms(pivots)
    mesh_lookup = {mesh.name.upper(): mesh for mesh in meshes}
    for attachment in attachments:
        name = attachment.name.rsplit(".", 1)[-1].upper()
        mesh = mesh_lookup.get(name)
        transform = transforms.get(attachment.pivot_index)
        if mesh is None or transform is None or mesh.is_skinned:
            continue
        rotation = transform[:3, :3]
        translation = transform[:3, 3]
        mesh.vertices = mesh.vertices @ rotation.T + translation
        if mesh.normals.size:
            mesh.normals = mesh.normals @ rotation.T

def parse_texture_names(data):
    names = []
    for chunk in read_chunks(data):
        if chunk.chunk_id == W3D_CHUNK_TEXTURE:
            name = ""
            for sub in read_chunks(chunk.data):
                if sub.chunk_id == W3D_CHUNK_TEXTURE_NAME:
                    name = sub.data.split(b"\x00", 1)[0].decode("ascii", errors="replace")
                    break
            names.append(name)
    return names

def parse_material_pass(data):
    texture_id = -1
    texcoords = None
    for chunk in read_chunks(data):
        if chunk.chunk_id != W3D_CHUNK_TEXTURE_STAGE:
            continue
        for sub in read_chunks(chunk.data):
            if sub.chunk_id == W3D_CHUNK_TEXTURE_IDS:
                if len(sub.data) >= 4:
                    texture_id = struct.unpack_from("<i", sub.data)[0]
            elif sub.chunk_id == W3D_CHUNK_STAGE_TEXCOORDS:
                texcoords = np.frombuffer(sub.data, dtype="<f4").reshape(-1, 2).copy()
        break
    return texture_id, texcoords