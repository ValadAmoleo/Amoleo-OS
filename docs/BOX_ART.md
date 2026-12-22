# View box art

An optional row in a game's **B** menu that shows its retail box as an object you
can turn. It appears only for games that have a box file. Omega Definitive
Edition only so far.

- **Left/Right** turn the box through 360 degrees; **B** goes back to the menu.
- **R** zooms in (up to 2.5 times) and **L** out. Zoomed in, the D-pad moves
  around the picture; hold **A** to turn with Left/Right.
- Versions of a game share the cart's box.

## Making the art

The scans are not part of this repository. `tools/make_box_art.py` downloads
them for your own card (needs Python, Pillow and curl):

    python tools/make_box_art.py --card E:/ --cache D:/boxcache --dry
    python tools/make_box_art.py --card E:/ --cache D:/boxcache

They come from the [LaunchBox Games Database](https://gamesdb.launchbox-app.com/)
through the [launchbox-covers](https://github.com/Denarmo/launchbox-covers)
index. Files go to `SYSTEM/SLOT/BOXES/<GBA|GB|GBC>/<game>.box`, about 80 KB each.

## Limits

- A game is matched by its exact title, without `[tags]`. No guessing.
- The database holds **one spine** per region, shown on the left and repeated,
  slightly greyed, on the right. A face with no scan at all is a plain panel.
- The region follows the ROM's game code where possible; a face missing in that
  region is taken from another release of the same game.
- The front and back may be the database's "reconstructed" or fan-made image
  where it has no scan: the index does not say which.
- Faces are up to 192 texels tall (all the memory there is room for), so the
  smallest print on the back still cannot be read.
- ScreenScraper was considered as a second source. Its API needs developer
  credentials, and nothing is implemented for it.
