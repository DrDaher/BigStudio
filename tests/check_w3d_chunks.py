from pathlib import Path
from core.w3d_parser import read_chunks
def inspect_chunks(data, depth=0):
    for chunk in read_chunks(data):
        print(f"{'  ' * depth}0x{chunk.chunk_id:08X} | Size: {len(chunk.data)}")
        if chunk.has_children:
            inspect_chunks(chunk.data, depth + 1)
data = (Path.home() / "Desktop/UVMig29.w3d").read_bytes()
inspect_chunks(data)