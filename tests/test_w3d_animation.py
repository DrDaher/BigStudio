import struct

import numpy as np
import pytest

from core.w3d_parser import parse_w3d

from core.w3d_animation import (
    parse_animations,
    apply_animation_frame,
    restore_bind_pose,
)

from test_w3d_parser import (
    chunk,
    mesh_data,
    hierarchy_data,
    hlod_data,
    VERTICES,
)


def channel_data(
    values=(0, 5, 10),
    first=0,
    last=2,
    length=1,
    channel_type=0,
    pivot=1,
):
    header = struct.pack(
        "<6H",
        first, last, length, channel_type, pivot, 0,
    )

    payload = struct.pack(
        f"<{len(values)}f", *values
    )

    return chunk(0x202, header + payload)


def animation_data(
    name=b"TESTANIM",
    hierarchy=b"TESTSKEL",
    frames=3,
    fps=30,
    channels=None,
):
    header = struct.pack(
        "<I16s16sII",
        0x00040000,
        name,
        hierarchy,
        frames,
        fps,
    )

    if channels is None:
        channels = channel_data()

    return chunk(
        0x200,
        chunk(0x201, header) + channels,
        children=True,
    )


@pytest.fixture
def rigid_model():
    return parse_w3d(
        mesh_data() + hierarchy_data() + hlod_data()
    )


@pytest.fixture
def skinned_model():
    return parse_w3d(
        mesh_data(skinned=True) + hierarchy_data()
    )


@pytest.fixture
def animation():
    return parse_animations(animation_data())[0]


def test_animation_parsing(animation):
    assert animation.name == "TESTANIM"
    assert animation.hierarchy_name == "TESTSKEL"
    assert animation.frame_count == 3
    assert animation.frame_rate == 30
    assert len(animation.channels) == 1

    channel = animation.channels[0]

    assert channel.first_frame == 0
    assert channel.last_frame == 2
    assert channel.vector_length == 1
    assert channel.channel_type == 0
    assert channel.pivot_index == 1

    np.testing.assert_array_equal(
        channel.values, [[0], [5], [10]]
    )


def test_multiple_animations():
    animations = parse_animations(
        animation_data(name=b"FIRST")
        + animation_data(name=b"SECOND")
    )

    assert [item.name for item in animations] == [
        "FIRST", "SECOND"
    ]


def test_missing_animation():
    assert parse_animations(mesh_data()) == []


@pytest.mark.parametrize("frames,fps", [
    (0, 30),
    (3, 0),
])
def test_invalid_animation_timing(frames, fps):
    with pytest.raises(ValueError):
        parse_animations(
            animation_data(frames=frames, fps=fps)
        )


def test_missing_animation_header():
    with pytest.raises(ValueError):
        parse_animations(
            chunk(0x200, channel_data(), children=True)
        )


def test_invalid_animation_header():
    with pytest.raises(ValueError):
        parse_animations(
            chunk(
                0x200,
                chunk(0x201, b"invalid"),
                children=True,
            )
        )


def test_invalid_channel_size():
    with pytest.raises(ValueError):
        parse_animations(
            animation_data(
                channels=channel_data(values=(0, 5))
            )
        )


def test_invalid_channel_frame_range():
    with pytest.raises(ValueError):
        parse_animations(
            animation_data(
                channels=channel_data(first=2, last=1)
            )
        )


def test_channel_exceeds_animation():
    with pytest.raises(ValueError):
        parse_animations(animation_data(frames=2))


@pytest.mark.parametrize("frame,translation", [
    (0, 0),
    (1, 5),
    (2, 10),
])
def test_rigid_animation(
    rigid_model, animation, frame, translation
):
    apply_animation_frame(
        rigid_model, animation, frame
    )

    np.testing.assert_allclose(
        rigid_model.meshes[0].vertices,
        VERTICES + [2 + translation, 3, 0],
    )


def test_skinned_animation(skinned_model, animation):
    apply_animation_frame(
        skinned_model, animation, 2
    )

    np.testing.assert_allclose(
        skinned_model.meshes[0].vertices,
        [[2, 0, 0], [13, 3, 0], [12, 4, 0]],
    )


