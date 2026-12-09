# MobileRead: E-Book Software → KOReader

**Thread title:** `[Plugin] Tank – explain a selected passage in the context of the book (API / local LLM / Android app)`

---

**tank.koplugin** adds **Ask Tank** to the selection menu. It sends the selection, ~600 characters around it and the chapter title to an AI, which explains it in the context of the book without spoilers past your page. One conversation per book, kept in the sidecar, so follow-ups remember what you asked before.

**Answer sources** (search menu → Tank):
- OpenAI-compatible APIs: OpenRouter, Gemini, Anthropic, OpenAI, DeepSeek, Mistral, Hugging Face, or your own server
- local model over Wi-Fi: LM Studio or Ollama, free and private
- Android only: the Tank companion app, which can also use the ChatGPT/Claude website with a normal account

**Install:** unzip `tank.koplugin.zip` into `koreader/plugins/` (Kobo: `.adds/koreader/plugins/`), restart KOReader fully.

**Tested:** Bigme HiBreak Pro, KOReader v2026.07. Kobo/Kindle/PocketBook should work in API/local mode; please report.

**Limits:** surrounding-text context is EPUB only; other formats send just the selection.

Source and releases: https://github.com/hepkat23/Tank (GPL-3.0)
