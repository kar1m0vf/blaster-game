# Third-party notices

- **CPython**, Python Software Foundation and contributors: [Python 3 license text](https://docs.python.org/3/license.html). The build copies its local CPython LICENSE file when present.
- **Pygame**, Pygame contributors: [project and corresponding source](https://github.com/pygame/pygame/tree/2.6.1), [LGPL source license](https://github.com/pygame/pygame/blob/2.6.1/docs/LGPL.txt). Used as separately distributed extension modules and libraries in the portable application, not statically linked into the game’s own code.
- **SDL and libraries**, SDL and contributors: [SDL source and zlib license](https://github.com/libsdl-org/SDL/blob/SDL2/LICENSE.txt), [SDL_mixer source and license](https://github.com/libsdl-org/SDL_mixer/blob/SDL2/LICENSE.txt), [SDL_image source and license](https://github.com/libsdl-org/SDL_image/blob/SDL2/LICENSE.txt), [SDL_ttf source and license](https://github.com/libsdl-org/SDL_ttf/blob/SDL2/LICENSE.txt). The exact Pygame wheel names/libs are listed by file in the distribution manifest.
- **PyInstaller** bootloader and supporting code, PyInstaller contributors: [license and bootloader exception](https://pyinstaller.org/en/stable/license.html). The bootstrap does not change the game’s own license.
- **Recorded instrument source:** VS Chamber Orchestra 2 Community Edition, as credited in [AUDIO-NOTES.md](AUDIO-NOTES.md); original recorded instruments are CC0 1.0. The original arrangement and game audio files are bundled, not the raw instrument libraries.
- **Riven Display** is the game’s original bundled display face; authoring notes are included under `third-party/RivenDisplay-NOTES.md`.

The `third-party` folder preserves metadata, notices and license files distributed with the installed wheels when provided. Game assets and author credits are addressed in COPYRIGHT, LICENSE and AUDIO-NOTES.md.
