<p align="center">
  <img src="resources/BigStudio.png" width="160" alt="BigStudio Logo">
</p>
<h1 align="center">BigStudio</h1>
<p align="center">
  BIG Archive Editor &amp; W3D Asset Viewer for macOS
</p>

A macOS utility for browsing, editing and managing BIG archives,
designed for Command & Conquer: Generals and Zero Hour modding.

Developed by **DrDaher — Artis Ingenium**.

## Screenshot

<p align="center">
  <img src="screenshots/w3d-preview.png" width="100%" alt="BigStudio W3D Preview">
</p>

*The MiG model featured in this screenshot belongs to the
[Operation Firestorm](https://www.moddb.com/mods/operation-firestorm)
mod development team. All credit goes to its respective creators.
The model is shown for demonstration purposes only and is not
distributed with BigStudio.*

## Features

### BIG Archive Management
- Open, create, edit and save BIG archives.
- Add, replace, rename and delete files and folders.
- Extract individual files, folders or entire archives.
- Persistent extraction directory.
- Overwrite protection and unsaved changes detection.

### File Browsing
- Two independent file browsers.
- Three resizable panels.
- Clickable breadcrumb navigation.
- Instant filename filtering in the secondary browser.
- Keyboard navigation.

### Text and INI Editing
- INI syntax highlighting.
- Find and replace.
- Current-line highlighting and indentation guides.
- Line and column indicators.
- Encoding and line-ending preservation.

### Image Processing
- DDS, TGA and PNG previews.
- Bidirectional image conversion.
- DXT1, DXT3, DXT5 and uncompressed DDS formats.
- Optional mipmap generation.

### W3D Model Preview
- Interactive 3D rendering.
- Model rotation and zoom.
- Automatic local texture loading.
- Manual texture assignment.
- Texture filename listing.
- Individual object visibility controls.

### Audio
- Integrated WAV and MP3 playback.

## System Requirements

- macOS
- Apple Silicon (ARM64)

Intel-based Macs have not been tested.

## Installation

Download BigStudio from the GitHub Releases section
and move BigStudio.app into your Applications folder.

## Running from Source

Python 3.14 is the current development environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 main.py
```

## Building the Application

```bash
python3 setup.py py2app
```

The generated application will be available in the dist directory.

## Development Status

Version 0.1.0 — Beta

BigStudio is under active development.
W3D animation playback is not currently supported.

Game compatibility of modified BIG archives has not yet been
fully validated. Always keep backups of original game files.

## License

Released under the MIT License.
Third-party dependencies retain their respective licenses.

## Disclaimer

BigStudio is an independent, unofficial modding utility.
It is not affiliated with or endorsed by Electronic Arts.

No original game assets are distributed with this project.

## Author

**DrDaher — Artis Ingenium**

Copyright © 2026