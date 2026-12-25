# Web patcher

A static page that adds Amoleo OS to the user's own copy of the stock menu
(GB X7 and GBA Mini / X5), published with GitHub Pages from this repo's
`gh-pages` branch. Each cartridge's repo makes its own patch bundle.

To publish a new version:

1. Commit and push the sources in all three repos.
2. In Amoleo-OS-GB: `python tools/x7-menu/make_bundle.py --stock path/to/stock/GBCOS.BIN`
3. In Amoleo-OS-GBA: `python tools/build_x5.py <devkitPro>`, then `python tools/make_bundle.py`
4. Here: `python tools/build_patcher.py <GB>/work/x7-bundle.zip <GBA>/work/x5-bundle.zip --publish`

Without `--publish` it only builds `work/patcher-site/`. Check it with
`node tests/test_patcher.mjs path/to/stock/GBCOS.BIN`, or serve it with
`python -m http.server -d work/patcher-site`.
