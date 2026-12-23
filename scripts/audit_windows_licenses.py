from importlib.metadata import distributions
from pathlib import Path
import shutil
import json
import sys

root = Path("windows-license-audit")
root.mkdir(exist_ok=True)

inventory = []

terms = (
    "license", "licence", "copying", "copyright",
    "notice", "lgpl", "gpl", "third_party",
    "third-party", "thirdparty", "attribution"
)

for dist in sorted(
    distributions(),
    key=lambda d: d.metadata["Name"].casefold()
):
    name = dist.metadata["Name"]
    version = dist.version

    record = {
        "name": name,
        "version": version,
        "license": (
            dist.metadata.get("License-Expression")
            or dist.metadata.get("License")
            or "Not declared"
        ),
        "project_urls": dist.metadata.get_all("Project-URL") or [],
        "license_files": [],
        "native_libraries": [],
    }

    for file in dist.files or []:
        relative = Path(str(file))
        source = Path(dist.locate_file(file))

        if not source.is_file():
            continue

        if relative.suffix.lower() in (".dll", ".pyd"):
            record["native_libraries"].append(str(relative))

        if not any(term in str(relative).lower() for term in terms):
            continue

        if relative.suffix.lower() in (
            ".dll", ".pyd", ".exe", ".py", ".pyc", ".lib"
        ):
            continue

        if relative.is_absolute() or ".." in relative.parts:
            continue

        destination = root / name / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)

        record["license_files"].append(str(relative))

    inventory.append(record)

(root / "dependency-inventory.json").write_text(
    json.dumps(inventory, indent=2),
    encoding="utf-8"
)

python_license = Path(sys.base_prefix) / "LICENSE.txt"

if python_license.is_file():
    shutil.copy2(python_license, root / "Python-LICENSE.txt")

bundle = Path("dist/BigStudio")

(root / "packaged-files.txt").write_text(
    "\n".join(
        str(file.relative_to(bundle))
        for file in sorted(bundle.rglob("*"))
        if file.is_file()
    ),
    encoding="utf-8"
)

print(f"PASS: Inventoried {len(inventory)} distributions")
print("PASS: Windows licensing evidence collected")
