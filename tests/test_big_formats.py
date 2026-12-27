import struct
import pytest

from core.big_archive import BigArchive


def make_archive(path, signature, files):
    names = [
        name.encode("latin-1") + b"\x00"
        for name in files
    ]

    header_size = 16 + sum(8 + len(name) for name in names)
    archive_size = header_size + sum(len(data) for data in files.values())

    header = bytearray(signature)
    header.extend(struct.pack("<I", archive_size))
    header.extend(struct.pack(">II", len(files), header_size))

    offset = header_size
    payload = bytearray()

    for name, data in zip(names, files.values()):
        header.extend(struct.pack(">II", offset, len(data)))
        header.extend(name)
        payload.extend(data)
        offset += len(data)

    path.write_bytes(header + payload)


@pytest.mark.parametrize("signature", [b"BIGF", b"BIG4"])
def test_format_preservation(tmp_path, signature):
    source = tmp_path / "original.big"
    target = tmp_path / "saved.big"

    files = {
        "Data/Test.ini": b"Object Test\nEnd\n",
        "Data/Binary.bin": bytes(range(256)),
        "Data/Empty.txt": b"",
    }

    make_archive(source, signature, files)
    original = source.read_bytes()

    archive = BigArchive(source)
    assert archive.signature == signature

    archive.add_file("Data/Added.txt", b"Added content")
    archive.save(target)

    assert target.read_bytes()[:4] == signature
    assert archive.signature == signature
    assert source.read_bytes() == original

    archive = BigArchive(target)

    entry = next(
        entry for entry in archive.entries
        if entry.name == "Data/Added.txt"
    )

    archive.replace_file(entry, b"Modified content")
    archive.rename_file(entry, "Renamed.txt")
    archive.save()

    archive = BigArchive(target)
    assert archive.signature == signature

    entry = next(
        entry for entry in archive.entries
        if entry.name == "Data/Renamed.txt"
    )

    assert archive.read_file(entry) == b"Modified content"

    archive.delete_file(entry)
    archive.save()

    reopened = BigArchive(target)
    assert reopened.signature == signature

    assert {
        entry.name: reopened.read_file(entry)
        for entry in reopened.entries
    } == files

    assert source.read_bytes() == original


def test_new_archive_defaults_to_bigf(tmp_path):
    target = tmp_path / "new.big"

    archive = BigArchive.create(target)
    archive.save()

    reopened = BigArchive(target)

    assert reopened.signature == b"BIGF"
    assert reopened.file_count == 0
    assert target.stat().st_size == 16


@pytest.mark.parametrize("signature", [b"BIGF", b"BIG4"])
def test_empty_archive_preservation(tmp_path, signature):
    source = tmp_path / "empty.big"

    make_archive(source, signature, {})

    archive = BigArchive(source)
    archive.save()

    reopened = BigArchive(source)

    assert reopened.signature == signature
    assert reopened.file_count == 0
    assert source.stat().st_size == 16


def test_empty_archive_failed_save(tmp_path):
    target = tmp_path / "missing_directory" / "new.big"

    archive = BigArchive.create(target)

    with pytest.raises(FileNotFoundError):
        archive.save()

    assert archive.modified
    assert not target.exists()
