---
title: Chat avec vos documents — AwiiDev
emoji: 💬
colorFrom: red
colorTo: gray
sdk: gradio
sdk_version: 6.34.0
app_file: app.py
pinned: false
license: other
short_description: Posez vos questions à vos PDF et Word. Gratuit.
---

# Chat avec vos documents — AwiiDev

Posez vos questions à vos PDF, fichiers Word et textes, en français ou en arabe.
L'outil trouve les passages qui répondent, puis un modèle d'IA rédige une réponse courte
**uniquement à partir des documents**, avec le fichier et la page cités.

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

Exemple (PowerShell) :

```powershell
$env:AWIIDEV_LLM_KEY = "votre-clé"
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

## Outil 100 % gratuit — non revendable

Vous pouvez l'utiliser librement, à titre personnel ou professionnel.
Il est interdit de le revendre, ou de le proposer payant sous un autre nom. Voir [LICENSE.md](LICENSE.md).

## Licences

Composants open source : pdfplumber, pdfminer.six (MIT), pypdfium2 (BSD-3 / Apache 2.0),
HTTPX (BSD-3), Gradio (Apache 2.0). Textes complets dans [LICENSES](LICENSES/).

## Contact

[awiidev.site](https://awiidev.site) · [Facebook](https://facebook.com/awiidev) · [GitHub](https://github.com/AwiiDev) · WhatsApp +213 660 90 51 35
