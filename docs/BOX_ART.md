# View box art

An optional row in a game's **B** menu that shows its retail box as an object you
can turn. It appears only for games that have a box file. Omega Definitive
Edition only so far.

- **Left/Right** turn the box and **Up/Down** tilt it, all the way round; **B**
  goes back to the menu.
- **R** zooms in (up to 2.5 times) and **L** out. Zoomed in, the D-pad moves
  around the picture; hold **A** to turn and tilt.
- **L and R together** go back to the opening view.
- **A**, or zooming on past the limit with **R**, opens the face nearest you flat
  and large, small print and all. The D-pad scrolls; **B** or **L** returns.
- While it moves the box is drawn at half resolution, and sharp once it stops.
- Versions of a game share the cart's box.

## Making the art

The scans are not part of this repository. `tools/make_box_art.py` downloads
them for your own card (needs Python, Pillow and curl):

    python tools/make_box_art.py --card E:/ --cache D:/boxcache --dry
    python tools/make_box_art.py --card E:/ --cache D:/boxcache

They come from the [LaunchBox Games Database](https://gamesdb.launchbox-app.com/)
through the [launchbox-covers](https://github.com/Denarmo/launchbox-covers)
index. Files go to `SYSTEM/SLOT/BOXES/<GBA|GB|GBC>/<game>.box`, about 100 KB each,
with a `.big` file beside it of up to 650 KB for the close-ups.

## Your own scans

For sides the database lacks, or has poorly, cut faces from your own scans into a
folder as `front`, `back`, `left`, `right`, `top` or `bottom` (`.png` or `.jpg`). Each one
you supply replaces that face; the rest still come from the database:

    python tools/make_box_art.py --card E:/ --cache D:/boxcache --faces D:/scans/game --only "Game"

`left` is the side you see on turning the box Right; `top` is as read with the
front toward you.

## Limits

- A game is matched by its exact title, without `[tags]`. No guessing: where the
  database names a game differently, list it in a JSON file for `--aliases`.
- The database holds **one spine** per region, shown on the left. The other
  side, the top and the bottom are plain panels unless you supply scans.
- The region follows the ROM's game code where possible; a face missing in that
  region is taken from another release of the same game.
- The front and back may be the database's "reconstructed" or fan-made image
  where it has no scan: the index does not say which.
- Faces are up to 192 texels tall (all the memory there is room for), so the
  smallest print on the back still cannot be read.
- ScreenScraper was considered as a second source. Its API needs developer
  credentials, and nothing is implemented for it.
