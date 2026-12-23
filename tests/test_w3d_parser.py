import struct

import numpy as np
import pytest

from core.w3d_parser import (
    read_chunks,
    parse_w3d,
    parse_skeleton,
    parse_hierarchy_name,
    build_pivot_transforms,
    quaternion_matrix,
    apply_skinning,
    W3DPivot,
)


VERTICES = np.array([
    [0, 0, 0],
    [1, 0, 0],
    [0, 1, 0],
], dtype=np.float32)

NORMALS = np.array([
    [0, 0, 1],
    [0, 0, 1],
    [0, 0, 1],
], dtype=np.float32)


def chunk(chunk_id, data, children=False):
    size = len(data)

    if children:
        size |= 0x80000000

    return struct.pack("<II", chunk_id, size) + data


def mesh_data(skinned=False, indices=(0, 1, 2), bones=(0, 1, 1)):
    attributes = 0x00020000 if skinned else 0

    header = struct.pack(
        "<II16s", 0x00040002, attributes, b"TESTMESH"
    )

    triangles = struct.pack(
        "<8I", *indices, 0, 0, 0, 0, 0
    )

    data = (
        chunk(0x1F, header)
        + chunk(0x02, VERTICES.astype("<f4").tobytes())
        + chunk(0x03, NORMALS.astype("<f4").tobytes())
        + chunk(0x20, triangles)
    )

    if skinned:
        influences = b"".join(
            struct.pack("<4H", bone, 0, 0, 0)
            for bone in bones
        )
        data += chunk(0x0E, influences)

    textures = chunk(
        0x31,
        chunk(0x32, b"TEST.DDS" + bytes(1)),
        children=True,
    )

    texcoords = struct.pack(
        "<6f", 0, 0, 1, 0, 0, 1
    )

    stage = (
        chunk(0x49, struct.pack("<i", 0))
        + chunk(0x4A, texcoords)
    )

    data += chunk(0x30, textures, children=True)

    data += chunk(
        0x38,
        chunk(0x48, stage, children=True),
        children=True,
    )

    return chunk(0x00, data, children=True)


def hierarchy_data():
    header = struct.pack(
        "<I16sI3f",
        0x00040000, b"TESTSKEL", 2, 0, 0, 0,
    )

    root = struct.pack(
        "<16si10f",
        b"ROOT", -1,
        2, 0, 0,
        0, 0, 0,
        0, 0, 0, 1,
    )

    child = struct.pack(
        "<16si10f",
        b"CHILD", 0,
        0, 3, 0,
        0, 0, 0,
        0, 0, 0, 1,
    )

    return chunk(
        0x100,
        chunk(0x101, header)
        + chunk(0x102, root + child),
        children=True,
    )


def hlod_data():
    header = struct.pack(
        "<II16s16s",
        0x00010000, 1, b"TESTMODEL", b"TESTSKEL",
    )

    attachment = struct.pack(
        "<I32s", 1, b"TESTMODEL.TESTMESH"
    )

    return chunk(
        0x700,
        chunk(0x701, header)
        + chunk(
            0x702,
            chunk(0x704, attachment),
            children=True,
        ),
        children=True,
    )


def test_chunk_reader():
    data = chunk(0x123, b"test", children=True)
    result = list(read_chunks(data))

    assert len(result) == 1
    assert result[0].chunk_id == 0x123
    assert result[0].data == b"test"
    assert result[0].has_children


def test_incomplete_chunk_header():
    with pytest.raises(ValueError):
        list(read_chunks(b"123"))


def test_invalid_chunk_size():
    with pytest.raises(ValueError):
        list(read_chunks(struct.pack("<II", 1, 100)))


def test_static_mesh():
    model = parse_w3d(mesh_data())
    assert len(model.meshes) == 1

    mesh = model.meshes[0]

    assert mesh.name == "TESTMESH"
    assert not mesh.is_skinned
    assert model.skeleton is None

    np.testing.assert_array_equal(mesh.vertices, VERTICES)
    np.testing.assert_array_equal(mesh.normals, NORMALS)
    np.testing.assert_array_equal(mesh.triangles, [[0, 1, 2]])


