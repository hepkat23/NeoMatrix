# MobileRead: E-Book Readers → Onyx Boox

**Thread title:** `Two free tools for BOOX readers: highlights/positions into Calibre, and an AI "explain this passage" dictionary`

---

Hi all. Two things I built for my Go Color 7 that might be useful to others here.

**NeoMatrix** (Calibre plugin): pulls NeoReader highlights, notes, bookmarks and reading positions into Calibre over USB, and sends positions back. Farthest verified position wins; it refuses to guess and backs up before writing to the device. Plugin thread with details: [link to your Calibre Plugins thread]. Source: https://github.com/hepkat23/NeoMatrix

**Tank** (Android app): set it as NeoReader's "other dictionary". Select a word or passage and it explains it in the context of the book and chapter you're in, no spoilers past your page. One running conversation per book, so follow-ups remember earlier questions. Works with the ChatGPT or Claude website on your normal account, any API key, or a free local model (LM Studio/Ollama) over Wi-Fi. https://github.com/hepkat23/Tank

Both are free, GPL, no accounts or telemetry. Tested on the Go Color 7 Gen II (firmware 4.2/4.3.1). Reports from other models very welcome.
