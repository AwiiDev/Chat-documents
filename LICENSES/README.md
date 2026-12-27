# Licences of the projects used

| Project | Role | Licence | File |
|---|---|---|---|
| [pdfplumber](https://github.com/jsvine/pdfplumber) — © 2015 Jeremy Singer-Vine | reading PDF text | MIT | `pdfplumber-MIT.txt` |
| [pdfminer.six](https://github.com/pdfminer/pdfminer.six) | PDF parsing | MIT | `pdfminer.six-MIT.txt` |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) / PDFium | PDF engine | BSD-3 / Apache 2.0 | `pypdfium2-BSD-3.txt`, `Apache-2.0.txt` |
| [HTTPX](https://github.com/encode/httpx) — © 2019 Encode OSS Ltd | calls to the model API | BSD-3 | `httpx-BSD-3.txt` |
| [Gradio](https://github.com/gradio-app/gradio) | web interface | Apache 2.0 | `Apache-2.0.txt` |

The language model is not shipped with the tool: it is called through an API and keeps its own licence.
Default model: `openai/gpt-oss-120b` (Apache 2.0).

These notices must stay with the tool. Document search (splitting by article, BM25 ranking,
French/Arabic normalisation), reordering the text of Arabic PDFs, reading Word files
and the interface are written by AwiiDev.
