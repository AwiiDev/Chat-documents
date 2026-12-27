---
title: Chat with Documents — AwiiDev
emoji: 💬
colorFrom: red
colorTo: gray
sdk: gradio
sdk_version: 6.34.0
app_file: app.py
pinned: false
license: other
short_description: Ask questions to your PDF and Word files. Free.
---

# Chat with Documents — AwiiDev

Ask questions to your PDFs, Word files and text files, in French or Arabic.
The tool finds the passages that answer, then an AI model writes a short answer
**based only on your documents**, citing the file and the page.

![Conversation](screenshots/01-chat.webp)

## What it does

- Reads **PDF** (text), **Word .docx** and **.txt / .md** files.
- Splits documents **article by article** ("1.", "Article", "المادة"…), then ranks
  the passages with a **BM25** search tuned for French and Arabic.
- Puts back in the right order the text of **Arabic PDFs** that is extracted reversed.
- Sends the 4 best passages to the model, which answers in the language of the question and cites `[1]`, `[2]`…
- **With no AI connected**, it shows the closest passages directly (search mode).
- If the AI service does not respond, it also shows the passages it found.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python app.py                   # then open http://127.0.0.1:7860
```

## Settings (environment variables)

| Variable | Purpose | Default |
|---|---|---|
| `AWIIDEV_LLM_KEY` (or `GROQ_API_KEY`) | API key for the model | none → search mode |
| `AWIIDEV_LLM_BASE` | URL of an OpenAI-compatible API | `https://api.groq.com/openai/v1` |
| `AWIIDEV_LLM_MODEL` | model name | `openai/gpt-oss-120b` (Apache 2.0) |

Example (PowerShell):

```powershell
$env:AWIIDEV_LLM_KEY = "your-key"
python app.py
```

A local OpenAI-compatible server works too: put its address in `AWIIDEV_LLM_BASE`
(a `127.0.0.1` or `localhost` address needs no key).

Never write the key in the code or in a file pushed to GitHub.

## Screenshots

| Home | Mobile (Arabic) |
|---|---|
| ![Home](screenshots/03-accueil.webp) | ![Mobile](screenshots/04-mobile.webp) |

The screenshots show search mode (no AI) on fictitious documents. The interface is in French and Arabic, following your browser language.

## 100% free, not for resale

You can use it freely, for personal or professional purposes.
You may not resell it, or offer it as a paid product under another name. See [LICENSE.md](LICENSE.md).

## Licences

Open-source components: pdfplumber, pdfminer.six (MIT), pypdfium2 (BSD-3 / Apache 2.0),
HTTPX (BSD-3), Gradio (Apache 2.0). Full texts in [LICENSES](LICENSES/).

## Contact

[awiidev.site](https://awiidev.site) · [Facebook](https://facebook.com/awiidev) · [GitHub](https://github.com/AwiiDev) · WhatsApp +213 660 90 51 35
