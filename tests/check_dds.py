from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
from core.image_converter import convert_image

with TemporaryDirectory() as directory:
    folder = Path(directory)

    original = Image.new("RGBA", (128, 128), (100, 150, 200, 128))
    source = folder / "source.png"
    original.save(source)

    for compression in [None, "DXT1", "DXT3", "DXT5"]:
        name = compression or "Uncompressed"
        output = folder / f"{name}.dds"

        convert_image(source.read_bytes(), output, compression)

        with Image.open(output) as result:
            assert result.size == original.size
            result.load()

            pixel = result.convert("RGBA").getpixel((0, 0))

        if compression:
            assert output.read_bytes()[84:88] == compression.encode("ascii")

        print(f"{name}: OK")
        print(f"  Size: {output.stat().st_size:,} bytes")
        print(f"  RGBA: {pixel}")

print("All DDS compression tests passed.")