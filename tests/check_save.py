from pathlib import Path
from core.big_archive import BigArchive

source = Path.home() / "Desktop" / "09_INI.big"
target = Path.home() / "Desktop" / "BigStudio_TEST.big"

archive = BigArchive(source)

archive.add_file("Data/Test.txt", b"BigStudio test file")

archive.save(target)

print("Archive saved:", target)

verified = BigArchive(target)

for entry in verified.entries:
    if entry.name == "Data/Test.txt":
        print("Test file found:", entry.name)
        print("Contents:", verified.read_file(entry))
        break
else:
    raise RuntimeError("Test file not found")

original = BigArchive(source)

saved_entries = {

    entry.name: entry for entry in verified.entries

}

for entry in original.entries:

    assert original.read_file(entry) == verified.read_file(

        saved_entries[entry.name]

    ), f"Data mismatch: {entry.name}"

print("All original files verified successfully.")


entry = next(

    entry for entry in verified.entries

    if entry.name == "Data/Test.txt"

)

verified.replace_file(entry, b"Modified test content")

verified.rename_file(entry, "Renamed.txt")

assert entry.name == "Data/Renamed.txt"

assert verified.read_file(entry) == b"Modified test content"

verified.delete_file(entry)

assert entry not in verified.entries

print("Replacement, renaming and deletion verified successfully.")

verified.add_file("TestFolder/File1.txt", b"File 1")
verified.add_file("TestFolder/Subfolder/File2.txt", b"File 2")

verified.rename_folder("TestFolder", "RenamedFolder")

names = [entry.name for entry in verified.entries]

assert "RenamedFolder/File1.txt" in names
assert "RenamedFolder/Subfolder/File2.txt" in names

verified.delete_folder("RenamedFolder")

assert not any(
    entry.name.startswith("RenamedFolder/")
    for entry in verified.entries
)

print("Folder renaming and deletion verified successfully.")

verified.save()

reopened = BigArchive(target)

assert len(reopened.entries) == len(original.entries)

saved_entries = {
    entry.name: entry for entry in reopened.entries
}

for entry in original.entries:
    assert original.read_file(entry) == reopened.read_file(
        saved_entries[entry.name]
    ), f"Data mismatch: {entry.name}"

assert not verified.modified

print("Saving after modifications verified successfully.")