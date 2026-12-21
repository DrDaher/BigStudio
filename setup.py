from setuptools import setup
APP = ["main.py"]
DATA_FILES = [
    ("", ["LICENSE"]),
    ("", ["licenses"]),
]
OPTIONS = {
    "argv_emulation": False,
    "iconfile": "resources/BigStudio.icns",
    "packages": ["PIL", "numpy", "OpenGL", "core", "ui", "viewers"],
    "includes": [
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "PySide6.QtSvg",
        "PySide6.QtOpenGL",
        "PySide6.QtOpenGLWidgets",
        "PySide6.QtMultimedia",
        "shiboken6",
    ],
    "plist": {
        "CFBundleName": "BigStudio",
        "CFBundleDisplayName": "BigStudio",
        "CFBundleIdentifier": "com.drdaher.bigstudio",
        "CFBundleShortVersionString": "0.1.0",
        "CFBundleVersion": "0.1.0",
        "NSHighResolutionCapable": True,
    },
}
setup(
    name="BigStudio",
    version="0.1.0",
    app=APP,
    data_files=DATA_FILES,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)