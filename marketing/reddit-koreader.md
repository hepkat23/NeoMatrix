# r/koreader

**Post type:** Image (`answer.png` from the Tank repo), link in body.

**Title:** `Made a plugin: select a passage, "Ask Tank", get it explained in the context of the book you're reading`

---

Reading Ligotti and Cioran at 2am does things to a person, so I built **Tank**.

It adds **Ask Tank** to KOReader's selection menu. It sends your selection, the surrounding text and the chapter to an AI and asks for a short, spoiler-free explanation *in context*. One chat per book, so you can ask follow-ups and it remembers.

Bring your own brain:
- free local model on your computer over Wi-Fi (LM Studio / Ollama), nothing leaves your house
- any API key (OpenRouter, Gemini free tier, Claude, OpenAI, DeepSeek…)
- on Android, the Tank app can use the ChatGPT or Claude website with your normal login, no API key

Kobo/Kindle/PocketBook: the plugin answers by itself through an API or local model. (Untested on those, reports welcome.)

https://github.com/hepkat23/Tank (grab `tank.koplugin.zip` from Releases, unzip into `plugins/`, restart)

Free, GPL, no telemetry.
