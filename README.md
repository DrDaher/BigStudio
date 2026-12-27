<p align="center">
  <img src="resources/BigStudio-logo.png" width="450" alt="BigStudio Logo">
</p>

<p align="center">
  Archive Management · File Editing · Asset Visualization
</p>

<p align="center">
  macOS Apple Silicon — Beta | Windows x64 — v0.2.2 Beta candidate
</p>

---

## Overview

BigStudio is a desktop utility for archive management, file editing,
asset exploration and interactive 3D visualization.

It combines archive browsing and editing, text editing, image processing,
audio playback, and W3D model and animation visualization within a unified
three-panel interface.

BigStudio supports standalone files as well as resources contained within
BIG archives, allowing users to explore and manage assets without requiring
prior extraction.

Designed for game modding, asset management and general file exploration,
BigStudio brings together capabilities traditionally associated with utilities
such as FinalBIG, XCC Mixer and W3D Viewer.

Developed by DrDaher — Artis Ingenium.

<p align="center">
  <img src="screenshots/overview.png" width="100%" alt="BigStudio — Unified three-panel interface.">
</p>

<p align="center"><em>BigStudio — Unified three-panel interface.</em></p>

## Features

### Archive Management

Create, browse, modify and extract BIG archives directly within the
application.

<p align="center">
  <img src="screenshots/archive-management.png" width="100%" alt="BIG archive browsing and integrated file management.">
</p>

<p align="center"><em>BIG archive browsing and integrated file management.</em></p>

- Support for BIGF and BIG4 archive formats.
- Create, open, edit and save archives.
- Add, replace, rename and delete archive contents.
- Extract individual files, folders or entire archives.
- Preserve directory structures during extraction.
- Persistent extraction directory.
- Overwrite protection and unsaved changes detection.

### File Browsing

Two independent file browsers provide simultaneous access to filesystem
directories and archive contents.

- Three resizable interface panels.
- Clickable breadcrumb navigation.
- Drive selection on Windows.
- Instant, case-insensitive filename filtering in both browsers.
- Keyboard navigation and filename matching.
- Direct browsing of BIG archive contents.
- Integrated file previews without prior extraction.
- Resource assignment from the secondary browser.

### Text Editor

An integrated text editor allows configuration files and other supported
text resources to be viewed and modified directly.

<p align="center">
  <img src="screenshots/ini-editing.png" width="100%" alt="Integrated INI editor with syntax highlighting.">
</p>

<p align="center"><em>Integrated INI editor with syntax highlighting.</em></p>

- Support for INI, TXT, STR and XML files.
- INI syntax highlighting.
- Find and replace.
- Case-sensitive and whole-word search.
- Current-line highlighting.
- Indentation guides.
- Line and column indicators.
- Encoding and consistent line-ending preservation.
- Direct editing of supported files within BIG archives.

### Image Viewer and Conversion

Preview, convert and export supported image resources directly within
BigStudio, without requiring external image-processing applications.

<p align="center">
  <img src="screenshots/textures-view-export.png" width="100%" alt="Integrated texture visualization, conversion and export.">
</p>

<p align="center"><em>Integrated texture visualization, conversion and export.</em></p>

- DDS, TGA and PNG image support.
- Transparency support.
- Automatic image fitting.
- Direct preview of images stored within BIG archives.
- Bidirectional conversion between DDS, TGA and PNG.
- Uncompressed DDS output.
- DXT1, DXT3 and DXT5 compression.
- Optional mipmap generation.
- Transparency preservation where supported by the output format.

### Audio Playback

Listen to supported audio resources directly within BigStudio.

- WAV and MP3 playback.
- Playback of supported audio files within BIG archives.
- Integrated audio playback without an external player.

### W3D Model Viewer

Explore supported W3D models using an interactive OpenGL-based viewport.

<p align="center">
  <img src="screenshots/assign-texture.png" width="100%" alt="Interactive W3D model visualization and manual texture assignment.">
</p>

