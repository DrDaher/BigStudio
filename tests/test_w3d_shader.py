from contextlib import ExitStack
from unittest.mock import patch

import pytest

from core.w3d_shader import W3DShader, parse_shaders
from viewers import w3d_viewer as gl


def test_default_shader():
    shader = W3DShader()

    assert shader.rendering_mode == "Opaque"
    assert shader.depth_write
    assert not shader.blending_enabled
    assert shader.texturing == 1


def test_shader_record_decoding():
    raw = bytes(range(16))
    shader = W3DShader.from_bytes(raw)

    assert tuple(vars(shader).values()) == tuple(range(16))


def test_multiple_shader_records():
    first = bytes([3, 1, 0, 0, 0, 1, 0, 1,
                   1, 0, 0, 0, 0, 0, 0, 0])

    second = bytes([3, 0, 0, 1, 2, 1, 0, 1,
                    1, 0, 0, 2, 0, 0, 0, 2])

    shaders = parse_shaders(first + second)

    assert len(shaders) == 2
    assert shaders[0].rendering_mode == "Opaque"
    assert shaders[1].rendering_mode == "Additive"
    assert shaders[0].depth_write
    assert not shaders[1].depth_write


def test_empty_shader_array():
    assert parse_shaders(b"") == []


@pytest.mark.parametrize("size", [0, 1, 15, 17, 32])
def test_invalid_shader_record(size):
    with pytest.raises(ValueError):
        W3DShader.from_bytes(bytes(size))


@pytest.mark.parametrize("size", [1, 15, 17, 31, 33])
def test_invalid_shader_array(size):
    with pytest.raises(ValueError):
        parse_shaders(bytes(size))


@pytest.mark.parametrize(
    "source,destination,mode",
    [
        (1, 0, "Opaque"),
        (1, 1, "Additive"),
        (2, 1, "Alpha additive"),
        (2, 5, "Alpha blend"),
        (1, 5, "Premultiplied alpha"),
        (1, 3, "Screen"),
        (0, 2, "Multiply"),
        (3, 4, "Custom blend"),
    ],
)
def test_blend_classification(source, destination, mode):
    shader = W3DShader(
        src_blend=source,
        dest_blend=destination,
    )

    assert shader.rendering_mode == mode
    assert shader.blending_enabled == (mode != "Opaque")


@pytest.mark.parametrize(
    "mask,expected",
    [(0, False), (1, True), (2, False)],
)
def test_depth_write(mask, expected):
    assert W3DShader(depth_mask=mask).depth_write == expected


@pytest.fixture
def calls():
    names = [
        "glEnable",
        "glDisable",
        "glDepthFunc",
        "glDepthMask",
        "glBlendEquation",
        "glBlendFunc",
        "glAlphaFunc",
        "glBindTexture",
        "glTexEnvi",
        "glColor4f",
    ]

    with ExitStack() as stack:
        mocks = {
            name: stack.enter_context(patch.object(gl, name))
            for name in names
        }

        yield mocks


@pytest.mark.parametrize(
    "comparison,expected",
    [
        (0, gl.GL_NEVER),
        (1, gl.GL_LESS),
        (2, gl.GL_EQUAL),
        (3, gl.GL_LEQUAL),
        (4, gl.GL_GREATER),
        (5, gl.GL_NOTEQUAL),
        (6, gl.GL_GEQUAL),
        (7, gl.GL_ALWAYS),
        (255, gl.GL_LEQUAL),
    ],
)
def test_gl_depth_comparison(calls, comparison, expected):
    shader = W3DShader(depth_compare=comparison)

    gl.W3DViewer.apply_shader_state(None, shader, 0)

    calls["glDepthFunc"].assert_called_once_with(expected)


