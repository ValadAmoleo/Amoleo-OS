# slot. advance (fork)

> **This is a fork** of [FrankieT19/slot-advance](https://github.com/FrankieT19/slot-advance), based on v1.4, for the original Omega Definitive Edition, the EverDrive GBA Pro and the EverDrive GBA Mini / X5.
>
> **This fork is not a complete installation.** Install the official v1.4 release first, then copy this fork's file over it: see [Install](#install).
>
> The changes are covered by computer-based tests. The Omega DE and X5 builds have been run on real cartridges, though not every feature on each; the GBA Pro build **has not been tested on a real cartridge**. Back up your SD card and saves first.

## What this fork adds

- A shelf for each folder of games, changed with Up/Down.
- Other versions of a game (translations, hacks, other releases) kept with it: A splits the cartridge into one per version.
- L/R jumps to the next letter, Select + L/R changes system, a Select tap opens the game's options, and holding Select opens a favourites menu.
- Favourites on the Omega DE, as on the GBA Pro.
- "Put in NOR (Mode B)" in the B menu (Omega DE).
- Scrolling titles, and the title and version on the loading screen.
- A star on the cartridge of each favourite, and a region flag from the game folder's tag file (such as `[Europe].txt` or `[USA, Europe].txt`).
- Symbols for link cable, clock, rumble, motion and solar sensors, Game Boy Color, Advance and Game Boy Player features, from the same folder's tag files. **Help** explains them. A red cross means the game needs something this flash cartridge lacks (the motion and solar sensors on the Omega DE). An amber cross means it plays, but goes without (rumble on the GBA Pro).
- The shelf's name and a spinner while a shelf is read.
- A start shelf: choose which shelf opens at power on.
- A scrolling description of the highlighted setting, also listed in Help.
- The version split: A cuts the cartridge into one per version, each with its own label art, name and region flag.
- Icons for where a copy came from (3DS, Wii U, Switch, Steam, Evercade and more) in place of the name tag.
- **View box art** (Omega DE, GBA Pro, X5): the retail box in 3D, turned, tilted and zoomed, with flat close-ups of each side. See [box art](docs/BOX_ART.md).
- **Read manual** (Omega DE, GBA Pro, X5): the instruction booklet, whole page or zoomed. See [manuals](docs/MANUALS.md).
- An Appearance menu: a Time of day theme, and the console drawn at the foot of the shelf.
- A spinner on the start screen while the card is read.
- **EverDrive GBA Mini / X5** support: the same shelf in front of the stock menu.

No box scans or manuals are included: you make them for your own card with the tools in `tools/`.

The original EZ-FLASH Omega is untested with these changes: use the [upstream release](https://github.com/FrankieT19/slot-advance/releases) for it.

slot. advance is a port of [slot.](https://github.com/slot-cfw/slot) for the Game Boy Advance, using [DS Style](https://github.com/FrankieT19/omega-de-ds-style-kernel) as its underlying framework.

Cartridge carousels for GBA, GB and GBC, with label artwork, cartridge colours, and Dark, Light, Time of day, Wood and custom themes.

## Install

The newer DE B / EZODE-B is not supported. For the EverDrive GBA Mini / X5, see [its own steps](#everdrive-gba-mini--x5); the two steps below are for the Omega DE and GBA Pro.

### 1. Install the official v1.4 release

| Cartridge | Download (upstream, without this fork's changes) |
| --- | --- |
| Original Omega DE, Rev A / Rev B | [Omega DE ZIP](https://github.com/FrankieT19/slot-advance/releases/download/v1.4/slot-advance-v1.4-omega-de.zip) |
| EverDrive GBA Pro | [EverDrive Pro ZIP](https://github.com/FrankieT19/slot-advance/releases/download/v1.4/slot-advance-v1.4-everdrive-pro.zip) |

1. Extract the ZIP on your computer and back up your SD card and saves.
2. Copy everything inside the **`SD_CARD`** folder (not the folder itself) to the **top level of your SD card**. Keep your saves, `USERNAME.TXT` and, on the Pro, your existing `edgba` folder: add to it rather than replacing it.
3. Follow the steps for your cartridge in the ZIP's README. On the Omega DE, turn on the GBA while holding **R**. On the Pro, select **`slot-advance-pro.efu`** in the original EverDrive file browser and choose **Install Firmware**.

### 2. Copy this fork's file over it

The released files are older than box art, manuals and the other recent changes: for those, [build it yourself](#building-it-yourself-optional).

Download the file for your cartridge from [this fork's release](https://github.com/ValadAmoleo/slot-advance/releases/tag/v1.4-fork.1).

| Cartridge | Download | Put it here on the card |
| --- | --- | --- |
| Original Omega DE | `ezkernelnew.bin` | Top level, replacing the official one |
| EverDrive GBA Pro | `FRONTEND.BIN` | `SLOTADV/FRONTEND.BIN`, replacing the official one |

**Omega DE:** put the card back, turn on the GBA while holding **R** and follow the on-screen instructions.

**EverDrive GBA Pro:** this fork only changes the menu file, so install the official `slot-advance-pro.efu` from step 1 and leave it installed. There is nothing else to flash.

If you later copy the official release onto the card again, it overwrites this fork's file: repeat this step.

### Building it yourself (optional)

Install devkitPro's `gba-dev` toolchain and Python 3.10 or newer, then see the [build instructions](docs/BUILD.md).

```sh
git clone https://github.com/ValadAmoleo/slot-advance.git
cd slot-advance
python tools/build.py --target omega-de --devkitpro C:/devkitPro
```

That writes `release/omega-de/ezkernelnew.bin`. The Pro build also needs the official EverDrive firmware `edgba-pro-fw-v26.1026.efu`, which is in the upstream ZIP's `RESTORE` folder:

```powershell
python tools/build_everdrive.py --firmware path/to/edgba-pro-fw-v26.1026.efu --output-dir work/pro-release
```

The menu file is then `work/pro-release/SD_CARD/SLOTADV/FRONTEND.BIN`.

### EverDrive GBA Mini / X5

There is no download: you patch your own copy of the stock menu. Only the stock menu with SHA-256 `c6a8494d7c13e9fef4f96a09958d27eec1a63ccdef836e6e09b9399af30b8b39` is accepted.

1. Back up the card, above all the `GBASYS` folder. Copy `GBASYS/GBAOS.GBA` somewhere safe.
2. Install devkitPro as below, then run `python tools/build_x5.py C:/devkitPro path/to/your/GBAOS.GBA`.
3. Copy `work/x5/FRONTEND.BIN` to `GBASYS/SLOT/FRONTEND.BIN` on the card.
4. Copy `work/x5/GBAOS.GBA` over `GBASYS/GBAOS.GBA`.
5. Make the cartridge artwork as for the other cartridges (see [Artwork](#artwork)).

Hold **Select** while the cartridge starts to go to the stock menu instead; Settings also has **Exit to EverDrive menu**. To remove the fork, put your copy of `GBAOS.GBA` back.

On the X5 there are no per-game features, save type or NOR options, and no in-game menu shortcuts.

## Where to put games

```
Games/
  GBA/
    Backups/                          <- a shelf
      Advance Wars/                   <- a game
        Advance Wars.gba
      Drill Dozer/
        Drill Dozer.gba               <- A on the shelf plays this
        English Translation/          <- a version, offered when you press A
          Drill Dozer [English Translation].gba
  GB/
  GBC/
```

- Each folder directly inside `Games/GBA`, `Games/GB` or `Games/GBC` that holds games is a shelf. Up to 16 per system.
- Inside a shelf, a game can be a single file, or a folder holding a file of the same name.
- Sub-folders of a game's folder are its other versions, up to 16. The folder name is what the menu shows.
- Games left directly in `Games/GBA` and so on still work, as their own shelf.

## Artwork

Add your games to the card before using [slot. Cart Studio](https://studio.slot-cfw.fyi/). It finds label artwork and lets you choose cartridge colours.

### EverDrive GBA Pro

Use Cart Studio to get the labels, then use the included Windows converter to prepare them for slot. advance:

1. Connect your SD card to your computer and open [Cart Studio](https://studio.slot-cfw.fyi/).
2. Select the card's top-level folder in Cart Studio. Let it scan your games, then choose the labels and cartridge colours you want.
3. Click **Write to card** and wait for it to finish. Leave the card connected; you do not need to eject it when Cart Studio tells you to.
4. Open **Label Converter.exe** from the extracted slot. advance download. Click **Select SD card...** and select the same top-level folder.
5. Click **Convert labels and shells** and wait for the **Done** message. The converter creates the cartridge artwork in `SYSTEM/SLOT` on your card.
6. Safely eject the card, put it back into the EverDrive and turn on the GBA.

If Cart Studio downloads `labels.zip` instead of writing to the card, extract it and copy its **`Labels`** folder to the top level of the card before running Label Converter.

### EZ-FLASH Omega / Omega DE

1. Connect your SD card to your computer and open [Cart Studio](https://studio.slot-cfw.fyi/).
2. Select the card's top-level folder. Let it scan your games, then choose the labels and cartridge colours you want.
3. Click **Write to card** and wait for it to finish. Cart Studio recognises `ezkernel.bin` or `ezkernelnew.bin` on your card and automatically creates the artwork in `SYSTEM/SLOT`. You do not need Label Converter.
4. Safely eject the card, put it back into the EZ-FLASH and turn on the GBA.

If Cart Studio offers **Download for slot. advance** instead, download and extract the ZIP, then copy its contents to the top level of your card, adding the files to the existing folders.

**Converter fallback:** if Cart Studio only supplies ordinary labels, make sure its `Labels` folder is on your card. Open **Label Converter.exe**, click **Select SD card...**, select the card's top-level folder, then click **Convert labels and shells**. Wait for **Done** before safely ejecting the card. You do not need to eject it between using Cart Studio and running the converter.

Both cartridge families use the same converted artwork. To reuse it on another card, copy the whole `SYSTEM/SLOT` folder and keep the ROM filenames unchanged.

## Box art and manuals

Both appear in a game's options (tap **Select** on the shelf) when the card has a file for that game. They are made on your computer:

```powershell
python tools/make_box_art.py --card E:/ --cache D:/boxcache
```

```powershell
python tools/make_manual.py --card E:/ --pages D:/scans/manual --only "Game"
```

Both need Python with Pillow; the box art tool also needs curl. Add `--dry` to the first to see what it would match. See [box art](docs/BOX_ART.md) and [manuals](docs/MANUALS.md). What each cartridge has is listed in [versions](docs/VERSIONS.md).

The 3D box, its close-ups and the manual share their controls:

| Button | 3D box | Box close-up | Manual |
| --- | --- | --- | --- |
| D-pad | Turn and tilt; move when zoomed | Scroll | Whole page: Left / Right turn pages. Zoomed: scroll |
| R or A | Zoom in; on past the limit for the close-up | | Zoom in |
| L | Zoom out | Back to the box | Show the whole page |
| B | Zoom out fully, then leave | Back to the box | Show the whole page, then leave |
| Select + D-pad | Turn and tilt while zoomed | Next side of the box | Left / Right: turn the page while zoomed |
| L + R | Opening view | | |

## Appearance

**Settings → Appearance** sets the theme and the console drawn at the foot of the shelf.

- **Theme:** Dark, Light, Time of day (Light from 07:00 to 19:00 by the cartridge's clock, Dark otherwise), Wood or Custom. A custom theme keeps its own slot artwork.
- **GBA model and colour:** GBA, GBA SP, GBA Micro or Analogue Pocket. Software can't tell these apart, so you pick.
- **DS model and colour:** DS or DS Lite, used when the cartridge finds it is in a DS.
- **Game Boy Player:** turn it on yourself when you use one, and pick its colour.

The drawings are made by `tools/console_strips.py`.

## Custom backgrounds

The Windows **Theme Studio** is included in every download. Install slot. advance v1.4 first, then:

1. Open the extracted **THEME_STUDIO** folder and run **Theme Studio.exe**.
2. Click **Choose image** and select your background. Leave **Keep image proportions** on for a centred crop, or turn it off to stretch the whole image across the screen.
3. Choose a black, white or custom slot colour. Use the preview to check both cartridge styles and the Home and Settings screens.
4. Select your cartridge, click **Select SD card...** and choose the card's top-level folder. Click **Save to SD card** and wait for confirmation.
5. Safely eject the card and restart the GBA. Open Settings, then **Appearance**, and change **Theme** to **Custom**.

Theme Studio resizes the image and saves `SYSTEM/SLOT/THEME.BIN`. It does not install firmware. To change your background later, save a new theme and restart the GBA. The same theme file works on all three cartridges.

## Controls

| Button | Action |
| --- | --- |
| Left / Right | Choose a game; hold to scroll |
| L / R | Jump to the previous or next letter, when you let go |
| Hold L / R for 1 second | Change system, when you let go |
| Select + L / R | Change system, including Favourites |
| Select | Game options, when you let go |
| Hold Select for 1 second | Favourites menu: add or remove a favourite, or go to Favourites |
| Up / Down | Change folder shelf |
| A | Play. A game with other versions splits into one cartridge per version: Left / Right to choose, A or Down to play, Up or B to go back, Select for that version's options |
| B | Back. On the Favourites shelf, back to the system you came from |
| Start | Settings |

In Settings, press **Up / Down** to choose an item, **A** to open or change it, and **B** to return to the previous menu. The bottom row describes the highlighted item, in Settings and its sub-menus, and **Help** lists all the descriptions.

To open a particular shelf at power on, go to it, open Settings and press **A** on **Start shelf** so it shows **This shelf**. Press **A** again to return to **Last used**.

By default, **Start + Select** opens the in-game menu. Hold **Select for three seconds** to return to the shelf with the eject animation. To change the shortcuts, open Settings and choose **In-game hotkeys**. On the Omega DE, set **Boot mode** to **Addons** in Settings to use the GBA shortcuts; this is the default. On EverDrive Pro, the GBA shortcuts work in games supported by its original in-game menu.

### Tags in names

A `[tag]` in a game's name that says where the copy came from (3DS eShop, Wii U eShop, Switch, Steam, Evercade, itch.io or a compilation) is shown as an icon on the cartridge instead. In the version split, a version that differs only by region is called Original and flies its flag. Files and folders are never renamed.

### Game options

Select on the shelf opens the options for the original. For another version, press A to split the cartridge, choose it, then press Select. **Add to favourites** or **Remove favourite** is the last row, on every game.

- **In-game features** and **Save type** (GBA games): press **A** or **Left / Right** to change. Choices are saved separately for each version. **Default** follows your usual boot mode. **Off** uses Clean boot on the Omega DE or Safe boot on the Pro. Leave **Save type** on **Auto** unless a game needs a specific type.
- **Put in NOR (Mode B)** (Omega DE, GBA games): press **A** and confirm. This replaces whatever is in NOR. When the screen says it is ready, switch off and move the switch to B. Afterwards, move the switch back to A and start slot. advance once so the save is written back to the SD card.

### Favourites

Favourites is its own shelf, sorted by name, mixing GBA, GB and GBC. Each favourite has a star on its cartridge. On the Omega DE it also picks up favourites saved by the original DS Style menu.

GB/GBC borders are disabled by default. To hide the clock, open Settings and set **Show clock** to **Off**. To add your name to the footer, open `USERNAME.TXT` at the top level of the card in a text editor, enter your name on the first line and save the file. slot. advance displays up to 10 characters. Leave the file empty if you do not want a name.

**Omega DE:** use **Set date and time** and **Cartridge settings** for the clock and EZ-FLASH options. **EverDrive Pro:** use **EverDrive menu** for the clock and cartridge options. The original EverDrive menu is reached through Settings.

Settings also offers **Thin / Chunky** fonts and optional game titles.

## Moving between cartridges

`Games`, `SYSTEM/SLOT` and `USERNAME.TXT` can be copied between cards. Saves keep each cartridge's native folders and formats, so transferring progress is manual. See [moving games, artwork and saves](docs/MOVING_CARDS.md).

## Showcase and discussion

[Watch the v1.0 showcase](https://www.youtube.com/watch?v=XQxO3N3EVzI). Later versions add return-to-shelf ejection, rebindable in-game shortcuts and a clock toggle; v1.3 adds EverDrive Pro support.

[Discuss slot. advance on GBAtemp](https://gbatemp.net/threads/slot-advance-a-modern-frontend-for-the-game-boy-advance.686336/).

## Credits

slot. design by [Brandon Kowalski and contributors](https://github.com/slot-cfw/slot), with cartridge artwork by [Markus](https://github.com/MarkusMaribu). GBA port and DS Style by [frankiet19](https://github.com/FrankieT19), built on the EZ-FLASH kernels and SimpleLight.

The EverDrive port uses Krikzz's native loader and in-game menu, with hardware research informed by [EverFront](https://github.com/nelynes/everfront). GB/GBC use a modified [Satoru](https://github.com/Excalica/Satoru) build on Pro and Jagoomba on Omega. The optional Chunky font is [Unscii](https://github.com/viznut/unscii) by viznut.

[Build instructions](docs/BUILD.md) · [Cartridge comparison](docs/CARTRIDGE_PARITY.md) · [Licence](LICENSE) · [Notices](NOTICE.md)
