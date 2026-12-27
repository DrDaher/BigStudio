import sys
import os
import logging
from pathlib import Path
from functools import wraps
import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QSurfaceFormat
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from OpenGL.GL import *
from io import BytesIO
from PIL import Image


def windows_gl_diagnostic(method):
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        if sys.platform != "win32":
            return method(self, *args, **kwargs)

        logger = logging.getLogger("BigStudio.OpenGL")

        rendering_methods = (
            "initializeGL",
            "resizeGL",
            "paintGL",
            "clear_textures",
        )

        if method.__name__ == "initializeGL":
            self._gl_failed = False

        if (
            method.__name__ in rendering_methods
            and getattr(self, "_gl_failed", False)
        ):
            return None

        try:
            if method.__name__ == "initializeGL":
                from OpenGL import platform

                logger.info("initializeGL entered")
                logger.info("QT_OPENGL: %s", os.environ.get("QT_OPENGL"))
                logger.info("Widget valid: %s", self.isValid())
                logger.info("Qt context: %s", self.context())
                logger.info("PyOpenGL library: %s", platform.PLATFORM.GL)
                logger.info(
                    "PyOpenGL current context: %s",
                    platform.PLATFORM.GetCurrentContext()
                )

                for name, constant in (
                    ("Vendor", GL_VENDOR),
                    ("Renderer", GL_RENDERER),
                    ("Version", GL_VERSION),
                ):
                    logger.info("%s: %r", name, glGetString(constant))

            if method.__name__ == "set_model":
                logger.info("set_model entered")
                logger.info("Mesh count: %s", len(args[0].meshes))

            if method.__name__ == "paintGL":
                if self.model is not None and not getattr(
                    self, "_first_model_paint_logged", False
                ):
                    logger.info("First model paintGL entered")
                    self._first_model_paint_logged = True

            result = method(self, *args, **kwargs)

            if method.__name__ in ("initializeGL", "set_model"):
                logger.info("%s completed", method.__name__)

            return result

        except Exception:
            logger.exception("%s failed", method.__name__)

            if method.__name__ in rendering_methods:
                self._gl_failed = True
                logger.error(
                    "Rendering suspended after OpenGL failure"
                )
                return None

            raise

    return wrapped


