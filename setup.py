from setuptools import setup

APP = ["main.py"]

OPTIONS = {
    "argv_emulation": False,
    "iconfile": "resources/BigStudio.icns",
    "packages": ["PySide6", "PIL", "numpy", "OpenGL", "core", "ui", "viewers"],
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
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)