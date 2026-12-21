import sys

from core.big_archive import BigArchive


archive = BigArchive(sys.argv[1])

print("Format:", archive.signature.decode())
print("Files:", archive.file_count)
print("Archive size:", archive.archive_size)
print("Header size:", archive.header_size)

print("\nFirst 20 entries:\n")

for entry in archive.entries[:20]:
    print(f"{entry.name} | {entry.size:,} bytes")