# r/Onyx_Boox

**Post type:** Image gallery (`main-window.png`, `saved-reading-data.png`, `book-highlights.png`), link in body.
**Flair:** Software / App (whatever the sub has)

**Title:** `I got sick of NeoReader highlights being trapped on the device, so I wrote a Calibre plugin that pulls them out (and syncs reading positions back)`

---

NeoReader keeps your highlights, notes, bookmarks and reading position in its own database, and the only official way out is Onyx cloud. I wanted them in Calibre, with my books, where I own them.

**NeoMatrix** is a free Calibre plugin. Plug the BOOX in over USB, hit Sync:

- highlights, typed notes and bookmarks land in Calibre, matched to the right book
- reading positions go both ways, farthest one wins. Finish a chapter on the BOOX, Calibre's viewer opens there, and vice versa
- EPUB gets exact positions; PDF/CBZ/CBR get page progress
- handwriting is archived next to the book so it isn't lost (not converted, just kept safe)
- it won't guess. If a position can't be mapped exactly it tells you and leaves it alone, and it backs up before changing anything on the device

Needs ADB + USB debugging. Tested on a Go Color 7 Gen II (firmware 4.2 and 4.3.1). If you have a Note Air / Palma / Tab Ultra and want to try it, I'd love to hear whether it works.

GitHub (download is on the Releases page): https://github.com/hepkat23/NeoMatrix

Not affiliated with Onyx. GPL, no account, no telemetry.
