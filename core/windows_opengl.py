import ctypes
import os
from OpenGL.platform.win32 import Win32Platform
from OpenGL.platform.baseplatform import lazy_property


class SoftwarePlatform(Win32Platform):

    @lazy_property
    def GL(self):
        return ctypes.WinDLL(
            os.environ["BIGSTUDIO_OPENGL_LIBRARY"]
        )
