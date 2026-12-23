import pytest
from core.big_archive import BigArchive


@pytest.fixture
def archive(tmp_path):
    path = tmp_path / "source.big"
    archive = BigArchive.create(path)
    archive.save()
    archive = BigArchive(path)
    archive.add_file("Data/Config.ini", b"Test = 1")
    archive.add_file("Data/Subfolder/File.txt", b"Original content")
    archive.add_file("Art/Binary.bin", bytes(range(256)))
    archive.save()
    return BigArchive(path)


def contents(archive):
    return {
        entry.name: archive.read_file(entry)
        for entry in archive.entries
    }


def test_create_empty_archive(tmp_path):
    path = tmp_path / "empty.big"
    archive = BigArchive.create(path)
    archive.save()
    archive = BigArchive(path)
    assert path.stat().st_size == 16
    assert len(archive.entries) == 0


def test_read_archive(archive):
    assert len(archive.entries) == 3
    assert contents(archive)["Data/Config.ini"] == b"Test = 1"
    assert contents(archive)["Art/Binary.bin"] == bytes(range(256))


def test_add_file(archive):
    archive.add_file("Data/New.txt", b"New content")
    archive.save()
    reopened = BigArchive(archive.path)
    assert contents(reopened)["Data/New.txt"] == b"New content"


def test_replace_file(archive):
    entry = archive.entries[0]
    name = entry.name
    archive.replace_file(entry, b"Replacement")
    archive.save()
    assert contents(BigArchive(archive.path))[name] == b"Replacement"


def test_rename_file(archive):
    entry = next(
        entry for entry in archive.entries
        if entry.name == "Data/Config.ini"
    )
    archive.rename_file(entry, "Renamed.ini")
    archive.save()
    result = contents(BigArchive(archive.path))
    assert "Data/Config.ini" not in result
    assert result["Data/Renamed.ini"] == b"Test = 1"


def test_delete_file(archive):
    entry = archive.entries[0]
    name = entry.name
    archive.delete_file(entry)
    archive.save()
    result = contents(BigArchive(archive.path))
    assert name not in result
    assert len(result) == 2


def test_rename_folder(archive):
    archive.rename_folder("Data", "Renamed")
    archive.save()
    result = contents(BigArchive(archive.path))
    assert "Renamed/Config.ini" in result
    assert "Renamed/Subfolder/File.txt" in result
    assert not any(name.startswith("Data/") for name in result)


def test_delete_folder(archive):
    archive.delete_folder("Data")
    archive.save()
    result = contents(BigArchive(archive.path))
    assert result == {"Art/Binary.bin": bytes(range(256))}


def test_save_as_preserves_original(archive, tmp_path):
    source = archive.path
    original = contents(archive)
    target = tmp_path / "copy.big"

    archive.add_file("New.txt", b"New content")
    archive.save(target)

    assert contents(BigArchive(source)) == original
    assert contents(BigArchive(target)) == {
        **original,
        "New.txt": b"New content",
    }


def test_save_clears_modified_flag(archive):
    archive.add_file("New.txt", b"New content")
    assert archive.modified
    archive.save()
    assert not archive.modified


def test_save_empty_after_deletion(archive):
    for entry in list(archive.entries):
        archive.delete_file(entry)

    archive.save()
    assert len(BigArchive(archive.path).entries) == 0


def test_failed_save_preserves_original(archive, monkeypatch):
    original = contents(archive)
    archive.add_file("New.txt", b"New content")

    def fail_replace(*args, **kwargs):
        raise PermissionError("Simulated file lock")

    with monkeypatch.context() as patch:
        patch.setattr("core.big_archive.os.replace", fail_replace)

        with pytest.raises(PermissionError):
            archive.save()

    assert contents(BigArchive(archive.path)) == original
    assert archive.modified
    assert not list(archive.path.parent.glob("*.tmp"))

    archive.save()
    assert contents(BigArchive(archive.path))["New.txt"] == b"New content"
    assert not archive.modified
