import sys
from pathlib import Path


def validate_archive_parts(name, windows=False):
    parts = name.replace("\\", "/").split("/")

    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"Unsafe archive path: {name}")

    for part in parts:
        if ":" in part or "\x00" in part:
            raise ValueError(f"Unsafe archive path: {name}")

        if windows:
            import ntpath

            if ntpath.isreserved(part):
                raise ValueError(
                    f"Invalid Windows archive path: {name}"
                )

    return parts


def safe_extraction_path(
    destination, name, single_file=False,
    folder=None, windows=None
):
    if windows is None:
        windows = sys.platform == "win32"

    parts = validate_archive_parts(name, windows)

    if single_file:
        parts = parts[-1:]

    elif folder is not None:
        folder_parts = validate_archive_parts(folder, windows)

        if parts[:len(folder_parts)] != folder_parts:
            raise ValueError(f"Invalid archive folder: {name}")

        if len(parts) <= len(folder_parts):
            raise ValueError(f"Invalid archive entry: {name}")

        parts = parts[len(folder_parts) - 1:]

    destination = Path(destination).resolve()
    output = destination.joinpath(*parts)

    current = destination

    for part in parts:
        current = current / part

        if current.is_symlink() or current.is_junction():
            raise ValueError(
                f"Unsafe extraction link: {current}"
            )

    resolved = output.resolve()

    if resolved == destination or not resolved.is_relative_to(destination):
        raise ValueError(f"Unsafe archive path: {name}")

    return output


def validate_output_collisions(paths, windows=None):
    if windows is None:
        windows = sys.platform == "win32"

    def path_key(path):
        parts = Path(path).parts
        if windows:
            return tuple(part.casefold() for part in parts)
        return parts

    files = set()
    directories = set()

    for path in paths:
        key = path_key(path)

        if key in files:
            raise ValueError(
                f"Duplicate extraction destination: {path}"
            )

        if key in directories:
            raise ValueError(
                f"File and directory collision: {path}"
            )

        for parent in Path(path).parents:
            parent_key = path_key(parent)

            if parent_key in files:
                raise ValueError(
                    f"File and directory collision: {parent}"
                )

            directories.add(parent_key)

        files.add(key)
