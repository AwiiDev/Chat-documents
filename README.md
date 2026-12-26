# Chat avec vos documents — AwiiDev

Posez vos questions à vos PDF, fichiers Word et textes, en français ou en arabe.
L'outil trouve les passages qui répondent, puis un modèle d'IA rédige une réponse courte
**uniquement à partir des documents**, avec le fichier et la page cités.

> Produit commercial, code privé. Voir [LICENSE.md](LICENSE.md).

![Conversation](screenshots/01-chat.webp)

## Ce que fait l'outil

- Lit les **PDF** (texte), les **Word .docx** et les fichiers **.txt / .md**.
- Découpe les documents **article par article** (« 1. », « Article », « المادة »…), puis classe
  les passages avec une recherche **BM25** adaptée au français et à l'arabe.
- Remet dans le bon sens le texte des **PDF arabes** extrait à l'envers.
- Envoie les 4 meilleurs passages au modèle, qui répond dans la langue de la question et cite `[1]`, `[2]`…
- **Sans IA branchée**, il affiche directement les passages les plus proches (mode recherche).
- Si le service IA ne répond pas, il affiche aussi les passages trouvés.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS : source .venv/bin/activate)
pip install -r requirements.txt
python app.py                   # puis ouvrir http://127.0.0.1:7860
```

## Réglages (variables d'environnement)

| Variable | Rôle | Par défaut |
|---|---|---|
| `AWIIDEV_LLM_KEY` (ou `GROQ_API_KEY`) | clé de l'API du modèle | aucune → mode recherche |
| `AWIIDEV_LLM_BASE` | adresse d'une API compatible OpenAI | `https://api.groq.com/openai/v1` |
| `AWIIDEV_LLM_MODEL` | nom du modèle | `openai/gpt-oss-120b` (Apache 2.0) |
| `AWIIDEV_EDITION` | `complete` = sans les limites de la démo | démo : 2 documents, 40 pages, 10 questions |

Exemple (PowerShell) :

```powershell
$env:AWIIDEV_LLM_KEY = "votre-clé"
$env:AWIIDEV_EDITION = "complete"
python app.py
```

Un serveur local compatible OpenAI peut aussi être utilisé : il suffit de mettre son adresse dans
`AWIIDEV_LLM_BASE` (une adresse `127.0.0.1` ou `localhost` ne demande pas de clé).

Ne jamais écrire la clé dans le code ni dans un fichier envoyé sur GitHub.

## Captures

| Accueil | Mobile (arabe) |
|---|---|
| ![Accueil](screenshots/03-accueil.webp) | ![Mobile](screenshots/04-mobile.webp) |

Les captures montrent le mode recherche (sans IA) sur des documents fictifs.

## Licences

Composants open source : pdfplumber, pdfminer.six (MIT), pypdfium2 (BSD-3 / Apache 2.0),
HTTPX (BSD-3), Gradio (Apache 2.0). Textes complets dans [LICENSES](LICENSES/).

AwiiDev — [awiidev.site](https://awiidev.site) · [Facebook](https://facebook.com/awiidev) · WhatsApp +213 660 90 51 35