@pytest.mark.parametrize(
    "source,destination,gl_source,gl_destination",
    [
        (1, 1, gl.GL_ONE, gl.GL_ONE),
        (2, 1, gl.GL_SRC_ALPHA, gl.GL_ONE),
        (2, 5, gl.GL_SRC_ALPHA, gl.GL_ONE_MINUS_SRC_ALPHA),
        (1, 5, gl.GL_ONE, gl.GL_ONE_MINUS_SRC_ALPHA),
        (1, 3, gl.GL_ONE, gl.GL_ONE_MINUS_SRC_COLOR),
        (0, 2, gl.GL_ZERO, gl.GL_SRC_COLOR),
        (3, 4, gl.GL_ONE_MINUS_SRC_ALPHA, gl.GL_SRC_ALPHA),
        (1, 6, gl.GL_ONE, gl.GL_SRC_COLOR),
    ],
)
def test_gl_blend_factors(
    calls, source, destination, gl_source, gl_destination
):
    shader = W3DShader(
        src_blend=source,
        dest_blend=destination,
        depth_mask=0,
    )

    gl.W3DViewer.apply_shader_state(None, shader, 0)

    calls["glEnable"].assert_any_call(gl.GL_BLEND)

    calls["glBlendEquation"].assert_called_once_with(
        gl.GL_FUNC_ADD
    )

    calls["glBlendFunc"].assert_called_once_with(
        gl_source, gl_destination
    )

    calls["glDepthMask"].assert_called_once_with(gl.GL_FALSE)


def test_gl_opaque_state(calls):
    gl.W3DViewer.apply_shader_state(None, W3DShader(), 0)

    calls["glDisable"].assert_any_call(gl.GL_BLEND)
    calls["glDisable"].assert_any_call(gl.GL_ALPHA_TEST)
    calls["glDepthMask"].assert_called_once_with(gl.GL_TRUE)
    calls["glBlendFunc"].assert_not_called()
    calls["glAlphaFunc"].assert_not_called()


def test_gl_alpha_testing(calls):
    shader = W3DShader(alpha_test=1)

    gl.W3DViewer.apply_shader_state(None, shader, 0)

    calls["glEnable"].assert_any_call(gl.GL_ALPHA_TEST)

    calls["glAlphaFunc"].assert_called_once_with(
        gl.GL_GEQUAL, 0.5
    )


def test_gl_unlit_shader(calls):
    shader = W3DShader(primary_gradient=0)

    gl.W3DViewer.apply_shader_state(None, shader, 0)

    calls["glDisable"].assert_any_call(gl.GL_LIGHTING)


def test_gl_texture_binding(calls):
    gl.W3DViewer.apply_shader_state(None, W3DShader(), 42)

    calls["glEnable"].assert_any_call(gl.GL_TEXTURE_2D)

    calls["glBindTexture"].assert_called_once_with(
        gl.GL_TEXTURE_2D, 42
    )

    calls["glColor4f"].assert_called_once_with(
        1.0, 1.0, 1.0, 1.0
    )


def test_gl_untextured_state(calls):
    gl.W3DViewer.apply_shader_state(None, W3DShader(), 0)

    calls["glDisable"].assert_any_call(gl.GL_TEXTURE_2D)

    calls["glBindTexture"].assert_called_once_with(
        gl.GL_TEXTURE_2D, 0
    )


@pytest.mark.parametrize("texture", [0, 42])
def test_gl_legacy_fallback(calls, texture):
    gl.W3DViewer.apply_shader_state(None, None, texture)

    calls["glDepthFunc"].assert_called_once_with(gl.GL_LESS)
    calls["glDepthMask"].assert_called_once_with(gl.GL_TRUE)

    if texture:
        calls["glAlphaFunc"].assert_called_once_with(
            gl.GL_GREATER, 0.5
        )
    else:
        calls["glAlphaFunc"].assert_not_called()


def test_gl_render_state_reset(calls):
    gl.W3DViewer.reset_render_state(None)

    for capability in [
        gl.GL_BLEND,
        gl.GL_ALPHA_TEST,
        gl.GL_TEXTURE_2D,
    ]:
        calls["glDisable"].assert_any_call(capability)

    calls["glEnable"].assert_any_call(gl.GL_DEPTH_TEST)
    calls["glEnable"].assert_any_call(gl.GL_LIGHTING)

    calls["glBindTexture"].assert_called_once_with(
        gl.GL_TEXTURE_2D, 0
    )

    calls["glDepthMask"].assert_called_once_with(gl.GL_TRUE)
    calls["glDepthFunc"].assert_called_once_with(gl.GL_LESS)

    calls["glBlendFunc"].assert_called_once_with(
        gl.GL_ONE, gl.GL_ZERO
    )

    calls["glColor4f"].assert_called_once_with(
        1.0, 1.0, 1.0, 1.0
    )
