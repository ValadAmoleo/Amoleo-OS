# Amoleo · OS

> **Origins.** Amoleo · OS began as a fork of [slot. advance](https://github.com/FrankieT19/slot-advance) by [frankiet19](https://github.com/FrankieT19), and much of it remains their work. slot. advance is itself a port of [slot.](https://github.com/slot-cfw/slot) to the Game Boy Advance. Full credit is due to both projects.
>
> **The new name.** The project no longer aims to be a port of the slot. front end. It is now developing independently across several flash cartridges, and has been renamed to reflect that.
>
> **An experiment and a learning project.** This is a personal project of mine, built to experiment with ideas and to learn how these flash cartridges work. Features may be unfinished, change or be removed, and I make no commitment to support, fixes or future releases. I have no current plans to promote it. You are welcome to use and fork it, but for most users I recommend the upstream projects: [slot. advance](https://github.com/FrankieT19/slot-advance) (Omega DE and EverDrive GBA Pro), [Krikzz's official OS](https://krikzz.com) (EverDrive GB X7 and GBA Mini / X5) and [sd2snes+](https://sd2snes.ludufre.com) (FX Pak Pro).
>
> **The original EZ-FLASH Omega is no longer supported.** This is solely because no unit is available for testing. The Omega Definitive Edition is still supported, but not its newer DE B / EZODE-B revision. For the original Omega, use [slot. advance](https://github.com/FrankieT19/slot-advance/releases).

## Which cartridge do you have?

This is the main Amoleo · OS page. The code for each console is in its own repository:

| Repository | Cartridges |
| --- | --- |
| [Amoleo-OS-GBA](https://github.com/ValadAmoleo/Amoleo-OS-GBA) | Omega Definitive Edition, EverDrive GBA Pro, EverDrive GBA Mini / X5 |
| [Amoleo-OS-GB](https://github.com/ValadAmoleo/Amoleo-OS-GB) | EverDrive GB X7 |
| [Amoleo-OS-SNES](https://github.com/ValadAmoleo/Amoleo-OS-SNES) | FX Pak Pro (only just started) |

The art converters, the web patcher and what the menus share are here.

Menus for the original Omega Definitive Edition, EverDrive GBA Pro, EverDrive GBA Mini / X5 and EverDrive GB X7 flash cartridges.

**This is not a complete installation** for the GBA cartridges: install the official slot. advance v1.4 release first, then copy this project's file over it (see [Install](#install)). Back up your SD card and saves first.

## Features

| Feature | Omega DE | GBA Pro | GBA Mini / X5 | GB X7 (GB) | GB X7 (GBC) |
| --- | :-- | :-- | :-- | :-- | :-- |
| **The shelf** | | | | | |
| Game Boy Advance games | ✅ \*1 | ✅ \*1 | ✅ \*1 | ❌ | ❌ |
| Game Boy and Game Boy Color games | ✅ \*1 | ✅ \*1 | ✅ \*1 | ✅ | ✅ |
| Cartridge carousel with label artwork and cartridge colours | ✅ \*2 | ✅ \*2 | ✅ \*2 | ✅ | ✅ |
| Special cartridges in their own shapes, such as rumble games and Drill Dozer | ✅ | ✅ | ✅ | ✅ | ✅ |
| Cartridge insert animation and sound | ✅ \*1 | ✅ \*1 | ✅ \*1 | ✅ | ✅ |
| Eject animation when returning from a game | ✅ \*1 | ✅ \*1 | ✅ \*1 | ✅ | ✅ |
| A shelf for each folder of games | ✅ | ✅ | ✅ | ✅ | ✅ |
| Other versions of a game kept with it, each with its own cartridge | ✅ | ✅ | ✅ | ✅ | ✅ |
| The cartridge splits apart to show its versions | ✅ | ✅ | ✅ | ✅ | ✅ |
| Jump to the previous or next letter | ✅ \*2 | ✅ \*2 | ✅ \*2 | ❌ | ❌ |
| Jump to a letter from a list of those with games | ✅ | ✅ | ✅ | ✅ | ✅ |
| Change system from the shelf | ✅ \*2 | ✅ \*2 | ✅ \*2 | ✅ | ✅ |
| Favourites, with their own menu | ✅ \*2 | ✅ \*2 | ✅ \*2 | ✅ | ✅ |
| A star on each favourite | ✅ | ✅ | ✅ | ✅ | ✅ |
| Region flags from tag files | ✅ | ✅ | ✅ | ✅ | ✅ |
| Cartridge feature symbols from tag files | ✅ | ✅ | ✅ | ✅ | ✅ |
| Source icons (3DS, Wii U, Switch, Steam, Evercade and others) | ✅ | ✅ | ✅ | ✅ | ✅ |
| Remembers the last shelf | ✅ \*1 | ✅ \*1 | ✅ \*1 | ✅ | ✅ |
| Choice of start shelf | ✅ | ✅ | ✅ | ✅ | ✅ |
| Optional game titles, two fonts | ✅ \*1 | ✅ \*1 | ✅ \*1 | ✅ | ✅ |
| Long titles scroll | ✅ | ✅ | ✅ | ✅ | ✅ |
| Title and version on the loading screen | ✅ \*2 | ✅ \*2 | ✅ \*2 | ✅ | ✅ |
| Loading spinner | ✅ | ✅ | ✅ | ✅ | ✅ |
| Clock and player name in the footer | ✅ \*1 | ✅ \*1 | ✅ \*1 | ✅ | ✅ |
| **Game options and playing** | | | | | |
| View box art: the retail box in 3D, with zoom | ✅ | ✅ | ✅ | ✅ | ✅ |
| Read manual: the instruction booklet, with zoom | ✅ | ✅ | ✅ | ✅ | ✅ |
| About this game: year, publisher, genre, players and a description | ✅ | ✅ | ✅ | ✅ | ✅ |
| Screenshots in About this game: up to three for each game | ✅ | ✅ | ✅ | ✅ | ✅ |
| Per-game in-game features (Default, Yes or No) | ✅ \*5 | ✅ \*5 | ✅ | ✅ \*6 | ✅ \*6 |
| Per-game save type | ✅ \*2 | ✅ \*2 | ❌ | ❌ | ❌ |
| Put in NOR for Mode B | ✅ | ❌ | ❌ | ❌ | ❌ |
| The cartridge's own game loader and save handling | ✅ \*1 | ✅ \*1 | ✅ \*1 | ✅ | ✅ |
| In-game menu and in-game reset, both rebindable | ✅ \*1 | ✅ \*1 | ✅ \*4 | ✅ \*3 | ✅ \*3 |
| **Settings and appearance** | | | | | |
| Wood and Custom themes, with Theme Studio | ✅ \*1 | ✅ \*1 | ✅ \*1 | ❌ | ❌ |
| Time of day theme | ✅ | ✅ | ✅ | ✅ | ✅ |
| Dark and Light themes | ✅ \*1 | ✅ \*1 | ✅ \*1 | ✅ | ✅ |
| Amber, Blue and Pink themes | ❌ | ❌ | ❌ | ❌ | ✅ |
| Console drawn at the foot of the shelf | ✅ \*2 | ✅ \*2 | ✅ \*2 | ✅ | ✅ |
| Realistic or simple cartridges | ✅ \*1 | ✅ \*1 | ✅ \*1 | ❌ | ❌ |
| Animation, carousel wrap and sounds can be turned off | ✅ \*1 | ✅ \*1 | ✅ \*1 | ✅ | ✅ |
| Help and About | ✅ \*2 | ✅ \*2 | ✅ \*2 | ✅ | ✅ |
| Save states and sleep patch settings | ✅ \*1 | ❌ | ❌ | ❌ | ❌ |
| Clock set from Settings | ✅ \*1 | ❌ | ✅ \*1 | ❌ | ❌ |
| Menu option to open the original flash cart menu | ❌ | ✅ \*1 | ✅ \*1 | ✅ | ✅ |
| $`\color{gray}\textsf{\footnotesize *1: from slot. advance, unchanged.}`$<br>$`\color{gray}\textsf{\footnotesize *2: from slot. advance, with changes.}`$<br>$`\color{gray}\textsf{\footnotesize *3: the EverDrive's own in-game menu, with save states.}`$<br>$`\color{gray}\textsf{\footnotesize *4: Resume and Return to shelf, no save states.}`$<br>$`\color{gray}\textsf{\footnotesize *5: in GB and GBC games it covers the reset only: their menu is the emulator's own.}`$<br>$`\color{gray}\textsf{\footnotesize *6: the EverDrive's own in-game menu. Default follows its Sys button setting.}`$ | | | | | |

## Screenshots

| Feature | Omega DE<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | GBA Pro and GBA Mini / X5<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | GB X7 (GB)<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; | GB X7 (GBC)<br>&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; |
| --- | :-: | :-: | :-: | :-: |
| **Shelf** | <img src="docs/screenshots/de-plain.png" width="320" alt="Shelf"> | <img src="docs/screenshots/pro-shelf.png" width="320" alt="Shelf"> | <img src="docs/screenshots/x7-original.png" width="320" alt="Shelf"> | <img src="docs/screenshots/x7-gbc.png" width="320" alt="Shelf"> |
| **Special cartridges** | <img src="docs/screenshots/de-special.png" width="320" alt="Special cartridges"> | <img src="docs/screenshots/pro-special.png" width="320" alt="Special cartridges"> | <img src="docs/screenshots/x7-original-special.png" width="320" alt="Special cartridges"> | <img src="docs/screenshots/x7-special.png" width="320" alt="Special cartridges"> |
| **Feature symbols** | <img src="docs/screenshots/de-shelf.png" width="320" alt="Feature symbols"> | <img src="docs/screenshots/pro-symbols.png" width="320" alt="Feature symbols"> | <img src="docs/screenshots/x7-original-symbols.png" width="320" alt="Feature symbols"> | <img src="docs/screenshots/x7-symbols.png" width="320" alt="Feature symbols"> |
| **List of letters** | <img src="docs/screenshots/de-letters.png" width="320" alt="List of letters"> | <img src="docs/screenshots/pro-letters.png" width="320" alt="List of letters"> | <img src="docs/screenshots/x7-original-letters.png" width="320" alt="List of letters"> | <img src="docs/screenshots/x7-letters.png" width="320" alt="List of letters"> |
| **Favourites** | <img src="docs/screenshots/de-favourites.png" width="320" alt="Favourites"> | <img src="docs/screenshots/pro-favourites.png" width="320" alt="Favourites"> | <img src="docs/screenshots/x7-original-favourites.png" width="320" alt="Favourites"> | <img src="docs/screenshots/x7-favourites.png" width="320" alt="Favourites"> |
| **Versions of a game** | <img src="docs/screenshots/de-versions.png" width="320" alt="Versions of a game"> | <img src="docs/screenshots/pro-versions.png" width="320" alt="Versions of a game"> | <img src="docs/screenshots/x7-original-version.png" width="320" alt="Versions of a game"> | <img src="docs/screenshots/x7-version.png" width="320" alt="Versions of a game"> |
| **Game options** | <img src="docs/screenshots/de-options.png" width="320" alt="Game options"> | <img src="docs/screenshots/pro-options.png" width="320" alt="Game options"> | <img src="docs/screenshots/x7-original-options.png" width="320" alt="Game options"> | <img src="docs/screenshots/x7-options.png" width="320" alt="Game options"> |
| **Box art** | <img src="docs/screenshots/de-box.png" width="320" alt="Box art"> | <img src="docs/screenshots/de-box.png" width="320" alt="Box art"> | <img src="docs/screenshots/x7-original-box.png" width="320" alt="Box art"> | <img src="docs/screenshots/x7-box-3d.png" width="320" alt="Box art"> |
| **Manual** | <img src="docs/screenshots/manual-page.png" width="320" alt="Manual"> | <img src="docs/screenshots/manual-page.png" width="320" alt="Manual"> | <img src="docs/screenshots/x7-original-manual-page.png" width="320" alt="Manual"> | <img src="docs/screenshots/x7-manual-page.png" width="320" alt="Manual"> |
| **Manual, zoomed in** | <img src="docs/screenshots/manual-zoom.png" width="320" alt="Manual, zoomed in"> | <img src="docs/screenshots/manual-zoom.png" width="320" alt="Manual, zoomed in"> | <img src="docs/screenshots/x7-original-manual-zoom.png" width="320" alt="Manual, zoomed in"> | <img src="docs/screenshots/x7-manual-zoom.png" width="320" alt="Manual, zoomed in"> |
| **About this game** | <img src="docs/screenshots/about-game.png" width="320" alt="About this game"> | <img src="docs/screenshots/about-game.png" width="320" alt="About this game"> | <img src="docs/screenshots/x7-original-about-game.png" width="320" alt="About this game"> | <img src="docs/screenshots/x7-about-game.png" width="320" alt="About this game"> |

The GB X7 pictures are from a simulator, in the Dark theme on Game Boy Color and Light on the original.

## Install

Back up the SD card first. Then follow the section for your cartridge.

| Cartridge | Section |
| --- | --- |
| EZ-FLASH Omega Definitive Edition | [Omega DE](#omega-de) |
| EverDrive GBA Pro | [GBA Pro](#everdrive-gba-pro) |
| EverDrive GBA Mini / X5 | [GBA Mini / X5](#everdrive-gba-mini--x5) |
| EverDrive GB X7 | [GB X7](#everdrive-gb-x7) |

For the GB X7 and GBA Mini / X5, use the [web patcher](https://valadamoleo.github.io/Amoleo-OS/). For the Omega DE and GBA Pro, the [released files](https://github.com/ValadAmoleo/Amoleo-OS-GBA/releases/tag/v1.4-fork.1) are older than box art, manuals and other recent changes: [build from source](#building-from-source) to get them.

### Omega DE

1. Download the [slot. advance v1.4 Omega DE ZIP](https://github.com/FrankieT19/slot-advance/releases/download/v1.4/slot-advance-v1.4-omega-de.zip).
2. Copy the contents of its `SD_CARD` folder to the top level of the card.
3. Replace `ezkernelnew.bin` with the one from this project.
4. Hold **R** while turning on the GBA, and follow the instructions.

### EverDrive GBA Pro

1. Download the [slot. advance v1.4 EverDrive Pro ZIP](https://github.com/FrankieT19/slot-advance/releases/download/v1.4/slot-advance-v1.4-everdrive-pro.zip).
2. Copy the contents of its `SD_CARD` folder to the top level of the card, adding to the existing `edgba` folder.
3. In the original EverDrive file browser, select `slot-advance-pro.efu` and choose **Install Firmware**.
4. Copy this project's `FRONTEND.BIN` over `SLOTADV/FRONTEND.BIN`.

### EverDrive GBA Mini / X5

The [web patcher](https://valadamoleo.github.io/Amoleo-OS/) patches your own copy of the stock menu in your browser; your file is not uploaded. It needs the menu with SHA-256 `c6a8494d7c13e9fef4f96a09958d27eec1a63ccdef836e6e09b9399af30b8b39`.

1. Copy `GBASYS/GBAOS.GBA` from the card to somewhere safe.
2. Open the [web patcher](https://valadamoleo.github.io/Amoleo-OS/), choose that copy and download the ZIP.
3. Unzip it, and copy the `GBASYS` folder to the top level of the card, adding to what is there and replacing `GBAOS.GBA`.

Hold **B** at start-up for the stock menu. To uninstall, restore your copy of `GBAOS.GBA`.

To build it yourself instead, with [the source and devkitPro](#building-from-source), run `python tools/build_x5.py C:/devkitPro path/to/GBAOS.GBA` in [Amoleo-OS-GBA](https://github.com/ValadAmoleo/Amoleo-OS-GBA), then copy `work/x5/FRONTEND.BIN` to `GBASYS/SLOT/FRONTEND.BIN` and `work/x5/GBAOS.GBA` over `GBASYS/GBAOS.GBA`.

### EverDrive GB X7

The [web patcher](https://valadamoleo.github.io/Amoleo-OS/) patches your own copy of Krikzz's menu in your browser; your file is not uploaded. It needs OS v1.06, with SHA-256 `c61824768584b01f7fabe290eccc5dd9e10d78c49cc948a9addba1fb86204635`.

1. Copy `GBCSYS/GBCOS.BIN` from the card to somewhere safe.
2. Open the [web patcher](https://valadamoleo.github.io/Amoleo-OS/), choose that copy and download the ZIP.
3. Unzip it, and copy the `GBCSYS` and `SYSTEM` folders to the top level of the card, adding to what is there and replacing `GBCOS.BIN`. They also add `AMOLEOOS.BIN`, which holds the **Start** menu and the list of letters, and `TURNCODE.BIN`, which turns boxes smoothly. The three go together: when updating, copy them all.

To uninstall, restore your copy of `GBCOS.BIN`, and delete `AMOLEOOS.BIN` from `GBCSYS` and `TURNCODE.BIN` from `SYSTEM/SLOT/BOXES/X7`.

To build it yourself instead, make a working folder outside the repository, copy the stock `GBCOS.BIN` to `out/GBCOS.BIN` inside it, run `python path/to/Amoleo-OS-GB/tools/x7-menu/patch_screen.py` from that folder, and copy `out/GBCOS-screen.BIN` over `GBCSYS/GBCOS.BIN`, `out/AMOLEOOS.BIN` into `GBCSYS` and `out/TURNCODE.BIN` into `SYSTEM/SLOT/BOXES/X7`.

### Building from source

Needs Python 3.10 or newer and, for the GBA cartridges, devkitPro's `gba-dev` toolchain. Clone the console's repository with `--recursive`, which brings this one in as `hub/`:

```sh
git clone --recursive https://github.com/ValadAmoleo/Amoleo-OS-GBA.git
cd Amoleo-OS-GBA
python tools/build.py --target omega-de --devkitpro C:/devkitPro
python tools/build_everdrive.py --firmware path/to/edgba-pro-fw-v26.1026.efu --output-dir work/pro-release
```

The Omega DE file is `release/omega-de/ezkernelnew.bin`. The Pro file is `work/pro-release/SD_CARD/SLOTADV/FRONTEND.BIN`; its firmware input is in the upstream ZIP's `RESTORE` folder. See the [build instructions](https://github.com/ValadAmoleo/Amoleo-OS-GBA/blob/main/docs/BUILD.md). For the GB X7, see [Amoleo-OS-GB](https://github.com/ValadAmoleo/Amoleo-OS-GB).

The converter commands below are run from this repository.

## Game Organisation

Amoleo · OS uses its own layout: games are grouped by system, then shelf, then game, then version. It is the same on every cartridge.

```
Games/
  GBA/                                 <- system (GBA, GB or GBC)
    Backups/                           <- shelf
      Drill Dozer/                     <- game
        Drill Dozer.gba                <- the original
        [Europe].txt                   <- region flag
        [Rumble Support].txt           <- feature symbol
        English Translation/           <- version
          Drill Dozer [English Translation].gba
```

- **Shelves:** any folder of games inside a system folder, up to 16 per system. A shelf shows up to 512 games on the GBA cartridges and **300 on the GB X7**, which leaves out the rest, so split a bigger set into several shelves. Other versions of a game don't count. Typical shelves separate backups, alternates and demos.
- **Games:** a folder holding a file of the same name. The GB X7 needs the folder; the GBA menus also accept a loose file.
- **Versions:** sub-folders of a game, up to 15 besides the original, shown by folder name. Keep file names unique within a system, as saves and artwork are matched by name.
- **Tags:** names and small marker files set each cartridge's flag, symbols and source icon. See [tags](docs/TAGS.md).
- **Special cartridges:** games that came on a cartridge of another shape or colour get it by themselves: Drill Dozer, WarioWare: Twisted!, Yoshi Topsy-Turvy, Boktai, Game Boy Color rumble games such as Perfect Dark, and the yellow Donkey Kong Land games. Use a scan of the cartridge's own label, which is often wide and thin. If your art was made earlier, convert those games again; on the GBA cartridges, install the new menu first. See [special cartridges](docs/SPECIAL_CARTS.md).

## Cartridge Art

The label and colour of each cartridge on the shelf. Add your games to the card first.

### Omega DE

1. Open [slot. Cart Studio](https://studio.slot-cfw.fyi/) and select the card.
2. Choose labels and cartridge colours, then click **Write to card**.

### EverDrive GBA Pro and GBA Mini / X5

1. Open [slot. Cart Studio](https://studio.slot-cfw.fyi/) and select the card.
2. Choose labels and cartridge colours, then click **Write to card**.
3. Run **Label Converter.exe** from the slot. advance ZIP, select the card and click **Convert labels and shells**.

### EverDrive GB X7

1. In [slot. Cart Studio](https://studio.slot-cfw.fyi/), choose the labels and save the `Labels` folder.
2. Convert them, then copy `SYSTEM` from the output folder to the card:

```powershell
python tools/convert_labels.py --target x7 --input D:/Labels --roms E:/ --output D:/x7-art
```

This also makes the region flags, source icons and feature symbols from your [tags](docs/TAGS.md). To add them to artwork converted before, or after changing a tag:

```powershell
python tools/x7_icons.py --art E:/ --roms E:/Games
```

For a Super Game Boy, artwork converted before it was supported needs its colours made once:

```powershell
python tools/x7_sgb.py --art E:/
```

Artwork is matched by file name, so convert a renamed game again.

## Box Art

The retail box shown under **View box art**, on every cartridge. The option appears only for games that have a box file on the card. No box scans are included. Add your games to the card first.

### Omega DE, GBA Pro and GBA Mini / X5

```powershell
python tools/make_box_art.py --card E:/ --cache D:/boxcache
```

### EverDrive GB X7

1. Put your own flat images of the box in a folder, named `front`, `back`, `left`, `right`, `top` and `bottom`. Only the front is required; any side you leave out is plain grey.
2. Convert them, then copy `SYSTEM` from the output folder to the card:

```powershell
python tools/make_x7_box.py --faces D:/scans/game --title "Game" --roms E:/Games --output D:/x7-box
```

Box files made before 23 December 2026 have no tilt, and no 3D box on an original Game Boy: convert them again. Artwork is matched by file name, so convert a renamed game again too. See [box art](docs/BOX_ART.md) for scan sources and options.

## Manuals

The booklet shown under **Read manual**, on every cartridge. The option appears only for games that have a manual file on the card. No manuals are included. Put each booklet's pages in a folder, named in reading order (`01.jpg`, `02.jpg` and so on).

### Omega DE, GBA Pro and GBA Mini / X5

Two-page scans are split automatically. Run:

```powershell
python tools/make_manual.py --card E:/ --pages D:/scans/manual --only "Game"
```

**Read manual** then appears in the game's options.

### EverDrive GB X7

1. Save one picture per page.
2. Convert them, then copy `SYSTEM` from the output folder to the card:

```powershell
python tools/make_x7_manual.py --pages D:/scans/manual --title "Game" --roms E:/Games --output D:/x7-manual
```

**Read manual** then appears in the game's **Select** menu. See [manuals](docs/MANUALS.md).

## About this game

Year, publisher, genre, players, a short description and up to three screenshots. None are included; this downloads them for the games on your card:

```powershell
python tools/make_about.py --card E:/ --cache D:/aboutcache
```

For the GB X7, add `--target x7`. **About this game** then appears in the game's options, or its **Select** menu on the GB X7. See [about this game](docs/ABOUT_GAMES.md) for writing your own.

## Controls

The Omega DE, GBA Pro and GBA Mini / X5 menus have **built-in help**: open **Settings → Help** for every button, symbol and setting.

### GBA cartridges

| Button | Action |
| --- | --- |
| Left / Right | Choose a game |
| L / R | Previous or next letter; hold to change system |
| Select + L / R | Change system |
| Up / Down | Change shelf, going on into the next system after the last |
| A | Play, or open a game's versions |
| B | Back; hold for a second for the list of letters |
| Select | Game options; hold for a second to add or remove a favourite, or go to Favourites |
| Start | Settings |
| Start + Select, in a game | In-game menu |
| Hold Select, in a game | Return to the shelf |

In-game shortcuts can be changed under **In-game hotkeys** (Omega DE, GBA Pro and GBA Mini / X5), which also turns **In-game reset** on or off. **In-game features** in Settings says whether games get them at all, and each game's **Game options** can say **Default**, **Yes** or **No** for itself. On the GBA Mini / X5 the menu has **Resume** and **Return to shelf**. A game that sets up its interrupts in an unusual way may not respond.

The **list of letters** slides in from the left with the letters that shelf has games for (**#** is numbers and symbols). **A** goes to the first game with that letter, and **B** closes the list.

In the box and manual viewers, the D-pad moves, **R** or **A** zooms in, **L** zooms out and **B** goes back. In a manual, **A** also zooms back out.

### GB X7

| Button | Action |
| --- | --- |
| Left / Right | Choose a game |
| Up / Down | Change shelf, going on into the next system after the last |
| A | Play, or open a game's versions |
| B | Back, inside a game; hold for a second on a shelf for the list of letters |
| Select | Launch menu, favourite, box art, manual and about the game; hold for a second to add or remove a favourite, or go to Favourites |
| Select + Start | Line colours off and on (Game Boy Color); a small magenta square in the top right corner shows they are off |
| Start | Settings, favourites, help and the EverDrive's settings |

The **list of letters** works as on the GBA cartridges.

In the box viewer, **Left** and **Right** turn the box (smoothly on a Game Boy Color, for as long as you hold them), and **Up** and **Down** tilt it. Switching between the two goes back to the front or back first, then moves one step. **A** at any angle shows the most visible side as a full picture, and **A** again zooms in, on any side that has a picture, and the D-pad moves around. Box art made before 24 December 2026 zooms only on the front and back, until it is converted again. **B** goes back a step.

In the manual viewer, Left and Right turn pages, **A** zooms in and **B** closes it. While zoomed in, the D-pad moves around the page, **Select** with Left or Right turns it, and **A** or **B** shows the whole page again.

## Settings and Themes

### GBA cartridges

- **Appearance:** Dark, Light, Time of day, Wood or a custom theme, and the console drawn under the shelf.
- **Custom backgrounds:** run **Theme Studio.exe** from the slot. advance ZIP, choose an image and save it to the card, then set **Theme** to **Custom**.
- **Start shelf:** press **A** on the setting to pin the current shelf.
- **Set date and time**, Omega DE and GBA Mini / X5: the cartridge's own clock.
- **Footer name:** put up to 10 characters on the first line of `USERNAME.TXT` at the top of the card.
- **Put in NOR (Mode B)**, Omega DE only: choose it in a game's options, switch off when told and move the switch to B. Afterwards, return to A and start the menu once to save progress to the card.

### GB X7

Press **Start** on a shelf. The menu is laid out like the GBA one: **Up** and **Down** choose, **A** or **Right** changes a setting, **Left** changes it back, and **B** saves and goes back. The bottom line says what each setting does, scrolling if it is long.

- **Appearance → Theme:** Dark is white on black, and Light is black on white. Game Boy Color also has Amber, Blue, Pink and Original, the EverDrive's green. An original Game Boy also has Standard, the EverDrive's own greys. Time of day is Light from 07:00 and Dark from 19:00.
- **Appearance → Case** (Game Boy Color): the console at the foot of the shelf: a Game Boy Color in Grape, Berry, Kiwi, Dandelion or Teal, or an Analogue Pocket in black or white.
- **Appearance → Pocket** (original Game Boy): shows an Analogue Pocket at the foot of the shelf instead.
- **Appearance → Line colours** (Game Boy Color): many more colours in each cartridge label.
- **Animation, Wrap carousel, UI sounds, Show footer, Font, Show titles:** each is a choice of two.
- **Start shelf:** open on the last game, the first shelf or this one, the shelf you are on.
- **Show footer:** the time, and a name from `USERNAME.TXT` as above. The time changes when you move, not while you wait.
- **Color games** (original Game Boy and Super Game Boy): off at first, which hides the `Games/GBC` folder and any favourites in it. It also hides versions of a game that only a Game Boy Color can play; color hacks that still work on both stay. Keep Game Boy Color games that also run on an original Game Boy in `Games/GB`.
- **EverDrive settings:** the cartridge's own options: Cheats, Swap A/B, Hide GBCSYS (which also hides our art), Sys button and Pocket fix.
  - **Clock and tools** opens the EverDrive's main menu, for setting the clock, cheats, recently played games and diagnostics.
  - **Exit to stock OS** leaves Amoleo OS for Krikzz's own file browser until you power off.

Settings and favourites are kept on the card, in `GBCSYS`. There is room for 32 favourites.

## Moving between cartridges

`Games`, `SYSTEM/SLOT` and `USERNAME.TXT` copy straight between cards. Saves do not: each cartridge keeps its own folders and formats. See [moving games, artwork and saves](docs/MOVING_CARDS.md).

## Licence and trade marks

The source code in this repository is released under the terms set out in [LICENSE](LICENSE), with third-party components credited in [NOTICE.md](NOTICE.md).

"Amoleo" and "Amoleo OS" identify my own projects, published at [www.amoleo.com](https://www.amoleo.com). The licence grants rights to the code only; it grants no right to use these names, and all rights in them are reserved.

If you distribute a modified version, please:

- publish it under a different name that does not include "Amoleo";
- remove the Amoleo name from its menus and other user-facing material;
- make clear that it is not affiliated with or endorsed by me.

You may state factually that your version is "based on Amoleo · OS".

## Credits

slot. design by [Brandon Kowalski and contributors](https://github.com/slot-cfw/slot), with cartridge artwork by [Markus](https://github.com/MarkusMaribu). GBA port and DS Style by [frankiet19](https://github.com/FrankieT19), built on the EZ-FLASH kernels and SimpleLight.

The EverDrive port uses Krikzz's native loader and in-game menu, with hardware research informed by [EverFront](https://github.com/nelynes/everfront). GB/GBC use a modified [Satoru](https://github.com/Excalica/Satoru) build on Pro and Jagoomba on Omega. The optional Chunky font is [Unscii](https://github.com/viznut/unscii) by viznut.

The GB X7 version is a set of patches to [Krikzz's](https://krikzz.com) stock EverDrive GB menu. The SNES version is a fork of [sd2snes+](https://github.com/ludufre/sd2snes) by [Luan Freitas](https://github.com/ludufre) and contributors, built on the [sd2snes firmware](https://github.com/mrehkopf/sd2snes) by [Maximilian Rehkopf](https://github.com/mrehkopf).

[Build instructions](https://github.com/ValadAmoleo/Amoleo-OS-GBA/blob/main/docs/BUILD.md) · [Cartridge comparison](https://github.com/ValadAmoleo/Amoleo-OS-GBA/blob/main/docs/CARTRIDGE_PARITY.md) · [Licence](LICENSE) · [Notices](NOTICE.md)
