"""AwiiDev · Chat avec vos documents — posez vos questions à vos PDF, Word et textes.

Recherche BM25 (écrite ici, sans dépendance) + un modèle de langage compatible OpenAI
(Groq par défaut, ou un serveur local compatible). Sans clé IA, l'outil montre les passages trouvés.

Variables d'environnement :
  AWIIDEV_LLM_KEY    clé de l'API (ou GROQ_API_KEY)
  AWIIDEV_LLM_BASE   adresse de l'API (défaut : https://api.groq.com/openai/v1 ; local : http://127.0.0.1:PORT/v1)
  AWIIDEV_LLM_MODEL  modèle (défaut : openai/gpt-oss-120b, licence Apache 2.0)
  AWIIDEV_EDITION    "complete" = pas de limite de démo
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import unicodedata
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE.parent / "kit"):
    if (p / "awiidev_kit.py").exists():
        sys.path.insert(0, str(p))
        break

import gradio as gr  # noqa: E402
import httpx  # noqa: E402
import pdfplumber  # noqa: E402

import awiidev_kit as kit  # noqa: E402

FULL = os.environ.get("AWIIDEV_EDITION", "").lower() == "complete"
LLM_KEY = os.environ.get("AWIIDEV_LLM_KEY") or os.environ.get("GROQ_API_KEY", "")
LLM_BASE = os.environ.get("AWIIDEV_LLM_BASE", "https://api.groq.com/openai/v1").rstrip("/")
LLM_MODEL = os.environ.get("AWIIDEV_LLM_MODEL", "openai/gpt-oss-120b")
LLM_ON = bool(LLM_KEY) or "127.0.0.1" in LLM_BASE or "localhost" in LLM_BASE

DEMO = {"docs": 2, "pages": 40, "questions": 10}
CHUNK, OVERLAP, TOP_K = 520, 90, 4

i18n = gr.I18n(
    fr={
        "files": "Vos documents (PDF, Word, TXT)", "status": "Documents chargés",
        "chat": "Conversation", "ask": "Votre question", "send": "Envoyer", "clear": "Nouvelle conversation",
        "ph": "Ex. Combien de jours de congé par an ?",
    },
    ar={
        "files": "مستنداتك (PDF، Word، TXT)", "status": "المستندات المحمّلة",
        "chat": "المحادثة", "ask": "سؤالك", "send": "إرسال", "clear": "محادثة جديدة",
        "ph": "مثال: كم يوم عطلة في السنة؟",
    },
)

# ---------------------------------------------------------------- lecture des documents

MIRROR = str.maketrans("()[]{}<>«»", ")(][}{><»«")
LTR_RUN = re.compile(r"[0-9A-Za-z\u00C0-\u024F][0-9A-Za-z\u00C0-\u024F.,:/%@_\-]*")


def fix_rtl(text: str) -> str:
    """Les PDF arabes donnent souvent les lettres dans l'ordre visuel et sous forme de présentation :
    on normalise (NFKC) puis on remet chaque ligne arabe dans l'ordre de lecture, chiffres et latin compris."""
    lines = []
    for line in unicodedata.normalize("NFKC", text).split("\n"):
        ar = len(re.findall(r"[\u0600-\u06FF]", line))
        latin = len(re.findall(r"[A-Za-z\u00C0-\u024F]", line))
        if ar and ar >= latin:
            line = LTR_RUN.sub(lambda m: m.group(0)[::-1], line[::-1]).translate(MIRROR)
        lines.append(line)
    return "\n".join(lines)


def needs_rtl_fix(text: str) -> bool:
    """Formes de présentation arabes (U+FB50–U+FEFF) = texte extrait dans l'ordre visuel."""
    return bool(re.search(r"[\uFB50-\uFDFF\uFE70-\uFEFF]", text))


def read_pdf(path: Path) -> list[tuple[str, str]]:
    out = []
    with pdfplumber.open(path) as pdf:
        for n, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            if needs_rtl_fix(text):
                text = fix_rtl(text)
            if text.strip():
                out.append((f"p. {n}", text))
    return out


def read_docx(path: Path) -> list[tuple[str, str]]:
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(path) as z:
        root = ElementTree.fromstring(z.read("word/document.xml"))
    paras = ["".join(t.text or "" for t in p.iter(f"{ns}t")) for p in root.iter(f"{ns}p")]
    paras = [p for p in paras if p.strip()]
    # Word n'a pas de pages fixes : on découpe en sections de ~25 paragraphes.
    return [(f"§ {i // 25 + 1}", "\n".join(paras[i:i + 25])) for i in range(0, len(paras), 25)]


