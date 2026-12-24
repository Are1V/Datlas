# Datlas

**The open roadmap to Data Science.**

Datlas maps a path from Python fundamentals to machine learning, deep learning, LLMs, generative models, reinforcement learning, and AI agents:

- **42 chapters, 729 topics**, each with a hand-picked video, why it matters, a practice task, and what to learn first
- **23 in-depth guides** with the intuition, the math, a worked example, code, common mistakes, and exercises
- **29 projects** on real datasets and environments from Kaggle, GitHub, UCI, OpenML, Hugging Face, and Gymnasium, each with a brief and a way to judge the result
- **40 interview questions** with model answers, **14 cheat sheets**, and a list of free references

Progress stays in your browser: opening a lesson marks it done, and you can tick topics on or off yourself. Search covers everything and matches every word you type, in any order.

## Stack

- Python 3.12 or newer
- Django 6.1 and Python-Markdown
- Django templates, CSS, and plain JavaScript
- KaTeX (bundled in `roadmap/static/roadmap/vendor/katex`) to typeset math in the guides
- A small Python exporter for GitHub Pages

Django renders the pages during deployment, then GitHub Pages serves the exported HTML, along with `sitemap.xml` and `robots.txt`. No frontend build step is needed.

## Local development

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py runserver
```

Open `http://127.0.0.1:8000`.

Run the checks with:

```sh
python manage.py check
python manage.py test
python manage.py export_static --output site --base-path /Datlas/
python manage.py check_links   # every video, dataset, and reference still online
```

## Content

| File | Purpose |
| --- | --- |
| `src/data/curriculum.json` | Chapters and stable topic IDs |
| `src/data/topic-lessons.json` | Explanations, prerequisites, videos, and practice |
| `src/data/videos.json` | Curated video metadata and source URLs |
| `src/content/guides/*.md` | In-depth guides; `$…$` and `$$…$$` are typeset as math |
| `src/content/projects/projects.json` | Project briefs and external sources |
| `src/content/cheatsheets/sheets.json` | Cheat sheets |
| `src/content/interviews/questions.json` | Interview questions and model answers |
| `src/content/resources/resources.json` | Free references linked from chapters and guides |
| `roadmap/services.py` | Content loading, stages, cross-links, and search |

## GitHub Pages

Pushes to `main` run the tests, render all routes into static HTML, and deploy the result through GitHub Actions. The public site is available at `https://are1v.github.io/Datlas/`.

Every Monday a workflow checks all external links and fails if one is gone for certain (404, 410, or a dead domain). Sites that block automated checks are listed without failing the run. Dependabot keeps Django, Markdown, and the workflow actions up to date.

## License

Datlas code and original content are released under the MIT License. Linked videos, datasets, and resources remain the property of their creators.
