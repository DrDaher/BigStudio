import struct
import os
import tempfile
from pathlib import Path
from dataclasses import dataclass


@dataclass
class BigEntry:
    name: str
    offset: int
    size: int
    data: bytes | None = None


class BigArchive:

    def __init__(self, path):
        self.path = Path(path)
        self.modified = False
        self.signature = None
        self.archive_size = 0
        self.header_size = 0
        self.entries = []

        self.read_archive()

    @classmethod
    def create(cls, path):
        archive = cls.__new__(cls)
        archive.path = Path(path)
        archive.modified = True
        archive.signature = b"BIGF"
        archive.archive_size = 16
        archive.header_size = 16
        archive.entries = []
        return archive

    def read_archive(self):
        actual_size = self.path.stat().st_size
        with self.path.open("rb") as file:
            self.signature = file.read(4)
            if self.signature not in (b"BIGF", b"BIG4"):
                raise ValueError("Unsupported BIG archive format")
            self.archive_size = struct.unpack("<I", file.read(4))[0]
            file_count = struct.unpack(">I", file.read(4))[0]
            self.header_size = struct.unpack(">I", file.read(4))[0]
            if not 16 <= self.header_size <= actual_size:
                raise ValueError("Invalid archive header size")
            self.entries.clear()
            for _ in range(file_count):
                if file.tell() + 8 > self.header_size:
                    raise ValueError("Invalid archive index")
                offset, size = struct.unpack(">II", file.read(8))
                name_bytes = bytearray()
                while file.tell() < self.header_size:
                    char = file.read(1)
                    if char == b"\x00":
                        break
                    if not char:
                        raise ValueError("Unexpected end of archive")
                    name_bytes.extend(char)
                else:
                    raise ValueError("Invalid filename")
                name = name_bytes.decode("latin-1")
                name = name.replace("\\", "/")
                if offset < self.header_size or offset + size > actual_size:
                    raise ValueError(f"Invalid file entry: {name}")
                self.entries.append(
                    BigEntry(name, offset, size)
                )

    def read_file(self, entry):
        if entry.data is not None:
            return entry.data
        with self.path.open("rb") as file:
            file.seek(entry.offset)
            data = file.read(entry.size)
            if len(data) != entry.size:
                raise ValueError("Incomplete file data")
            return data


    def add_file(self, name, data):
        name = name.replace("\\", "/").strip("/")
        if not name or any(
            part in ("", ".", "..") for part in name.split("/")
        ) or ":" in name or "\x00" in name:
            raise ValueError("Invalid archive path")
        for entry in self.entries:
            if entry.name.casefold() == name.casefold():
                raise ValueError(f"File already exists: {name}")
        entry = BigEntry(
            name=name,
            offset=0,
            size=len(data),
            data=data
        )
        self.entries.append(entry)
        self.modified = True
        return entry

    def replace_file(self, entry, data):
        if entry not in self.entries:
            raise ValueError("File not found in archive")
        entry.data = data
        entry.size = len(data)
        self.modified = True

    def delete_file(self, entry):
        if entry not in self.entries:
            raise ValueError("File not found in archive")
        self.entries.remove(entry)
        self.modified = True

    def delete_folder(self, name):
        prefix = name.replace("\\", "/").strip("/") + "/"
        remaining = [
            entry for entry in self.entries
            if not entry.name.casefold().startswith(prefix.casefold())
        ]

        if len(remaining) == len(self.entries):
            raise ValueError(f"Folder not found: {name}")
        self.entries = remaining
        self.modified = True

    def rename_file(self, entry, new_name):
        if entry not in self.entries:
            raise ValueError("File not found in archive")
        if not new_name.strip() or new_name in (".", "..") or any(
            char in new_name for char in '/\\:\x00'
        ):
            raise ValueError("Invalid filename")
        parent = entry.name.rpartition("/")[0]
        new_path = f"{parent}/{new_name}" if parent else new_name
        for existing in self.entries:
            if existing is not entry:
                if existing.name.casefold() == new_path.casefold():
                    raise ValueError(f"File already exists: {new_name}")
        entry.name = new_path
        self.modified = True


    def rename_folder(self, name, new_name):
        if not new_name.strip() or new_name in (".", "..") or any(
            char in new_name for char in '/\\:\x00'
        ):
            raise ValueError("Invalid folder name")
        parent = name.rpartition("/")[0]
        new_path = f"{parent}/{new_name}" if parent else new_name
        prefix = name + "/"
        new_prefix = new_path + "/"
        affected = [
            entry for entry in self.entries
            if entry.name.casefold().startswith(prefix.casefold())
        ]
        if not affected:
            raise ValueError("Folder not found")
        for entry in self.entries:
            if entry not in affected:
                if (
                    entry.name.casefold().startswith(new_prefix.casefold())
                    or entry.name.casefold() == new_path.casefold()
                ):
                    raise ValueError("Destination already exists")
        for entry in affected:
            entry.name = new_prefix + entry.name[len(prefix):]
        self.modified = True


    def save(self, path=None):
        target = Path(path) if path is not None else self.path
        names = [
            entry.name.replace("/", "\\").encode("latin-1") + b"\x00"
            for entry in self.entries
        ]
        header_size = 16 + sum(
            8 + len(name) for name in names
        )
        archive_size = header_size + sum(
            entry.size for entry in self.entries
        )
        offsets = []
        offset = header_size
        for entry in self.entries:
            offsets.append(offset)
            offset += entry.size
        if self.signature not in (b"BIGF", b"BIG4"):
            raise ValueError("Unsupported BIG archive format")

        header = bytearray(self.signature)
        header.extend(struct.pack("<I", archive_size))
        header.extend(struct.pack(">I", len(self.entries)))
        header.extend(struct.pack(">I", header_size))
        for entry, name, offset in zip(
            self.entries, names, offsets
        ):
            header.extend(struct.pack(">II", offset, entry.size))
            header.extend(name)

        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=target.parent,
                suffix=".tmp",
                delete=False
            ) as temp_file:
                temp_path = Path(temp_file.name)
                temp_file.write(header)
                for entry in self.entries:
                    data = self.read_file(entry)
                    if len(data) != entry.size:
                        raise ValueError(
                            f"Invalid file size: {entry.name}"
                        )
                    temp_file.write(data)
                temp_file.flush()
                os.fsync(temp_file.fileno())
                verified = BigArchive(temp_path)
            if verified.signature != self.signature:
                raise ValueError("Archive format verification failed")

            if len(verified.entries) != len(self.entries):
                raise ValueError("Archive verification failed")
            for original, saved in zip(self.entries, verified.entries):
                if (
                    original.name != saved.name
                    or original.size != saved.size
                ):
                    raise ValueError("Archive entry verification failed")
            os.replace(temp_path, target)
        except Exception:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
            raise
        self.path = target
        self.archive_size = archive_size
        self.header_size = header_size
        for entry, offset in zip(self.entries, offsets):
            entry.offset = offset
            entry.data = None
        self.modified = False

    @property
    def file_count(self):
        return len(self.entries)