<p align="center"><em>Interactive W3D model visualization and manual texture assignment.</em></p>

- Interactive model rotation and zoom.
- Automatic texture loading.
- Manual texture assignment.
- Texture filename listing.
- Individual object visibility controls.
- Static and hierarchical model rendering.
- Rigid and skinned mesh support.
- Embedded and external skeleton support.
- Automatic and manual skeleton assignment.
- Default viewing orientations for rigid and skinned models.

### W3D Animation Viewer

Preview supported W3D animations directly within the model viewport.

<p align="center">
  <img src="screenshots/animation-play.png" width="100%" alt="W3D animation playback with integrated animation controls.">
</p>

<p align="center"><em>W3D animation playback with integrated animation controls.</em></p>

- Embedded animation loading.
- External animation assignment.
- Rigid hierarchical animation playback.
- Skinned mesh animation playback.
- Skeleton compatibility validation.
- Multiple animations within a single preview session.
- Animation selection by double-click or keyboard navigation.
- Frame-by-frame navigation.
- Play, pause and stop controls.
- Original pose restoration when playback is stopped.
- Camera, texture and object visibility preservation during playback.

#### Animation Assignment

<p align="center">
  <img src="screenshots/assign-animation.png" width="100%" alt="Assignment of external W3D animations to the active model.">
</p>

<p align="center"><em>Assignment of external W3D animations to the active model.</em></p>

Animations can be assigned through:

- Primary browser context menu.
- Secondary browser context menu.
- Drag-and-drop from the secondary browser.
- Drag-and-drop from macOS Finder.

Animation assignment supports standalone W3D files and resources stored
within BIG archives.

BigStudio is a model and animation viewer. It does not modify or export
W3D models, skeletons or animations.

## Supported File Formats

| Format | Functionality |
| :--- | :--- |
| BIG | Browse, create, edit, save and extract |
| W3D | Interactive model and animation visualization |
| INI | Preview and edit with syntax highlighting |
| TXT | Preview and edit |
| STR | Preview and edit |
| XML | Preview and edit |
| DDS | Preview and convert |
| TGA | Preview and convert |
| PNG | Preview and convert |
| WAV | Audio playback |
| MP3 | Audio playback |

## Compatibility

BigStudio is not restricted to a particular game. Its functionality is
based on supported file formats rather than specific game installations.

BIG archive management and W3D visualization have been developed and
tested using assets associated with Command & Conquer: Generals and
Command & Conquer: Generals – Zero Hour, including community modifications.

Modified BIG archives have been successfully tested in-game with
Command & Conquer: Generals – Zero Hour.

Standalone text, image and audio processing can be used independently
of any game or archive.

Compatibility with every BIG or W3D format variant is not guaranteed.

## System Requirements

| Component | Requirement |
| :--- | :--- |
| Operating system | macOS |
| Architecture | Apple Silicon (ARM64) |
| Graphics | OpenGL |
| Python installation | Not required for the standalone application |

The application has been tested on Apple Silicon running macOS 27.2.
Compatibility with earlier macOS versions and Intel-based Macs has
not been established.

## Installation

