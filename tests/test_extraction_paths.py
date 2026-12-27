import pytest

from core.extraction_paths import (
    safe_extraction_path,
    validate_output_collisions,
)


@pytest.mark.parametrize("name,expected", [
    ("Data/File.ini", "Data/File.ini"),
    ("Data\\File.ini", "Data/File.ini"),
    ("Art/Textures/Image.dds", "Art/Textures/Image.dds"),
    ("Data/My File.txt", "Data/My File.txt"),
    ("Data/COM10.txt", "Data/COM10.txt"),
    ("Data/File.backup.ini", "Data/File.backup.ini"),
])
def test_valid_extraction_path(tmp_path, name, expected):
    result = safe_extraction_path(tmp_path, name, windows=True)
    assert result == tmp_path.resolve() / expected


def test_single_file_extraction(tmp_path):
    result = safe_extraction_path(
        tmp_path, "Data/Subfolder/File.ini",
        single_file=True, windows=True,
    )
    assert result == tmp_path.resolve() / "File.ini"


def test_folder_extraction(tmp_path):
    result = safe_extraction_path(
        tmp_path, "Data/Subfolder/File.ini",
        folder="Data/Subfolder", windows=True,
    )
    assert result == tmp_path.resolve() / "Subfolder/File.ini"


@pytest.mark.parametrize("name", [
    "",
    "../File.txt",
    "Data/../../File.txt",
    "/File.txt",
    "\\File.txt",
    "C:/File.txt",
    "C:File.txt",
    "\\\\server\\share\\File.txt",
    "Data/File.txt:stream",
    "Data/CON.txt",
    "Data/NUL.txt",
    "Data/AUX.txt",
    "Data/PRN.txt",
    "Data/COM1.txt",
    "Data/LPT9.txt",
    "Data/COM\u00b9.txt",
    "Data/File.txt.",
    "Data/File.txt ",
    "Data/File?.txt",
    "Data/File*.txt",
    "Data/File<.txt",
    "Data/File>.txt",
    'Data/File".txt',
    "Data/File|.txt",
    "Data/File\x01.txt",
    "Data/File\x00.txt",
    "Data//File.txt",
    "Data/./File.txt",
    "Data/../File.txt",
])
def test_unsafe_windows_path(tmp_path, name):
    with pytest.raises(ValueError):
        safe_extraction_path(tmp_path, name, windows=True)


@pytest.mark.parametrize("names", [
    ("Data/File.txt", "Data/File.txt"),
    ("Data/File.txt", "data/file.TXT"),
    ("Data/File.txt", "Data/File.txt/Child.txt"),
    ("Data/File.txt/Child.txt", "Data/File.txt"),
    ("Data/File.txt", "data/file.TXT/Child.txt"),
    ("data/file.TXT/Child.txt", "Data/File.txt"),
])
def test_output_collision(tmp_path, names):
    paths = [tmp_path / name for name in names]

    with pytest.raises(ValueError):
        validate_output_collisions(paths, windows=True)


@pytest.mark.parametrize("names", [
    ("Data/File1.txt", "Data/File2.txt"),
    ("Data/File.txt", "Art/File.txt"),
    ("Data/File.txt", "Data/Subfolder/File.txt"),
])
def test_distinct_output_paths(tmp_path, names):
    paths = [tmp_path / name for name in names]
    validate_output_collisions(paths, windows=True)


def test_symlink_escape(tmp_path):
    destination = tmp_path / "destination"
    outside = tmp_path / "outside"

    destination.mkdir()
    outside.mkdir()

    try:
        (destination / "Link").symlink_to(
            outside, target_is_directory=True
        )
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlinks unavailable")

    with pytest.raises(ValueError):
        safe_extraction_path(
            destination, "Link/File.txt", windows=True
        )


@pytest.mark.parametrize("link_type", [
    "directory",
    "file",
    "dangling",
])
def test_internal_extraction_links(tmp_path, link_type):
    destination = tmp_path / "destination"
    destination.mkdir()

    target = destination / "Target"
    link = destination / "Link"

    if link_type == "directory":
        target.mkdir()
        archive_name = "Link/File.txt"
    elif link_type == "file":
        target.write_bytes(b"original")
        archive_name = "Link"
    else:
        archive_name = "Link"

    try:
        link.symlink_to(
            target,
            target_is_directory=(link_type == "directory")
        )
    except (OSError, NotImplementedError):
        pytest.skip("Symbolic links unavailable")

    with pytest.raises(ValueError):
        safe_extraction_path(
            destination,
            archive_name,
            windows=True
        )
