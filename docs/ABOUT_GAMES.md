# About this game

A row in a game's options, shown only for games that have the file: the year, publisher, developer, genre, how many can play and how, and a short description. **Left** and **Right** turn the pages; **B** closes it.

## Making the files

    python tools/make_about.py --card E:/ --cache D:/aboutcache                  # GBA cartridges
    python tools/make_about.py --card E:/ --cache D:/aboutcache --target x7      # EverDrive GB X7

| Option | What it does |
| --- | --- |
| `--cache` | Where the databases are kept. The first run downloads about 110 MB |
| `--text` | A folder of your own files, which win over the databases |
| `--only "Game"` | Just that game. Can be given again |
| `--output` | Write to another folder, to copy to the card yourself |
| `--length` | The longest description, in letters. 600 unless you say otherwise |

At the end it lists the games it knows nothing about, and those it had to guess or leave out because the title fits more than one.

Facts and descriptions come from the [LaunchBox Games Database](https://gamesdb.launchbox-app.com/), and how Game Boy games are played together from Wikipedia's [list of multiplayer Game Boy games](https://en.wikipedia.org/wiki/List_of_multiplayer_Game_Boy_games) (CC BY-SA 4.0). They are downloaded for your own card. None of it is part of this repository.

## Players

**Players** is how many can play. **Multiplayer** is how, where that is known:

| Words | Meaning |
| --- | --- |
| Link cable | A Game Boy each. From the list, or a `[Link Cable Supported].txt` [tag](TAGS.md) |
| Sharing one Game Boy | Turns, or one pad between two |
| Four Player Adapter for up to 4 | Nintendo's adapter for the original Game Boy |
| Super Game Boy for up to 4 | Only four on a Super Game Boy |

Neither source says which Game Boy Advance games need only one cartridge between you, and Game Boy Color games are not in the list. Say so in a file of your own.

## Your own files

Name them after the game, without its tags, such as `Tetris.txt`. Every line is optional, and what you leave out still comes from the databases:

    Title: Tetris
    Year: 1989
    Publisher: Nintendo
    Developer: Bullet-Proof Software
    Genre: Puzzle
    Players: 1-2
    Co-op: Yes
    Multiplayer: Link cable, a cartridge each

    The description, after an empty line.

**Title** is the game to look up, for a name on the card that the database does not have.

## Where they go

| Cartridge | File |
| --- | --- |
| GBA cartridges | `SYSTEM/SLOT/ABOUT/<GBA\|GB\|GBC>/<game>.txt` |
| GB X7 | `SYSTEM/SLOT/MANUALS/X7/<hash>/GAMEINFO.TXT` |

The GBA menus wrap the text themselves, so a file can be edited on the card (4,000 letters at most). The GB X7's is laid out when it is made: 512 bytes for each page, with how many pages there are, then lines of 20 letters, the title first, and a 0. Edit your own files and make it again.

The fonts have plain letters only, so accents are dropped.