The standalone macOS application is distributed through the
[GitHub Releases](https://github.com/DrDaher/BigStudio/releases) page.

1. Download the desired macOS release.
2. Extract the downloaded ZIP archive.
3. Move `BigStudio.app` into the Applications folder.
4. Launch BigStudio.

The standalone application includes its required Python runtime and
dependencies. No additional Python installation is required.

### macOS Security

BigStudio is not currently notarized by Apple.

If macOS prevents the application from opening, review the security
notification under System Settings → Privacy & Security.

Only approve applications downloaded from a trusted source.

## Windows x64 — v0.2.2 Beta candidate

The Windows edition provides BIG archive management, integrated text
editing, image processing, audio playback and interactive W3D model
and animation visualization.

### Windows Installation

1. Download the Windows x64 ZIP from GitHub Releases when available.
2. Extract the complete archive into a directory of your choice.
3. Double-click `BigStudio.exe`.

Keep the `_internal` directory alongside `BigStudio.exe`.

No separate Python installation or command-line configuration is required.

### Windows Compatibility

- Architecture: Windows x64.
- Software OpenGL rendering is enabled automatically.
- Hardware-accelerated rendering has not been fully validated.
- Rendering performance may vary with model complexity and CPU performance.
- Windows ARM64 and 32-bit Windows are not supported by this build.
- Compatibility across Windows versions and hardware configurations
  has not been comprehensively established.

The Windows edition is an experimental preview, not a stable release.
The executable is not digitally signed.

### Windows Diagnostics

Diagnostic information is written to:

`%LOCALAPPDATA%/BigStudio/diagnostics.log`

When reporting a visualization issue, include your Windows version,
hardware configuration and relevant diagnostic information.
Review the diagnostic log before sharing it.

## Running from Source

Python 3.14 is the current development environment.

Clone the repository:

```bash
git clone https://github.com/DrDaher/BigStudio.git
cd BigStudio
```

Create and activate a virtual environment, install the dependencies
and launch the application:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 main.py
```

## Building the Application

With the virtual environment activated, execute:

```bash
python3 setup.py py2app
python3 optimize_bundle.py
```

The generated standalone application will be available in the `dist`
directory.

## Development Status

Version 0.2.0 — Beta

BigStudio is under active development.

The current release introduces expanded W3D visualization capabilities,
including skeleton assignment, rigid and skinned mesh animation playback,
and improved resource assignment workflows.

### Current Limitations

- Compressed W3D animation decoding is not currently supported.
- W3D visualization is limited to supported model and animation structures.
- Intel-based Mac compatibility has not been tested.
- Mixed text-file line endings may be normalized when saving.

Always retain backups of original archives and game assets before
performing modifications.

## Support Development

BigStudio is an independently developed project.

If you find BigStudio useful and would like to support its continued
development, maintenance and future improvements, voluntary contributions
are greatly appreciated.

Donations are entirely optional and do not affect access to BigStudio
or its features.

<p align="center">
  <a href="DONATE.md">
    <img src="https://img.shields.io/badge/Support_Development-Whish_Money-FF0054?style=for-the-badge&logo=heart&logoColor=white" alt="Support Development">
  </a>
</p>

## Credits and Acknowledgements

BigStudio draws inspiration from established archive management and
game asset visualization utilities:

- W3D Viewer
- FinalBIG
- XCC Mixer

The MiG aircraft model featured in the manual texture assignment
screenshot (`assign-texture.png`) is the property of the Operation
Firestorm mod development team.

Special acknowledgement and thanks to the Operation Firestorm team
for their work.

All credit for the featured model and its associated assets belongs
to their respective creators.

Special thanks to the Command & Conquer modding community for its
continued dedication to preserving and expanding the game.

## License

BigStudio's original source code is released under the
[MIT License](LICENSE).

Third-party dependencies retain their respective licenses.
Additional licensing information is provided in the `licenses` directory.

## Disclaimer

BigStudio is an independent, unofficial archive and asset management
utility. It is not affiliated with or endorsed by Electronic Arts or
the developers of the aforementioned utilities and modifications.

All third-party trademarks, models, textures and game assets remain
the property of their respective owners.

Third-party game and mod assets are featured in screenshots for
demonstration purposes only. No original game or mod asset files are
distributed with this project.

---

<p align="center">
  DrDaher — Artis Ingenium
  <br>
  Copyright © 2026
</p>

## Windows v0.2.2 build status

The integrated Windows candidate adds dual-panel filesystem operations, startup and editor preferences, and shader-aware W3D rendering. Native Windows build and physical-device validation are required before publication. See WINDOWS-README.txt and WINDOWS-RELEASE-NOTES.md.

Third-party technologies, trademarks, assets and formats remain subject to their respective rights and terms. BigStudio is provided as-is without warranty under MIT; users are responsible for applicable terms.