def read_text(path: Path) -> list[tuple[str, str]]:
    raw = path.read_bytes()
    for enc in ("utf-8", "cp1256", "cp1252"):
        try:
            return [("", raw.decode(enc))]
        except UnicodeDecodeError:
            continue
    return [("", raw.decode("utf-8", "ignore"))]


READERS = {".pdf": read_pdf, ".docx": read_docx, ".txt": read_text, ".md": read_text}

# ---------------------------------------------------------------- recherche BM25

AR_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
STOP = set(
    "le la les un une des de du d l et ou en au aux a à est sont pour par sur dans avec ce cette ces que qui quoi "
    "quel quelle quels quelles se sa son ses leur leurs il elle ils elles on nous vous je tu y ne pas plus "
    "the of and to in is are for on with what how "
    "في من على إلى عن أن ما هل هو هي التي الذي مع كم".split()
)


def norm(text: str) -> list[str]:
    t = AR_DIACRITICS.sub("", text.lower())
    t = re.sub("[إأآا]", "ا", t).replace("ى", "ي").replace("ة", "ه")
    t = "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")
    words = re.findall(r"\w+", t)
    out = []
    for w in words:
        if w in STOP or len(w) < 2:
            continue
        if re.fullmatch(r"[a-z]+", w) and len(w) > 4:
            w = re.sub(r"(ements|ement|ations|ation|euses|euse|eurs|eur|s|x)$", "", w)
        elif w.startswith("ال") and len(w) > 4:
            w = w[2:]
        out.append(w)
    return out


HEADING = re.compile(r"^\s*(?:\d+\s*[.)-]\s|Article\b|Art\.\s|Chapitre\b|Section\b|Titre\b|المادة|الفصل|الباب)", re.I)


def split_sections(text: str) -> list[str]:
    """Découpe une page en sections (articles, points numérotés…).
    Un titre seul ou un bloc très court rejoint la section qui suit."""
    blocks, cur = [], []
    for line in text.splitlines():
        if HEADING.match(line) and cur:
            blocks.append("\n".join(cur))
            cur = []
        cur.append(line)
    if cur:
        blocks.append("\n".join(cur))
    out, carry = [], ""
    for b in blocks:
        b = (carry + "\n" + b).strip() if carry else b.strip()
        if len(b) < 80:
            carry = b
            continue
        out.append(b)
        carry = ""
    if carry:
        if out:
            out[-1] += "\n" + carry
        else:
            out.append(carry)
    return out


@dataclass
class Chunk:
    doc: str
    where: str
    text: str
    terms: Counter = field(default_factory=Counter)


@dataclass
class Index:
    chunks: list[Chunk] = field(default_factory=list)
    docs: dict[str, int] = field(default_factory=dict)  # nom -> pages
    df: Counter = field(default_factory=Counter)
    avg: float = 1.0
    asked: int = 0

    def add(self, name: str, parts: list[tuple[str, str]]):
        self.docs[name] = len(parts)
        for where, page_text in parts:
            for text in split_sections(page_text):
                self._add_text(name, where, text)
        self.df = Counter(t for c in self.chunks for t in c.terms)
        self.avg = sum(sum(c.terms.values()) for c in self.chunks) / max(1, len(self.chunks))

    def _add_text(self, name: str, where: str, text: str):
        text = re.sub(r"[ \t]+", " ", text).strip()
        start = 0
        while start < len(text):
            end = min(len(text), start + CHUNK)
            if end < len(text):
                cut = text.rfind("\n", start + CHUNK // 2, end)
                if cut == -1:
                    cut = text.rfind(". ", start + CHUNK // 2, end)
                end = cut + 1 if cut != -1 else end
            piece = text[start:end].strip()
            if piece:
                self.chunks.append(Chunk(name, where, piece, Counter(norm(piece))))
            if end >= len(text):
                break
            start = max(end - OVERLAP, start + 1)

    def search(self, query: str, k: int = TOP_K) -> list[Chunk]:
        q = norm(query)
        n = len(self.chunks)
        scored = []
        for c in self.chunks:
            dl = sum(c.terms.values()) or 1
            s = 0.0
            for t in q:
                f = c.terms.get(t, 0)
                if not f:
                    continue
                idf = math.log(1 + (n - self.df[t] + 0.5) / (self.df[t] + 0.5))
                s += idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * dl / self.avg))
            if s > 0:
                scored.append((s, c))
        scored.sort(key=lambda x: -x[0])
        return [c for _, c in scored[:k]]


# ---------------------------------------------------------------- réponse

