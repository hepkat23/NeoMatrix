# r/Calibre

**Post type:** Image (`saved-reading-data.png`), link in body.

**Title:** `New plugin: NeoMatrix – BOOX NeoReader highlights, notes and reading positions into Calibre over USB`

---

Calibre's BOOX support stops at copying books across. **NeoMatrix** handles the reading data:

- pulls NeoReader highlights, notes and bookmarks into Calibre, per book
- syncs reading positions both ways with Calibre's viewer (farthest verified position wins; nothing is guessed from percentages)
- EPUB exact positions; PDF/CBZ/CBR page progress
- stores the raw BOOX data next to each book as archive files, with a browser for it, so a cloud mishap or factory reset doesn't wipe your notes

Calibre 7+, ADB, USB debugging on the BOOX. Install from the ZIP on the releases page (Preferences → Plugins → Load plugin from file); it'll be in the built-in plugin list once the MobileRead thread is indexed.

https://github.com/hepkat23/NeoMatrix

Feedback welcome, especially from other BOOX models and Windows/Linux users. I've only tested on macOS.
