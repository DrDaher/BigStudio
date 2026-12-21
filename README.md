<p align="center">
  <img src="resources/BigStudio-logo.png" width="450" alt="BigStudio Logo">
</p>

BigStudio is an all-in-one macOS modding utility designed for Command & Conquer: Generals and Zero Hour.

BigStudio brings together functionality traditionally provided by W3D Viewer, FinalBIG and XCC Mixer into a single, unified application, streamlining the modding workflow without the need to switch between multiple utilities.

Users can create, browse, edit and extract BIG archives, visualize W3D models, edit INI files, preview and convert DDS, PNG and TGA images, and play WAV and MP3 audio files directly within the application.

Developed by DrDaher — Artis Ingenium.

Screenshots

W3D Model Viewer

<p align="center">
  <img src="screenshots/w3d-preview.png" width="100%" alt="BigStudio W3D Preview">
</p>

The MiG model featured in this screenshot belongs to the Operation Firestorm mod development team. All credit goes to its respective creators. The model is shown for demonstration purposes only and is not distributed with BigStudio.

INI Editor

<p align="center">
  <img src="screenshots/ini-editor.png" width="100%" alt="BigStudio INI Editor">
</p>

Integrated INI editor with syntax highlighting, indentation guides and find-and-replace functionality.

Image Viewer and Converter

<p align="center">
  <img src="screenshots/image-converter.png" width="100%" alt="BigStudio Image Converter">
</p>

The DDS images featured in this screenshot belong to the C&C: ShockWave mod development team. All credit goes to their respective creators. The images are shown for demonstration purposes only and are not distributed as separate assets with BigStudio.

Features

BIG Archive Management

* Open, create, edit and save BIG archives.
* Add, replace, rename and delete files and folders.
* Extract individual files, folders or entire archives.
* Preserve directory structures during folder and archive extraction.
* Persistent extraction directory.
* Overwrite protection and unsaved changes detection.

File Browsing

* Two independent file browsers.
* Three resizable panels.
* Clickable breadcrumb navigation.
* Instant filename filtering in the secondary browser.
* Keyboard navigation.
* Direct browsing of BIG archive contents.
* File previews without prior extraction.

Text and INI Editing

* Integrated text editor.
* INI syntax highlighting.
* Support for INI, TXT, STR and XML files.
* Find and replace.
* Case-sensitive and whole-word search.
* Current-line highlighting and indentation guides.
* Line and column indicators.
* Encoding and consistent line-ending preservation.

Image Processing

* Integrated DDS, TGA and PNG image viewer.
* Bidirectional image conversion.
* DXT1, DXT3, DXT5 and uncompressed DDS formats.
* Optional mipmap generation.
* Transparency support.

W3D Model Preview

* Interactive OpenGL-based 3D rendering.
* Model rotation and zoom.
* Automatic local texture loading.
* Manual texture assignment.
* Texture filename listing.
* Individual object visibility controls.
* Static hierarchical model rendering.

Audio

* Integrated WAV and MP3 playback.
* Direct playback of supported audio files from BIG archives.
* No external audio player required.

Supported File Formats

Format	Functionality
BIG	Browse, create, edit and extract
W3D	Interactive 3D model preview
INI	Preview and edit with syntax highlighting
TXT	Preview and edit
STR	Preview and edit
XML	Preview and edit
DDS	Preview and convert
TGA	Preview and convert
PNG	Preview and convert
WAV	Audio playback
MP3	Audio playback

System Requirements

* macOS
* Apple Silicon (ARM64)

Intel-based Macs have not been tested.

Installation

The standalone macOS application will be available from the GitHub Releases section once published.

1. Download the macOS release.
2. Extract the ZIP archive.
3. Move BigStudio.app into your Applications folder.
4. Launch BigStudio.

The application is not currently notarized by Apple. macOS may require manual approval before launching.

Running from Source

Python 3.14 is the current development environment.

python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 main.py

Building the Application

python3 setup.py py2app
python3 optimize_bundle.py

The generated application will be available in the dist directory.

Development Status

Version 0.1.0 — Beta

BigStudio is under active development.

* W3D animation playback is not currently supported.
* W3D rendering is limited to supported static model structures.
* Intel-based Mac compatibility has not been tested.
* Mixed text-file line endings may be normalized when saving.

Game compatibility of modified BIG archives has not yet been fully validated. Always keep backups of original game files.

Credits and Acknowledgements

BigStudio draws inspiration from established Command & Conquer modding utilities:

* W3D Viewer
* FinalBIG
* XCC Mixer

Special acknowledgement to the following mod development teams for the assets featured in the demonstration screenshots:

* Operation Firestorm
* C&C: ShockWave

Special thanks to the Command & Conquer modding community for its continued dedication to preserving and expanding the game.

License

BigStudio’s original source code is released under the MIT License.

Third-party dependencies retain their respective licenses.

Disclaimer

BigStudio is an independent, unofficial modding utility. It is not affiliated with or endorsed by Electronic Arts or the developers of the aforementioned modding utilities and modifications.

All third-party trademarks, models, textures and game assets remain the property of their respective owners.

Third-party game and mod assets are featured in screenshots for demonstration purposes only. No original game or mod asset files are distributed with this project.

Author

DrDaher — Artis Ingenium

Copyright © 2026