SYSTEM = (
    "Tu es l'assistant documentaire d'AwiiDev. Tu réponds uniquement à partir des extraits fournis. "
    "Réponds dans la langue de la question (français ou arabe), de façon claire et courte. "
    "Après chaque information, cite sa source entre crochets, par exemple [1] ou [2]. "
    "Si la réponse n'est pas dans les extraits, dis-le simplement et propose de reformuler. "
    "N'invente jamais de chiffre, de date ou de règle."
)


def is_arabic(s: str) -> bool:
    return len(re.findall(r"[\u0600-\u06FF]", s)) > len(s) * 0.3


def sources_md(hits: list[Chunk], size: int = 240) -> str:
    lines = []
    for i, c in enumerate(hits, 1):
        snippet = re.sub(r"^[\s.,;:!?،)»\-]+", "", re.sub(r"\s+", " ", c.text))[:size]
        where = f" — {c.where}" if c.where else ""
        lines.append(f"**[{i}] {c.doc}{where}**  \n« {snippet}… »")
    return "\n\n".join(lines)


def stream_llm(messages):
    headers = {"Content-Type": "application/json"}
    if LLM_KEY:
        headers["Authorization"] = f"Bearer {LLM_KEY}"
    body = {"model": LLM_MODEL, "messages": messages, "temperature": 0.2, "stream": True, "max_tokens": 900}
    if LLM_MODEL.startswith("openai/gpt-oss"):
        body["reasoning_effort"] = "low"
    with httpx.stream("POST", f"{LLM_BASE}/chat/completions", headers=headers, json=body, timeout=60) as r:
        if r.status_code != 200:
            r.read()
            raise RuntimeError(f"API {r.status_code}")
        for line in r.iter_lines():
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                delta = json.loads(data)["choices"][0].get("delta", {}).get("content")
            except (KeyError, IndexError, json.JSONDecodeError):
                continue
            if delta:
                yield delta


def load(files, index: Index | None):
    index = Index()
    notes = []
    files = files or []
    if not FULL and len(files) > DEMO["docs"]:
        notes.append(f"Démo : les {DEMO['docs']} premiers documents seulement.")
        files = files[: DEMO["docs"]]
    pages = 0
    for f in files:
        path = Path(f if isinstance(f, str) else f.name)
        reader = READERS.get(path.suffix.lower())
        if not reader:
            notes.append(f"{path.name} : format non pris en charge.")
            continue
        try:
            parts = reader(path)
        except Exception:
            notes.append(f"{path.name} : fichier illisible.")
            continue
        if not FULL and pages + len(parts) > DEMO["pages"]:
            parts = parts[: max(0, DEMO["pages"] - pages)]
            notes.append(f"Démo : {DEMO['pages']} pages au total au maximum.")
        if not parts:
            notes.append(f"{path.name} : aucun texte lisible (document scanné ?).")
            continue
        pages += len(parts)
        index.add(path.name, parts)
    if index.docs:
        rows = "\n".join(f"- **{n}** · {p} page(s)" for n, p in index.docs.items())
        head = f"{len(index.docs)} document(s) prêt(s), {len(index.chunks)} passages indexés.\n\n{rows}"
    else:
        head = "Ajoutez un ou plusieurs documents pour commencer."
    return index, head + ("\n\n" + "\n\n".join(notes) if notes else "")


def answer(question, history, index: Index | None):
    history = history or []
    question = (question or "").strip()
    if not question:
        yield history, "", gr.update()
        return
    history = history + [{"role": "user", "content": question}]
    if not index or not index.chunks:
        history.append({"role": "assistant", "content": "Ajoutez d'abord un document à gauche, puis posez votre question."})
        yield history, "", gr.update()
        return
    if not FULL and index.asked >= DEMO["questions"]:
        history.append({"role": "assistant", "content": f"La démo est limitée à {DEMO['questions']} questions. Pour la version complète, écrivez-nous sur WhatsApp : +213 660 90 51 35."})
        yield history, "", gr.update()
        return
    index.asked += 1

    prev = next((m["content"] for m in reversed(history[:-1]) if m["role"] == "user"), "")
    hits = index.search(question) or index.search(f"{prev} {question}")
    if not hits:
        msg = ("لم أجد هذا في مستنداتك. جرّب صياغة أخرى." if is_arabic(question)
               else "Je n'ai pas trouvé cela dans vos documents. Essayez avec d'autres mots.")
        history.append({"role": "assistant", "content": msg})
        yield history, "", gr.update(value="")
        return
    src = sources_md(hits)

    if not LLM_ON:
        intro = ("وضع البحث (بدون ذكاء اصطناعي): هذه المقاطع الأقرب إلى سؤالك، الأول هو الأرجح." if is_arabic(question)
                 else "Mode recherche (sans IA) : voici les passages les plus proches de votre question, le premier est le plus probable.")
        history.append({"role": "assistant", "content": intro + "\n\n" + sources_md(hits[:3], 170)})
        yield history, "", gr.update(value="")
        return

    extracts = "\n\n".join(f"[{i}] ({c.doc}{', ' + c.where if c.where else ''})\n{c.text}" for i, c in enumerate(hits, 1))
    past = [m for m in history[:-1] if m["role"] in ("user", "assistant")][-4:]
    messages = [{"role": "system", "content": SYSTEM}, *past,
                {"role": "user", "content": f"Extraits :\n\n{extracts}\n\nQuestion : {question}"}]
    history.append({"role": "assistant", "content": ""})
    try:
        for delta in stream_llm(messages):
            history[-1]["content"] += delta
            yield history, "", gr.update(value=src)
    except Exception:
        history[-1]["content"] = ("Le service IA ne répond pas pour le moment. Voici les passages trouvés :\n\n" + src)
    yield history, "", gr.update(value=src)


