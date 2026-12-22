import struct
from dataclasses import dataclass
import numpy as np

from core.w3d_parser import read_chunks

W3D_CHUNK_ANIMATION = 0x00000200
W3D_CHUNK_ANIMATION_HEADER = 0x00000201
W3D_CHUNK_ANIMATION_CHANNEL = 0x00000202

W3D_ANIM_CHANNEL_X = 0
W3D_ANIM_CHANNEL_Y = 1
W3D_ANIM_CHANNEL_Z = 2
W3D_ANIM_CHANNEL_Q = 6


@dataclass
class W3DAnimationChannel:
    first_frame: int
    last_frame: int
    vector_length: int
    channel_type: int
    pivot_index: int
    values: np.ndarray


@dataclass
class W3DAnimation:
    name: str
    hierarchy_name: str
    frame_count: int
    frame_rate: int
    channels: list[W3DAnimationChannel]


def decode_name(value):
    return value.split(b"\x00", 1)[0].decode(
        "ascii", errors="replace"
    )


def parse_animation_channel(data):
    if len(data) < 12:
        raise ValueError("Invalid W3D animation channel")

    first, last, length, flags, pivot = struct.unpack_from(
        "<5H", data
    )

    if last < first or length == 0:
        raise ValueError("Invalid animation channel dimensions")

    count = (last - first + 1) * length
    expected_size = 12 + count * 4

    if len(data) != expected_size:
        raise ValueError(
            "Unexpected W3D animation channel size"
        )

    values = np.frombuffer(
        data,
        dtype="<f4",
        count=count,
        offset=12
    ).reshape(-1, length).copy()

    return W3DAnimationChannel(
        first, last, length, flags, pivot, values
    )


def parse_animation(data):
    header = None
    channels = []

    for chunk in read_chunks(data):
        if chunk.chunk_id == W3D_CHUNK_ANIMATION_HEADER:
            if len(chunk.data) != 44:
                raise ValueError("Invalid W3D animation header")

            header = struct.unpack(
                "<I16s16sII", chunk.data
            )

        elif chunk.chunk_id == W3D_CHUNK_ANIMATION_CHANNEL:
            channels.append(
                parse_animation_channel(chunk.data)
            )

    if header is None:
        raise ValueError("Missing W3D animation header")

    version, name, hierarchy, frames, fps = header

    if frames == 0 or fps == 0:
        raise ValueError("Invalid animation timing")

    for channel in channels:
        if channel.last_frame >= frames:
            raise ValueError("Animation channel exceeds frame count")

    return W3DAnimation(
        decode_name(name),
        decode_name(hierarchy),
        frames,
        fps,
        channels
    )


def parse_animations(data):
    animations = []

    for chunk in read_chunks(data):
        if chunk.chunk_id == W3D_CHUNK_ANIMATION:
            animations.append(
                parse_animation(chunk.data)
            )

    return animations


def restore_original_geometry(model):
    for mesh in model.meshes:
        if mesh.original_vertices is not None:
            mesh.vertices = mesh.original_vertices.copy()

        if mesh.original_normals is not None:
            mesh.normals = mesh.original_normals.copy()


def restore_bind_pose(model):
    from core.w3d_parser import apply_hierarchy, apply_skinning

    restore_original_geometry(model)

    if model.skeleton:
        apply_hierarchy(
            model.meshes,
            model.skeleton,
            model.attachments
        )
        apply_skinning(model.meshes, model.skeleton)


def multiply_quaternions(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b

    result = np.array([
        aw*bx + ax*bw + ay*bz - az*by,
        aw*by - ax*bz + ay*bw + az*bx,
        aw*bz + ax*by - ay*bx + az*bw,
        aw*bw - ax*bx - ay*by - az*bz
    ], dtype=np.float32)

    norm = np.linalg.norm(result)

    if norm > 1e-8:
        result /= norm

    return result


def apply_animation_frame(model, animation, frame):
    from core.w3d_parser import (
        W3DPivot,
        apply_hierarchy,
        apply_skinning
    )

    if not model.skeleton:
        raise ValueError("Model has no hierarchy")

    if model.skeleton_name.casefold() != animation.hierarchy_name.casefold():
        raise ValueError("Animation hierarchy does not match model")

    if not 0 <= frame < animation.frame_count:
        raise ValueError("Animation frame out of range")

    pivots = [
        W3DPivot(
            pivot.name,
            pivot.parent,
            pivot.translation.copy(),
            pivot.rotation.copy()
        )
        for pivot in model.skeleton
    ]

    for channel in animation.channels:
        if not 0 <= channel.pivot_index < len(pivots):
            raise ValueError("Invalid animation pivot index")

        if not channel.first_frame <= frame <= channel.last_frame:
            continue

        pivot = pivots[channel.pivot_index]
        value = channel.values[frame - channel.first_frame]

        if channel.channel_type == W3D_ANIM_CHANNEL_Q:
            if channel.vector_length != 4:
                raise ValueError("Invalid quaternion channel")
            pivot.rotation = multiply_quaternions(pivot.rotation, value)

        elif channel.channel_type in (
            W3D_ANIM_CHANNEL_X,
            W3D_ANIM_CHANNEL_Y,
            W3D_ANIM_CHANNEL_Z
        ):
            if channel.vector_length != 1:
                raise ValueError("Invalid translation channel")

            pivot.translation[channel.channel_type] += value[0]

        else:
            raise ValueError(
                f"Unsupported animation channel: {channel.channel_type}"
            )

    restore_original_geometry(model)

    apply_hierarchy(
        model.meshes,
        pivots,
        model.attachments
    )

    apply_skinning(model.meshes, pivots)
