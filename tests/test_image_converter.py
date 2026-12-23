import struct
from io import BytesIO

import pytest
from PIL import Image
from core.image_converter import convert_image


@pytest.fixture
def original():
    return Image.new("RGBA", (128, 128), (100, 150, 200, 128))


@pytest.mark.parametrize("source_format,target_format", [
    ("png", "tga"),
    ("png", "dds"),
    ("tga", "png"),
    ("tga", "dds"),
    ("dds", "png"),
    ("dds", "tga"),
])
def test_image_conversion(original, tmp_path, source_format, target_format):
    source = tmp_path / f"source.{source_format}"
    output = tmp_path / f"converted.{target_format}"

    original.save(source)
    convert_image(source.read_bytes(), output)

    with Image.open(output) as result:
        assert result.size == original.size
        assert result.convert("RGBA").tobytes() == original.tobytes()


@pytest.mark.parametrize("compression,expected_size", [
    (None, 65664),
    ("DXT1", 8320),
    ("DXT3", 16512),
    ("DXT5", 16512),
])
def test_dds_compression(original, tmp_path, compression, expected_size):
    source = BytesIO()
    original.save(source, format="PNG")
    output = tmp_path / "compressed.dds"

    convert_image(source.getvalue(), output, compression)

    data = output.read_bytes()
    assert data[:4] == b"DDS "
    assert len(data) == expected_size

    if compression:
        assert data[84:88] == compression.encode("ascii")

    with Image.open(output) as result:
        assert result.size == original.size
        result.load()

        pixel = result.convert("RGBA").getpixel((0, 0))

        if compression is None:
            assert pixel == (100, 150, 200, 128)

        elif compression == "DXT3":
            assert abs(pixel[3] - 128) <= 8

        elif compression == "DXT5":
            assert abs(pixel[3] - 128) <= 8


@pytest.mark.parametrize("compression", [
    None, "DXT1", "DXT3", "DXT5"
])
def test_dds_mipmaps(tmp_path, compression):
    original = Image.new("RGBA", (128, 64), (100, 150, 200, 128))
    source = BytesIO()
    original.save(source, format="PNG")
    output = tmp_path / "mipmaps.dds"

    convert_image(
        source.getvalue(),
        output,
        compression,
        mipmaps=True,
    )

    data = output.read_bytes()
    assert data[:4] == b"DDS "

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
