from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
from core.image_converter import convert_image

with TemporaryDirectory() as directory:
    folder = Path(directory)

    original = Image.new("RGBA", (128, 128), (100, 150, 200, 128))

    formats = ["png", "tga", "dds"]

    for source_format in formats:
        source = folder / f"source.{source_format}"
        original.save(source)

        for target_format in formats:
            if source_format == target_format:
                continue

            output = folder / f"converted.{target_format}"

            convert_image(source.read_bytes(), output)

            with Image.open(output) as result:
                assert result.size == original.size
                assert result.convert("RGBA").tobytes() == original.tobytes()

            print(f"{source_format.upper()} -> {target_format.upper()}: OK")

print("All conversion tests passed.")