from pathlib import Path
from core.w3d_parser import read_chunks, parse_hierarchy, parse_hlod
data = (Path.home() / "Desktop/UVMig29.w3d").read_bytes()
for chunk in read_chunks(data):
    if chunk.chunk_id == 0x100:
        pivots = parse_hierarchy(chunk.data)
        print("PIVOTS:")
        for index, pivot in enumerate(pivots):
            print(index, pivot.name, "Parent:", pivot.parent, "Position:", pivot.translation, "Rotation:", pivot.rotation)
    elif chunk.chunk_id == 0x700:
        attachments = parse_hlod(chunk.data)
        print("ATTACHMENTS:")
        for attachment in attachments:
            print(attachment.name, "Pivot:", attachment.pivot_index)