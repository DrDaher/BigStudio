from dataclasses import dataclass
from enum import IntEnum


class DepthCompare(IntEnum):
    NEVER = 0
    LESS = 1
    EQUAL = 2
    LEQUAL = 3
    GREATER = 4
    NOTEQUAL = 5
    GEQUAL = 6
    ALWAYS = 7


class SourceBlend(IntEnum):
    ZERO = 0
    ONE = 1
    SRC_ALPHA = 2
    ONE_MINUS_SRC_ALPHA = 3


class DestinationBlend(IntEnum):
    ZERO = 0
    ONE = 1
    SRC_COLOR = 2
    ONE_MINUS_SRC_COLOR = 3
    SRC_ALPHA = 4
    ONE_MINUS_SRC_ALPHA = 5
    SRC_COLOR_PRE_FOG = 6


@dataclass(frozen=True)
class W3DShader:
    depth_compare: int = 3
    depth_mask: int = 1
    color_mask: int = 0
    dest_blend: int = 0
    fog_func: int = 0
    primary_gradient: int = 1
    secondary_gradient: int = 0
    src_blend: int = 1
    texturing: int = 1
    detail_color_func: int = 0
    detail_alpha_func: int = 0
    shader_preset: int = 0
    alpha_test: int = 0
    post_detail_color_func: int = 0
    post_detail_alpha_func: int = 0
    padding: int = 0

    @classmethod
    def from_bytes(cls, data):
        if len(data) != 16:
            raise ValueError("Invalid W3D shader record")

        return cls(*data)

    @property
    def depth_write(self):
        return self.depth_mask == 1

    @property
    def blending_enabled(self):
        return not (
            self.src_blend == SourceBlend.ONE
            and self.dest_blend == DestinationBlend.ZERO
        )

    @property
    def rendering_mode(self):
        pair = (self.src_blend, self.dest_blend)

        modes = {
            (1, 0): "Opaque",
            (1, 1): "Additive",
            (2, 1): "Alpha additive",
            (2, 5): "Alpha blend",
            (1, 5): "Premultiplied alpha",
            (1, 3): "Screen",
            (0, 2): "Multiply",
        }

        return modes.get(pair, "Custom blend")


def parse_shaders(data):
    if len(data) % 16:
        raise ValueError("Invalid W3D shader array")

    return [
        W3DShader.from_bytes(data[offset:offset + 16])
        for offset in range(0, len(data), 16)
    ]