def test_quaternion_animation(rigid_model):
    q = float(np.sqrt(0.5))

    animation = parse_animations(
        animation_data(
            channels=channel_data(
                values=(0, 0, q, q),
                first=0,
                last=0,
                length=4,
                channel_type=6,
            )
        )
    )[0]

    apply_animation_frame(
        rigid_model, animation, 0
    )

    np.testing.assert_allclose(
        rigid_model.meshes[0].vertices,
        [[2, 3, 0], [2, 4, 0], [1, 3, 0]],
        atol=1e-6,
    )


def test_repeated_frame_no_accumulation(
    rigid_model, animation
):
    apply_animation_frame(rigid_model, animation, 2)
    expected = rigid_model.meshes[0].vertices.copy()

    for _ in range(5):
        apply_animation_frame(rigid_model, animation, 2)

    np.testing.assert_allclose(
        rigid_model.meshes[0].vertices, expected
    )


def test_backward_frame_navigation(
    rigid_model, animation
):
    apply_animation_frame(rigid_model, animation, 2)
    apply_animation_frame(rigid_model, animation, 0)

    np.testing.assert_allclose(
        rigid_model.meshes[0].vertices,
        VERTICES + [2, 3, 0],
    )


def test_restore_rigid_bind_pose(
    rigid_model, animation
):
    original = rigid_model.meshes[0].vertices.copy()

    apply_animation_frame(rigid_model, animation, 2)
    restore_bind_pose(rigid_model)

    np.testing.assert_allclose(
        rigid_model.meshes[0].vertices, original
    )


def test_restore_skinned_bind_pose(
    skinned_model, animation
):
    original = skinned_model.meshes[0].vertices.copy()

    apply_animation_frame(skinned_model, animation, 2)
    restore_bind_pose(skinned_model)

    np.testing.assert_allclose(
        skinned_model.meshes[0].vertices, original
    )


def test_skeleton_not_modified(
    rigid_model, animation
):
    original = [
        pivot.translation.copy()
        for pivot in rigid_model.skeleton
    ]

    apply_animation_frame(rigid_model, animation, 2)

    for pivot, expected in zip(
        rigid_model.skeleton, original
    ):
        np.testing.assert_array_equal(
            pivot.translation, expected
        )


def test_case_insensitive_hierarchy(rigid_model):
    animation = parse_animations(
        animation_data(hierarchy=b"testskel")
    )[0]

    apply_animation_frame(rigid_model, animation, 1)

    np.testing.assert_allclose(
        rigid_model.meshes[0].vertices,
        VERTICES + [7, 3, 0],
    )


def test_mismatched_hierarchy(rigid_model):
    animation = parse_animations(
        animation_data(hierarchy=b"OTHER")
    )[0]

    with pytest.raises(ValueError):
        apply_animation_frame(rigid_model, animation, 0)


def test_model_without_skeleton(animation):
    model = parse_w3d(mesh_data())

    with pytest.raises(ValueError):
        apply_animation_frame(model, animation, 0)


@pytest.mark.parametrize("frame", [-1, 3])
def test_invalid_frame(rigid_model, animation, frame):
    with pytest.raises(ValueError):
        apply_animation_frame(
            rigid_model, animation, frame
        )


def test_invalid_animation_pivot(rigid_model):
    animation = parse_animations(
        animation_data(
            channels=channel_data(pivot=99)
        )
    )[0]

    with pytest.raises(ValueError):
        apply_animation_frame(rigid_model, animation, 0)


def test_unsupported_channel(rigid_model):
    animation = parse_animations(
        animation_data(
            channels=channel_data(channel_type=99)
        )
    )[0]

    with pytest.raises(ValueError):
        apply_animation_frame(rigid_model, animation, 0)


def test_partial_channel_range(rigid_model):
    animation = parse_animations(
        animation_data(
            channels=channel_data(
                values=(5,),
                first=1,
                last=1,
            )
        )
    )[0]

    apply_animation_frame(rigid_model, animation, 1)

    np.testing.assert_allclose(
        rigid_model.meshes[0].vertices,
        VERTICES + [7, 3, 0],
    )

    apply_animation_frame(rigid_model, animation, 2)

    np.testing.assert_allclose(
        rigid_model.meshes[0].vertices,
        VERTICES + [2, 3, 0],
    )