class W3DViewer(QOpenGLWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        surface = QSurfaceFormat()
        surface.setVersion(2, 1)
        surface.setDepthBufferSize(24)
        self.setFormat(surface)
        self.model = None
        self.rotation_x = 25.0
        self.rotation_y = -35.0
        self.zoom = 1.0
        self.last_mouse_position = None
        self.center = np.zeros(3)
        self.radius = 1.0
        self.texture_loader = None
        self.texture_cache = {}
        self.texture_overrides = {}
        self.hidden_objects = set()

    @windows_gl_diagnostic
    def clear_textures(self):
        if self.isValid():
            self.makeCurrent()
            textures = [texture for texture in self.texture_cache.values() if texture]
            if textures:
                glDeleteTextures(textures)
            self.doneCurrent()
        self.texture_cache.clear()
        
    @windows_gl_diagnostic
    def set_model(self, model, texture_loader=None, preserve_textures=False):
        self.clear_textures()
        if not preserve_textures:
            self.texture_overrides.clear()
        self.texture_loader = texture_loader
        self.model = model
        self.hidden_objects.clear()
        vertices = np.concatenate([mesh.vertices for mesh in model.meshes])
        minimum = vertices.min(axis=0)
        maximum = vertices.max(axis=0)
        self.center = (minimum + maximum) / 2.0
        self.radius = max(float(np.linalg.norm(vertices - self.center, axis=1).max()), 0.001)
        if any(mesh.is_skinned for mesh in model.meshes):
            self.rotation_x = -90.0
            self.rotation_y = -90.0
        else:
            self.rotation_x = -60.0
            self.rotation_y = -45.0

        self.zoom = 1.0
        self.update()

    def clear(self):
        self.clear_textures()
        self.texture_loader = None
        self.model = None
        self.update()

    @windows_gl_diagnostic
    def initializeGL(self):
        glClearColor(0.125, 0.125, 0.125, 1.0)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_NORMALIZE)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glLightfv(GL_LIGHT0, GL_POSITION, [3.0, 5.0, 8.0, 0.0])
        glLightfv(GL_LIGHT0, GL_AMBIENT, [0.35, 0.35, 0.35, 1.0])
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.85, 0.85, 0.85, 1.0])
        glShadeModel(GL_SMOOTH)

    @windows_gl_diagnostic
    def resizeGL(self, width, height):
        glViewport(0, 0, width, max(height, 1))   

    def get_texture(self, name):
        if not name:
            return 0
        key = name.casefold()
        if key in self.texture_cache:
            return self.texture_cache[key]
        try:
            if key in self.texture_overrides:
                data = self.texture_overrides[key]
            else:
                data = self.texture_loader(name) if self.texture_loader else None
            if not data:
                self.texture_cache[key] = 0
                return 0
            with Image.open(BytesIO(data)) as source:
                image = source.convert("RGBA")
            texture = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, texture)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, image.width, image.height, 0, GL_RGBA, GL_UNSIGNED_BYTE, image.tobytes())
            self.texture_cache[key] = texture
            return texture
        except Exception as error:
            print(f"Texture loading failed: {name}: {error}")
            self.texture_cache[key] = 0
            return 0

    def set_object_visible(self, index, visible):
        if visible:
            self.hidden_objects.discard(index)
        else:
            self.hidden_objects.add(index)
        self.update()
        
    def apply_shader_state(self, shader, texture):

        depth_functions = {
            0: GL_NEVER,
            1: GL_LESS,
            2: GL_EQUAL,
            3: GL_LEQUAL,
            4: GL_GREATER,
            5: GL_NOTEQUAL,
            6: GL_GEQUAL,
            7: GL_ALWAYS,
        }

        source_factors = {
            0: GL_ZERO,
            1: GL_ONE,
            2: GL_SRC_ALPHA,
            3: GL_ONE_MINUS_SRC_ALPHA,
        }

        destination_factors = {
            0: GL_ZERO,
            1: GL_ONE,
            2: GL_SRC_COLOR,
            3: GL_ONE_MINUS_SRC_COLOR,
            4: GL_SRC_ALPHA,
            5: GL_ONE_MINUS_SRC_ALPHA,
            6: GL_SRC_COLOR,
        }

        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)
        glDisable(GL_BLEND)
        glDisable(GL_ALPHA_TEST)

        if shader is None:

            glDepthFunc(GL_LESS)
            glDepthMask(GL_TRUE)

            if texture:
                glEnable(GL_ALPHA_TEST)
                glAlphaFunc(GL_GREATER, 0.5)

        else:

            glDepthFunc(
                depth_functions.get(
                    shader.depth_compare,
                    GL_LEQUAL
                )
            )

            glDepthMask(
                GL_TRUE if shader.depth_write else GL_FALSE
            )

            if shader.blending_enabled:

                glEnable(GL_BLEND)

                glBlendEquation(GL_FUNC_ADD)

                glBlendFunc(
                    source_factors.get(
                        shader.src_blend, GL_ONE
                    ),
                    destination_factors.get(
                        shader.dest_blend, GL_ZERO
                    )
                )

            if shader.alpha_test:
                glEnable(GL_ALPHA_TEST)
                glAlphaFunc(GL_GEQUAL, 0.5)

            if shader.primary_gradient == 0:
                glDisable(GL_LIGHTING)

        if texture:

            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, texture)
            glTexEnvi(
                GL_TEXTURE_ENV,
                GL_TEXTURE_ENV_MODE,
                GL_MODULATE
            )

            glColor4f(1.0, 1.0, 1.0, 1.0)

        else:

            glDisable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, 0)
            glColor4f(0.72, 0.74, 0.77, 1.0)

    def reset_render_state(self):

        glDisable(GL_BLEND)
        glDisable(GL_ALPHA_TEST)
        glDisable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, 0)

        glEnable(GL_DEPTH_TEST)
        glEnable(GL_LIGHTING)

        glDepthMask(GL_TRUE)
        glDepthFunc(GL_LESS)
        glBlendFunc(GL_ONE, GL_ZERO)
        glColor4f(1.0, 1.0, 1.0, 1.0)

    def mesh_depth(self, mesh):

        center = mesh.vertices.mean(axis=0) - self.center

        rx = np.radians(self.rotation_x)
        ry = np.radians(self.rotation_y)

        rotated_y = (
            center[0] * np.sin(ry)
            + center[1] * np.cos(ry)
        )

        return float(
            rotated_y * np.sin(rx)
            + center[2] * np.cos(rx)
        )

    def draw_mesh(self, mesh):

        shader = mesh.shader

        use_texture = (
            mesh.texcoords is not None
            and (
                shader is None
                or shader.texturing != 0
            )
        )

        texture = (
            self.get_texture(mesh.texture_name)
            if use_texture else 0
        )

        self.apply_shader_state(shader, texture)

        glBegin(GL_TRIANGLES)

        try:

            for triangle in mesh.triangles:

                for vertex_index in triangle:

                    if len(mesh.normals) == len(mesh.vertices):
                        glNormal3fv(
                            mesh.normals[vertex_index]
                        )

                    if texture:

                        u, v = mesh.texcoords[vertex_index]

                        glTexCoord2f(
                            float(u),
                            1.0 - float(v)
                        )

                    glVertex3fv(
                        mesh.vertices[vertex_index]
                    )

        finally:

            glEnd()

    @windows_gl_diagnostic
    def paintGL(self):

        self.reset_render_state()

        glClear(
            GL_COLOR_BUFFER_BIT
            | GL_DEPTH_BUFFER_BIT
        )

        if self.model is None:
            return

        aspect = (
            max(self.width(), 1)
            / max(self.height(), 1)
        )

        extent = self.radius * 1.2 / self.zoom

        horizontal = extent * max(aspect, 1.0)
        vertical = extent * max(1.0 / aspect, 1.0)

        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()

        glOrtho(
            -horizontal,
            horizontal,
            -vertical,
            vertical,
            -self.radius * 10,
            self.radius * 10
        )

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        glRotatef(
            self.rotation_x,
            1.0, 0.0, 0.0
        )

        glRotatef(
            self.rotation_y,
            0.0, 0.0, 1.0
        )

        glTranslatef(*(-self.center))

        opaque_meshes = []
        blended_meshes = []

        for index, mesh in enumerate(self.model.meshes):

            if index in self.hidden_objects:
                continue

            shader = mesh.shader

            if shader is not None and shader.blending_enabled:
                blended_meshes.append(mesh)
            else:
                opaque_meshes.append(mesh)

        blended_meshes.sort(key=self.mesh_depth)

        try:

            for mesh in opaque_meshes:
                self.draw_mesh(mesh)

            for mesh in blended_meshes:
                self.draw_mesh(mesh)

        finally:

            self.reset_render_state()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.last_mouse_position = event.position()

    def mouseMoveEvent(self, event):
        if self.last_mouse_position is not None and event.buttons() & Qt.MouseButton.LeftButton:
            delta = event.position() - self.last_mouse_position
            self.rotation_x += delta.y() * 0.5
            self.rotation_y += delta.x() * 0.5
            self.last_mouse_position = event.position()
            self.update()
    def mouseReleaseEvent(self, event):
        self.last_mouse_position = None

    def wheelEvent(self, event):
        self.zoom *= 1.15 ** (event.angleDelta().y() / 120)
        self.zoom = max(0.1, min(self.zoom, 20.0))
        self.update()   

    def assign_texture(self, name, data):
        self.texture_overrides[name.casefold()] = data
        self.clear_textures()
        self.update()