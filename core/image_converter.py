from pathlib import Path
from io import BytesIO
from PIL import Image
import struct
from tempfile import TemporaryDirectory

def generate_mipmaps(image):

    levels = [image]

    width, height = image.size

    while width > 1 or height > 1:

        width = max(1, width // 2)

        height = max(1, height // 2)

        level = levels[-1].resize(

            (width, height),

            Image.Resampling.LANCZOS

        )

        levels.append(level)

    return levels

def correct_dxt3_alpha(image, output_path):

    data = bytearray(output_path.read_bytes())

    alpha = image.getchannel("A")

    pixels = alpha.load()

    width, height = image.size

    offset = 128

    for block_y in range(0, height, 4):

        for block_x in range(0, width, 4):

            alpha_block = 0

            for y in range(4):

                for x in range(4):

                    px = min(block_x + x, width - 1)

                    py = min(block_y + y, height - 1)

                    value = (pixels[px, py] * 15 + 127) // 255

                    shift = (y * 4 + x) * 4

                    alpha_block |= value << shift

            data[offset:offset + 8] = alpha_block.to_bytes(8, "little")

            offset += 16

    output_path.write_bytes(data)

def save_dds_with_mipmaps(image, output_path, compression=None):

    levels = generate_mipmaps(image)

    options = {}

    if compression:

        options["pixel_format"] = compression

    header = None

    payload = bytearray()

    for level in levels:

        buffer = BytesIO()

        level.save(buffer, format="DDS", **options)

        data = buffer.getvalue()

        if compression == "DXT3":

            with TemporaryDirectory() as directory:

                temp_path = Path(directory) / "level.dds"

                temp_path.write_bytes(data)

                correct_dxt3_alpha(level, temp_path)

                data = temp_path.read_bytes()

        if header is None:

            header = bytearray(data[:128])

        payload.extend(data[128:])

    if len(levels) > 1:

        flags = struct.unpack_from("<I", header, 8)[0]

        flags |= 0x20000

        struct.pack_into("<I", header, 8, flags)

        struct.pack_into("<I", header, 28, len(levels))

        caps = struct.unpack_from("<I", header, 108)[0]

        caps |= 0x400008

        struct.pack_into("<I", header, 108, caps)

    if compression:

        block_size = 8 if compression == "DXT1" else 16

        width, height = image.size

        linear_size = (

            ((width + 3) // 4)

            * ((height + 3) // 4)

            * block_size

        )

        struct.pack_into("<I", header, 20, linear_size)

    output_path.write_bytes(header + payload)

def convert_image(
    data,
    output_path,
    dds_compression=None,
    mipmaps=False
):
    output_path = Path(output_path)
    extension = output_path.suffix.lower()

    formats = {
        ".png": "PNG",
        ".tga": "TGA",
        ".dds": "DDS",
    }

    if extension not in formats:
        raise ValueError("Unsupported output format")

    with Image.open(BytesIO(data)) as source:
        image = source.convert("RGBA")
        if extension == ".dds" and mipmaps:
            save_dds_with_mipmaps(
                image,
                output_path,
                dds_compression
            )
            return
        options = {}

        if extension == ".dds" and dds_compression:
            options["pixel_format"] = dds_compression
        image.save(
            output_path,
            format=formats[extension],
            **options
        )
        if extension == ".dds" and dds_compression == "DXT3":

            correct_dxt3_alpha(image, output_path)
