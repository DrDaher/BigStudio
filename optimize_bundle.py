from pathlib import Path
import shutil
import subprocess

QT = Path("dist/BigStudio.app/Contents/Resources/lib/python3.14/PySide6/Qt")
KEEP_FRAMEWORKS = {
    "QtCore",
    "QtGui",
    "QtWidgets",
    "QtSvg",
    "QtOpenGL",
    "QtOpenGLWidgets",
    "QtMultimedia",
    "QtDBus",
    "QtConcurrent",
    "QtNetwork",
}
def optimize_frameworks():
    lib = QT / "lib"
    if not lib.is_dir():
        raise RuntimeError("Qt library directory not found")
    for framework in sorted(lib.glob("Qt*.framework")):
        if framework.stem not in KEEP_FRAMEWORKS:
            print(f"Removing {framework.name}")
            shutil.rmtree(framework)
def optimize_plugins():
    keep = {
        "platforms": {"libqcocoa.dylib"},
        "styles": {"libqmacstyle.dylib"},
        "imageformats": {"libqsvg.dylib"},
        "iconengines": {"libqsvgicon.dylib"},
        "multimedia": {"libdarwinmediaplugin.dylib"},
    }
    for group in sorted((QT / "plugins").iterdir()):
        if not group.is_dir():
            continue
        if group.name not in keep:
            print(f"Removing plugin group: {group.name}")
            shutil.rmtree(group)
        else:
            for plugin in group.glob("*.dylib"):
                if plugin.name not in keep[group.name]:
                    print(f"Removing {plugin.name}")
                    plugin.unlink()

def optimize_ffmpeg():
    lib = QT / "lib"
    patterns = (
        "libavcodec*.dylib",
        "libavformat*.dylib",
        "libavutil*.dylib",
        "libswresample*.dylib",
        "libswscale*.dylib",
    )
    for pattern in patterns:
        for library in lib.glob(pattern):
            print(f"Removing {library.name}")
            library.unlink()
            
def optimize_resources():
    for name in ("qml", "metatypes", "libexec"):
        directory = QT / name
        if directory.is_dir():
            print(f"Removing Qt/{name}")
            shutil.rmtree(directory)

def optimize_bindings():
    for module in sorted(QT.parent.glob("Qt*.abi3.so")):
        name = module.name.split(".")[0]
        if name not in KEEP_FRAMEWORKS:
            print(f"Removing binding: {module.name}")
            module.unlink()

def validate_dependencies():
    missing = set()
    for binary in QT.parent.rglob("*"):
        if not binary.is_file():
            continue
        with binary.open("rb") as file:
            magic = file.read(4)
        if magic not in (
            b"\xcf\xfa\xed\xfe",
            b"\xfe\xed\xfa\xcf",
            b"\xca\xfe\xba\xbe",
            b"\xca\xfe\xba\xbf",
        ):
            continue
        result = subprocess.check_output(
            ["otool", "-arch", "arm64", "-L", str(binary)],
            text=True,
        )
        for line in result.splitlines()[1:]:
            dependency = line.strip().split(" (")[0]
            if dependency.startswith("@rpath/Qt") and ".framework/" in dependency:
                framework = dependency.split("/")[1]
                if not (QT / "lib" / framework).is_dir():
                    missing.add(f"{binary.name}: {framework}")
    if missing:
        raise RuntimeError("\n".join(sorted(missing)))
    print("Qt framework dependency validation passed.")

def optimize_tools():
    tools = (
        "Assistant.app", "Designer.app", "Linguist.app",
        "balsam", "balsamui", "lrelease", "lupdate",
        "qmlformat", "qmllint", "qmlls", "qsb", "svgtoqml",
        "libpyside6qml*.dylib",
    )
    for pattern in tools:
        for path in QT.parent.glob(pattern):
            print(f"Removing tool: {path.name}")
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink()

def optimize_development_files():
    for name in ("glue", "include", "doc"):
        directory = QT.parent / name
        if directory.is_dir():
            print(f"Removing development directory: {name}")
            shutil.rmtree(directory)
    for stub in QT.parent.glob("Qt*.pyi"):
        if stub.stem not in KEEP_FRAMEWORKS:
            print(f"Removing {stub.name}")
            stub.unlink()
    for translation in (QT / "translations").glob("qtwebengine_*.qm"):
        print(f"Removing {translation.name}")
        translation.unlink()

if __name__ == "__main__":
    optimize_frameworks()
    optimize_plugins()
    optimize_ffmpeg()
    optimize_resources()
    optimize_bindings()
    optimize_tools()
    optimize_development_files()
    validate_dependencies()
    print("Bundle optimization completed.")