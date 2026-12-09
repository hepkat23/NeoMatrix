# KOReader GitHub → Discussions → Show and tell

**Title:** `Tank: "Ask Tank" in the selection menu, explains a passage in the context of the book (API, local model, or Android app)`

**Attach:** `docs/answer.png` from the Tank repo.

---

I made a plugin, **tank.koplugin**, that adds **Ask Tank** to the text-selection menu.

Select a word or passage and it sends the selection plus about 600 characters around it and the chapter title to an AI, with a prompt to explain it in context and avoid spoilers past the current page. Each book keeps one conversation in its sidecar, so follow-up questions have the earlier ones as context.

Where answers come from (search menu → Tank):
- any OpenAI-compatible API (OpenRouter, Gemini, Anthropic, OpenAI, DeepSeek, Mistral, Hugging Face…)
- a local model over Wi-Fi (LM Studio, Ollama): free and private
- on Android, the companion Tank app, which can also use the ChatGPT/Claude website with a normal account

Tested on a Bigme HiBreak Pro (Android) with v2026.07. It should run on Kobo/Kindle/PocketBook in API or local mode, but I haven't had one to test on. If someone tries it I'd love a report.

Install: unzip `tank.koplugin.zip` from https://github.com/hepkat23/Tank/releases into `plugins/`, restart KOReader.

GPL-3.0. Feedback on the plugin code is welcome too; it's my first KOReader plugin and I'd like it to behave like a good citizen.