# ---------------------------------------------------------------- interface

with gr.Blocks(title="Chat avec vos documents — AwiiDev") as demo:
    index_state = gr.State(None)
    gr.HTML(kit.header("Chat avec vos documents"), elem_classes="aw-html")
    gr.HTML(
        elem_classes="aw-html",
        value=kit.hero(
            "Outil IA",
            "Posez vos questions à vos documents.",
            "Règlement intérieur, contrats, catalogues, procédures : l'outil trouve la réponse dans vos fichiers "
            "et cite la page d'où elle vient. En français ou en arabe.",
            "اسأل مستنداتك: النظام الداخلي، العقود، الكتالوجات والإجراءات. الأداة تجد الجواب وتذكر الصفحة.",
            pill="full" if FULL else "pro",
        ),
    )
    if not FULL:
        gr.HTML(
            kit.pro_notice(
                f"Cette démo accepte {DEMO['docs']} documents, {DEMO['pages']} pages et {DEMO['questions']} questions."
            ),
            elem_classes="aw-html",
        )
    with gr.Row(equal_height=False):
        with gr.Column(scale=2, min_width=280, elem_classes="aw-desk"):
            gr.HTML(kit.desk_title("Le dossier", "PDF, Word ou texte — en français ou en arabe."), elem_classes="aw-html")
            files = gr.File(file_count="multiple", file_types=[".pdf", ".docx", ".txt", ".md"], label=i18n("files"))
            status = gr.Markdown("Ajoutez un ou plusieurs documents pour commencer.", elem_classes="aw-status")
            with gr.Accordion("Sources de la dernière réponse", open=False):
                sources = gr.Markdown("")
        with gr.Column(scale=3):
            chat = gr.Chatbot(
                show_label=False, height=540, elem_classes="aw-chat",
                placeholder=(
                    "<div class='aw-empty'><h3>Une question, une page citée.</h3>"
                    "<p>Ajoutez vos documents dans le dossier, puis écrivez votre question. "
                    "Chaque réponse indique le document et la page d'où elle vient.</p>"
                    "<p dir='rtl' lang='ar' class='aw-ar'>أضف مستنداتك ثم اكتب سؤالك. كل جواب يذكر المستند والصفحة.</p></div>"
                ),
            )
            with gr.Row(elem_classes="aw-ask"):
                q = gr.Textbox(show_label=False, placeholder=i18n("ph"), scale=5, autofocus=True, container=False)
                send = gr.Button(i18n("send"), variant="primary", scale=1, min_width=110)
            clear = gr.Button(i18n("clear"), size="sm", variant="secondary")

    gr.HTML(
        elem_classes="aw-html",
        value=kit.footer(
            [
                ("pdfplumber", "MIT", "https://github.com/jsvine/pdfplumber"),
                ("Gradio", "Apache 2.0", "https://github.com/gradio-app/gradio"),
                ("HTTPX", "BSD-3", "https://github.com/encode/httpx"),
                (f"Modèle {LLM_MODEL}" if LLM_ON else "Modèle au choix", "selon le modèle", "https://awiidev.site"),
            ]
        ),
    )

    files.change(load, [files, index_state], [index_state, status])
    send.click(answer, [q, chat, index_state], [chat, q, sources], concurrency_limit=4)
    q.submit(answer, [q, chat, index_state], [chat, q, sources], concurrency_limit=4)
    clear.click(lambda: ([], ""), None, [chat, sources])


if __name__ == "__main__":
    kit.launch(demo, skin="lecture", i18n=i18n)
