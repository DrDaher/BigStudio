import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
from core.image_converter import convert_image

with TemporaryDirectory() as directory:
    folder = Path(directory)

    original = Image.new("RGBA", (128, 64), (100, 150, 200, 128))
    source = folder / "source.png"
    original.save(source)

    for compression in [None, "DXT1", "DXT3", "DXT5"]:
        name = compression or "Uncompressed"
        output = folder / f"{name}.dds"

        convert_image(
            source.read_bytes(),
            output,
            compression,
            mipmaps=True
        )

        data = output.read_bytes()
        mipmap_count = struct.unpack_from("<I", data, 28)[0]

        assert mipmap_count == 8

        width, height = original.size
        expected_size = 128

        for _ in range(mipmap_count):
            if compression:
                block_size = 8 if compression == "DXT1" else 16
                expected_size += (
                    ((width + 3) // 4)
                    * ((height + 3) // 4)
                    * block_size
                )
            else:
                expected_size += width * height * 4

            width = max(1, width // 2)
            height = max(1, height // 2)

        assert len(data) == expected_size

        with Image.open(output) as result:
            assert result.size == original.size
            result.load()

        print(f"{name}: OK")
        print(f"  Mipmap levels: {mipmap_count}")
        print(f"  File size: {len(data):,} bytes")

print("All mipmap tests passed.")