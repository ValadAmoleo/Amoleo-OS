# EverDrive GB X7 menu patch

A slot.-style screen patched into Krikzz's stock menu (`GBCSYS/GBCOS.BIN`, OS v1.06).
Only our scripts live here. **Never commit Krikzz's binary or a patched copy of it.**

Run from a folder outside the repo that holds the stock file as `out/GBCOS.BIN`
(SHA-256 `c61824768584b01f7fabe290eccc5dd9e10d78c49cc948a9addba1fb86204635`);
`<x7>` is this folder:

    python <x7>/patch_screen.py                          # writes out/GBCOS-screen.BIN
    python <x7>/check_screen.py [file.ART "Rom.gbc"]     # offline check, OS calls faked
    python <x7>/emulate.py [stock|patched]               # real OS code on a fake card
    python <x7>/sm83.py out/GBCOS.BIN > out/gbcos.asm    # disassemble
    python <x7>/annotate.py 08000 b81d                   # browser overlay, OS calls named

Cartridge art comes from the same converter as the GBA menu:

    python tools/convert_labels.py --target x7 --input <Labels> --roms <card> --output <staging>

It writes `GBCSYS/A/<digit>/<hash>.ART` (also one for a game folder named like its ROM);
copy `GBCSYS/A` to the card. The hash is of the
ROM's file name, so a renamed ROM needs converting again. Art needs a Game Boy Color
(or later); an original Game Boy shows the name instead.

To install the menu, copy the result over `GBCSYS/GBCOS.BIN` after backing the original
up. To undo, copy the original back.

## Layout of the stock file
- File 0000-7FFF is ROM at 0000-7FFF. From 0x8000 on: 8 KB overlays that each run at A000.
- Overlays call home code through a jump table at 0200 (entry `n` is the word at `0200+n`):
  00 fill, 22 print line, 24 print, 38 set cursor, 3c set colour/attribute,
  4e get entry (32-bit id, name buffer), 1e wait for a button, 36 flush.
- File browser: overlay 0x8000. Draw routine A309, launch A9BA, long name A8B6.
  Selected index BC84, count BC8C, pointer to the 32-bit entry ids BC94.
- Button byte: bit 0 A, 1 B, 2 Select, 3 Start, 4 Right, 5 Left, 6 Up, 7 Down.

## Finding a file by name reuses the browser's list
The OS opens a path by loading each folder on it into the same entry list the browser
shows. `guard`/`unguard` in screen.asm park the list in VRAM while the art is opened
(without them, folders came up empty and A launched the wrong entry), and the art is
split into 16 small folders so each lookup is quick. `emulate.py` runs the real
browser and OS code against a fake card; use it after any change to the patch.

## Shelves and buttons
Up/Down move to the previous or next folder beside the current one, so inside
`Games/<system>/<tier>` they change shelf, and the top line names it. Left/Right step
one game (hold to repeat). The stock page up/down is gone: the shelf code sits where
it was.

On a shelf (`Games/<system>/<tier>`), **A** opens the launch menu for the ROM in the
game's folder, and closing it returns to the shelf. **Select** opens the folder, for
the other versions; anywhere else Select is still the main menu. B and Start are
unchanged.

## State
- Cartridge art and folder browsing work on a real X7 (22 Dec 2026).
- The art code sits in the blank 675 bytes at B95D-BBFF of the file browser overlay,
  about 60 bytes spare; the screen code has about 140 spare.
- Folder shelves work on a real X7 (22 Dec 2026).
- Not done: back of cartridge, box art, manuals.