def test_texture_coordinates():
    mesh = parse_w3d(mesh_data()).meshes[0]

    assert mesh.texture_name == "TEST.DDS"

    np.testing.assert_array_equal(
        mesh.texcoords,
        [[0, 0], [1, 0], [0, 1]],
    )


def test_original_geometry_preserved():
    mesh = parse_w3d(mesh_data()).meshes[0]

    mesh.vertices[0] = [99, 99, 99]
    mesh.normals[0] = [1, 0, 0]

    np.testing.assert_array_equal(
        mesh.original_vertices, VERTICES
    )

    np.testing.assert_array_equal(
        mesh.original_normals, NORMALS
    )


def test_invalid_triangle_indices():
    with pytest.raises(ValueError):
        parse_w3d(mesh_data(indices=(0, 1, 99)))


def test_invalid_bone_influence_count():
    with pytest.raises(ValueError):
        parse_w3d(mesh_data(skinned=True, bones=(0, 1)))


def test_missing_mesh():
    with pytest.raises(ValueError):
        parse_w3d(hierarchy_data())


def test_skeleton_parsing():
    data = hierarchy_data()
    pivots = parse_skeleton(data)

    assert parse_hierarchy_name(data) == "TESTSKEL"
    assert len(pivots) == 2
    assert pivots[0].name == "ROOT"
    assert pivots[0].parent == -1
    assert pivots[1].name == "CHILD"
    assert pivots[1].parent == 0


def test_missing_skeleton():
    with pytest.raises(ValueError):
        parse_skeleton(mesh_data())


def test_parent_child_transforms():
    transforms = build_pivot_transforms(
        parse_skeleton(hierarchy_data())
    )

    np.testing.assert_allclose(
        transforms[0][:3, 3], [2, 0, 0]
    )

    np.testing.assert_allclose(
        transforms[1][:3, 3], [2, 3, 0]
    )


def test_quaternion_rotation():
    rotation = np.array([
        0, 0, np.sqrt(0.5), np.sqrt(0.5)
    ], dtype=np.float32)

    matrix = quaternion_matrix(rotation)

    np.testing.assert_allclose(
        matrix @ [1, 0, 0],
        [0, 1, 0],
        atol=1e-6,
    )


@pytest.mark.parametrize("parent", [0, 99])
def test_invalid_pivot_hierarchy(parent):
    pivot = W3DPivot(
        "INVALID",
        parent,
        np.zeros(3, dtype=np.float32),
        np.array([0, 0, 0, 1], dtype=np.float32),
    )

    with pytest.raises(ValueError):
        build_pivot_transforms([pivot])


def test_rigid_hierarchy():
    model = parse_w3d(
        mesh_data() + hierarchy_data() + hlod_data()
    )

    assert model.skeleton_name == "TESTSKEL"
    assert len(model.attachments) == 1
    assert model.attachments[0].pivot_index == 1

    np.testing.assert_allclose(
        model.meshes[0].vertices,
        VERTICES + [2, 3, 0],
    )


def test_embedded_skinning():
    model = parse_w3d(
        mesh_data(skinned=True) + hierarchy_data()
    )

    mesh = model.meshes[0]

    assert mesh.is_skinned

    np.testing.assert_array_equal(
        mesh.bone_indices, [0, 1, 1]
    )

    np.testing.assert_allclose(
        mesh.vertices,
        [[2, 0, 0], [3, 3, 0], [2, 4, 0]],
    )


def test_external_skinning():
    model = parse_w3d(
        mesh_data(skinned=True) + hlod_data()
    )

    assert model.skeleton is None
    assert model.skeleton_name == "TESTSKEL"

    np.testing.assert_array_equal(
        model.meshes[0].vertices, VERTICES
    )

    model.skeleton = parse_skeleton(hierarchy_data())

    apply_skinning(model.meshes, model.skeleton)

    np.testing.assert_allclose(
        model.meshes[0].vertices,
        [[2, 0, 0], [3, 3, 0], [2, 4, 0]],
    )


def test_invalid_bone_index():
    with pytest.raises(ValueError):
        parse_w3d(
            mesh_data(skinned=True, bones=(0, 1, 99))
            + hierarchy_data()
        )
