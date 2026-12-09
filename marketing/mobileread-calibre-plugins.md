# MobileRead: Calibre → Plugins

**Thread title:** `[GUI Plugin] NeoMatrix – BOOX NeoReader reading positions, highlights and notes into Calibre`

**Attach:** `NeoMatrix_v1.6.1.zip` (from the GitHub release) and `docs/main-window.png`, `docs/saved-reading-data.png`.

---

**NeoMatrix** brings what you did in BOOX NeoReader back into your Calibre library, and sends verified reading positions back to the BOOX. Over USB, no cloud account.

**What it does**
- Reads NeoReader's reading positions, highlights, typed notes and bookmarks over ADB and matches the books to your Calibre library.
- Farthest *verified* position wins, both directions. It never guesses a position from a percentage: if a place can't be mapped safely it says so and leaves things alone.
- EPUB: exact text positions, highlights, notes, bookmarks.
- PDF, CBZ, CBR: physical page progress, both directions.
- Keeps the raw BOOX data (including handwriting) as archive files next to each book, with a viewer (**More → Saved reading data**).
- Every position change on the device makes a recovery backup first. Normal Sync never deletes books or records.

**Requirements**
- Calibre 7 or newer
- Android Platform Tools (`adb`) and USB debugging on the BOOX
- Tested: BOOX Go Color 7 Gen II, Android 13, firmware 4.2 and 4.3.1, Calibre on macOS. Other models should work; reports wanted.

**Install**
Preferences → Plugins → Load plugin from file → the attached ZIP → restart Calibre. Then **NeoMatrix → Sync** with the BOOX plugged in and unlocked.

**Limits**
Handwriting is preserved and viewable, not converted into Calibre annotations. Comic page ordering needs plain numbered page names. Full list in the README.

**Source, issues, changelog:** https://github.com/hepkat23/NeoMatrix
Licence: GPL-3.0. Not affiliated with Onyx or calibre.

**Version history**
- 1.6.1 – Window text explains both sync buttons
- 1.6.0 – Reading places sync with a KOSync server (farthest wins, asks first)
- 1.5.0 – Highlight sync with KOReader (preview)
- Earlier: see README.txt in the ZIP

Bug reports: please include **More → Sync details** output, your BOOX model and firmware.
