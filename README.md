# NeoMatrix

<img src="docs/neomatrix.jpg" alt="NeoMatrix" width="320">

A Calibre plugin for bringing BOOX NeoReader reading data into your library,
and sending verified reading positions back over USB.

<p align="center"><img src="docs/main-window.png" width="90%" alt="NeoMatrix window in Calibre: Sync over USB, or Sync with readers over Wi-Fi"></p>

<p>
  <img src="docs/saved-reading-data.png" width="49%" alt="Saved reading data: progress, highlights, bookmarks and handwriting per book, kept in Calibre">
  <img src="docs/book-highlights.png" width="49%" alt="One book's BOOX highlights with chapter and page, stored in Calibre">
</p>

## Download and install

Download the latest **NeoMatrix_v*.zip** from the [releases page](https://github.com/hepkat23/NeoMatrix/releases/latest).
In Calibre, choose **Preferences → Plugins → Load plugin from file**, select
that ZIP, then restart Calibre. The GitHub source-code ZIP is not the installer.

You need Calibre 7 or newer and Android Platform Tools (ADB). Enable USB
debugging on BOOX and approve your computer on the device. No paid service,
cloud account or additional Calibre plugin is required.

## Sync

1. Save and close the books on both readers.
2. Connect and unlock BOOX, then open **NeoMatrix → Sync** in Calibre.
3. Review any proposed positions before sending them to BOOX.
4. Reopen and close a pushed book in NeoReader to load its new position.
   Until you do, that book is skipped and named in Sync details; the rest of
   your library still syncs.

The farther **verified** position wins, regardless of timestamps. If a book's
position cannot be mapped safely, NeoMatrix keeps existing positions and tells
you why. It does not guess progress from a percentage.

- EPUB: verified text positions, supported highlights, typed notes and bookmarks.
- PDF, CBZ and CBR: verified physical-page progress in both directions, using
  the same format in Calibre and BOOX. Printed PDF page labels may differ.
- Original BOOX data is archived locally; handwriting has preservation and
  viewing support, not full editable conversion into Calibre annotations.
- Device position changes and explicit cleanup operations create recovery backups.
  Normal Sync does not delete book records or ebook files.

## Sync with readers (Wi-Fi) — preview

For highlights and reading places with KOReader and NeoReader, without a cable.
It needs the Trinity reader app on your devices (not public yet), a KOSync
server for reading places (the one KOReader's Progress sync uses), and the
Trinity folder shared with Syncthing at `~/Trinity` on this computer.

1. Close the books in Calibre's viewer.
2. Open **NeoMatrix → Sync with readers (Wi-Fi)**.
3. First time only: enter the KOSync server, username and password. Only the
   password's md5 hash is saved, as KOSync itself sends. Change it later in
   **More → Reading-place sync login**.
4. Highlights and notes sync both ways straight away. Deleting one in Calibre or
   on a reader removes it everywhere.
5. Reading places: NeoMatrix lists what would move (farthest place wins) and
   changes nothing until you say Yes.

Books are matched by file name, then by highlighted text. Positions are exact
(checked against each highlight's text); a highlight that can't be placed in
your copy of the book is listed, not guessed. EPUB only.

## Public preview: compatibility limits

Hardware tests used a BOOX Go Color 7 Gen II running Android 13 and Calibre on
macOS. Checked again after BOOX firmware 4.3.1 (November 2026, NeoReader 39334):
NeoReader's database layout, positions, annotations and handwriting files were
unchanged and writes still work. Other firmware and documents can use different position conventions;
unverified cases are reported rather than treated as supported.

Comic ordering currently requires the inspected NeoReader provider build and
unambiguous numeric page names in one folder. PDF pages omitted by Calibre's
viewer conversion cannot themselves be mapped. Some EPUB spatial positions
within the same section remain incomparable. Different formats or changed
reading content are not interchangeable.

Handwriting collection may require BOOX's Android backup prompt. If fresh
handwriting metadata cannot be collected, only validated preserved data is used.
Onyx cloud syncing is separate; this plugin does not manage or replace it.
The CrossPoint/X3 workflow remains EPUB-only.

Keep an independent backup of your library and device data. Automatic recovery
backups do not cover every possible firmware behaviour or cloud conflict.

## Licence and independence

Original NeoMatrix code is **GPL-3.0-only**, without warranty; see
[LICENSE.txt](LICENSE.txt) and [NOTICE.txt](NOTICE.txt).
Bundled pypdf keeps its BSD-3-Clause licence; see
[THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt).

NeoMatrix is an independent project, not affiliated with or endorsed by
Onyx/BOOX, calibre, OpenAI or CrossPoint. It ships no proprietary BOOX software,
books, credentials or device backups. The licence is not a promise of immunity
from legal claims.

See [README.txt](README.txt) for technical details and the full change history.

## Recent changes

- **1.6.4:** NeoMatrix has its own toolbar icon.
- **1.6.3:** books at 98% or more on both sides count as finished: no more
  nudging over the last page.
- **1.6.2:** Sync with readers (Wi-Fi) compares reading places in under a minute
  instead of half an hour.
- **1.6.1:** the window explains both Sync buttons. Checked on Calibre 9.20.
- **1.6.0:** **Sync with readers (Wi-Fi)** now also syncs reading places with your
  KOSync server, farthest place wins, exact positions. You confirm the list first.
- **1.5.0:** **Sync highlights (Wi-Fi)** — two-way highlights and notes with
  KOReader and NeoReader through the Trinity reader app's
  shared Syncthing folder (`~/Trinity`). No USB. Exact positions, checked
  against each quote; deletes carry over.
- **1.4.19:** start a book elsewhere (e.g. KOReader), open it once on BOOX, and
  Sync can send your position even though BOOX is still on the cover and the
  book has no BOOX highlights. Verified on the Go Color 7 Gen II only.
- **1.4.18:** BOOX cleanup backups save to Documents/NeoMatrix backups with a
  dated name, fixing "Read-only file system" errors on macOS.
- **1.4.17:** books already at the same position say "Already at the same
  position" instead of claiming the farthest Calibre position was retained.
- **1.4.16:** no more match prompts for files that aren't books (TXT reading
  lists, notes, exports). "Leave unmatched" is remembered, including BOOX's
  duplicate copies, and the dialog only lists books in the same format.
- **1.4.15:** the NeoMatrix window shows the real installed version (it was
  stuck saying 1.4.13).
- **1.4.14:** one pushed book you haven't reopened yet no longer stops the whole
  Sync. It's skipped and named in Sync details; everything else syncs.
- **1.4.13:** verified EPUB section order is compared before offsets inside a
  section, so a spatial cover position no longer blocks a later section.
