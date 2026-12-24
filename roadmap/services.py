import ast
import html
import json
import re
from functools import lru_cache
from urllib.parse import urlparse

import markdown
from django.conf import settings

DATA_ROOT = settings.BASE_DIR / "src"

STAGE_DEFINITIONS = [
    ("Start", [0, 1, 2, 3]),
    ("Math & statistics", [4, 5, 6, 7]),
    ("Work with data", [8, 9, 10, 11, 35]),
    ("Machine learning", [12, 13, 14, 15, 16, 17]),
    ("Go deeper", [18, 19, 20, 21, 22]),
    ("Deep learning & AI", [23, 24, 37, 25]),
    ("Frontier AI", [38, 39, 40, 41]),
    ("Applied fields", [26, 27, 28, 29]),
    ("Ship & grow", [30, 31, 32, 33, 34, 36]),
]

TOPIC_KIND_LABELS = {"advanced": "Advanced", "optional": "Optional", "recommended": "Recommended"}


def _read(path):
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


# Reference content ---------------------------------------------------------


@lru_cache(maxsize=1)
def resources():
    return {item["id"]: item for item in _read(DATA_ROOT / "content" / "resources" / "resources.json")}


def resources_by_type():
    groups = {}
    for item in resources().values():
        groups.setdefault(item["type"], []).append(item)
    return [{"name": name, "items": items} for name, items in groups.items()]


@lru_cache(maxsize=1)
def cheatsheets():
    return _read(DATA_ROOT / "content" / "cheatsheets" / "sheets.json")


@lru_cache(maxsize=1)
def interview_questions():
    return _read(DATA_ROOT / "content" / "interviews" / "questions.json")


def interview_categories():
    groups = {}
    for question in interview_questions():
        groups.setdefault(question["category"], []).append(question)
    return [{"name": name, "slug": _slug(name), "questions": items} for name, items in groups.items()]


# Projects -------------------------------------------------------------------


@lru_cache(maxsize=1)
def projects():
    items = _read(DATA_ROOT / "content" / "projects" / "projects.json")
    for index, item in enumerate(items, start=1):
        item["number"] = f"{index:02d}"
        item["external_url"] = item["datasetUrl"]
        item["platform"] = platform_name(item["external_url"])
    return items


def find_project(slug):
    return next((item for item in projects() if item["id"] == slug), None)


def platform_name(url):
    host = urlparse(url).netloc.lower()
    if "github" in host or "githubusercontent" in host:
        return "GitHub"
    if "kaggle" in host:
        return "Kaggle"
    if "huggingface" in host:
        return "Hugging Face"
    if "uci.edu" in host:
        return "UCI"
    if "scikit-learn" in host:
        return "scikit-learn"
    if "openml" in host:
        return "OpenML"
    if "grouplens" in host:
        return "GroupLens"
    if "stanford.edu" in host:
        return "Stanford"
    if "toronto.edu" in host:
        return "University of Toronto"
    if "numpy.org" in host:
        return "NumPy"
    if "palmerpenguins" in host:
        return "Palmer Penguins"
    if "farama.org" in host:
        return "Gymnasium"
    if "nyc.gov" in host:
        return "NYC TLC"
    return "Original source"


def project_details(project):
    phases = phase_by_number()
    return {
        **project,
        "prerequisite_phases": [phases[n] for n in project["prerequisites"] if n in phases],
        "guides": [guide for guide in guides() if guide["project_id"] == project["id"]],
    }


# Guides ---------------------------------------------------------------------

_MATH = re.compile(r"\$\$(.+?)\$\$|\$(?=\S)([^$\n]+?)(?<=\S)\$", re.S)
_CODE = re.compile(r"(```.*?```|`[^`\n]+`)", re.S)


def _front_matter_value(raw):
    raw = raw.strip()
    if raw.startswith("'") and raw.endswith("'") and len(raw) >= 2:
        return raw[1:-1].replace("''", "'")
    try:
        return ast.literal_eval(raw)
    except (ValueError, SyntaxError):
        return raw


def render_markdown(text):
    """Markdown to HTML. $…$ and $$…$$ pass through untouched for KaTeX to typeset in the browser."""
    stash = []

    def keep(match):
        stash.append(match.group(0))
        return f"MATHTOKEN{len(stash) - 1}END"

    parts = _CODE.split(text)
    text = "".join(part if index % 2 else _MATH.sub(keep, part) for index, part in enumerate(parts))
    converter = markdown.Markdown(extensions=["fenced_code", "tables", "sane_lists", "toc"])
    body = converter.convert(text)
    for index, math in enumerate(stash):
        body = body.replace(f"MATHTOKEN{index}END", html.escape(math, quote=False))
    sections = [{"id": token["id"], "title": token["name"]} for token in converter.toc_tokens]
    return body, sections


@lru_cache(maxsize=1)
def guides():
    items = []
    for path in sorted((DATA_ROOT / "content" / "guides").glob("*.md")):
        _, front, body = path.read_text(encoding="utf-8").split("---", 2)
        meta = {}
        for line in front.strip().splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = _front_matter_value(value)
        content, sections = render_markdown(body)
        items.append(
            {
                "slug": path.stem,
                "title": meta["title"],
                "description": meta["description"],
                "phase_number": int(meta["phase"]),
                "topic_id": meta["topicId"],
                "prerequisite_slugs": list(meta.get("prerequisites") or []),
                "resource_ids": list(meta.get("resources") or []),
                "project_id": meta.get("project"),
                "hours": meta.get("estimatedHours"),
                "content": content,
                "sections": sections,
            }
        )
    return items


def find_guide(slug):
    return next((item for item in guides() if item["slug"] == slug), None)


def guide_details(guide):
    """The guide plus the chapter, topic, prerequisites, resources, and project it points to."""
    by_slug = {item["slug"]: item for item in guides()}
    return {
        **guide,
        "phase": phase_by_number()[guide["phase_number"]],
        "topic": topic_index().get(guide["topic_id"]),
        "prerequisites": [by_slug[slug] for slug in guide["prerequisite_slugs"] if slug in by_slug],
        "resources": [resources()[rid] for rid in guide["resource_ids"] if rid in resources()],
        "project": find_project(guide["project_id"]) if guide["project_id"] else None,
    }


def guides_by_chapter():
    order = [phase["number"] for phase in stage_order()]
    grouped = {}
    for guide in sorted(guides(), key=lambda item: (order.index(item["phase_number"]), item["title"])):
        grouped.setdefault(guide["phase_number"], []).append(guide)
    phases = phase_by_number()
    return [{"phase": phases[number], "guides": items} for number, items in grouped.items()]


# Curriculum -----------------------------------------------------------------


@lru_cache(maxsize=1)
def curriculum():
    phases = _read(DATA_ROOT / "data" / "curriculum.json")
    lessons = _read(DATA_ROOT / "data" / "topic-lessons.json")
    videos = _read(DATA_ROOT / "data" / "videos.json")
    titles = {topic["id"]: (topic["title"], phase["id"]) for phase in phases for topic in phase["topics"]}
    guide_for_topic = {guide["topic_id"]: guide for guide in guides()}
    phase_refs = {
        phase["number"]: {"id": phase["id"], "title": phase["title"], "chapter": f"{phase['number']:02d}"}
        for phase in phases
    }
    for phase in phases:
        phase["chapter"] = f"{phase['number']:02d}"
        phase["prerequisite_phases"] = [phase_refs[n] for n in phase.get("prerequisites", []) if n in phase_refs]
        phase["resources"] = [resources()[rid] for rid in phase.get("resourceIds", []) if rid in resources()]
        phase["guides"] = [guide for guide in guides() if guide["phase_number"] == phase["number"]]
        phase["projects"] = [item for item in projects() if phase["number"] in item["prerequisites"]]
        for topic in phase["topics"]:
            lesson = lessons.get(topic["id"], {})
            video = videos.get(lesson.get("videoId"), {})
            topic["summary"] = lesson.get("summary", "")
            topic["why"] = lesson.get("why", "")
            topic["practice"] = lesson.get("practice", "")
            topic["video"] = video
            topic["video_url"] = video.get("sourceUrl", "")
            topic["kind_label"] = TOPIC_KIND_LABELS.get(topic.get("kind"), "")
            topic["prerequisite_topics"] = [
                {"id": tid, "title": titles[tid][0], "phase_id": titles[tid][1]}
                for tid in lesson.get("prerequisites", [])
                if tid in titles
            ]
            topic["project"] = find_project(lesson.get("projectId")) if lesson.get("projectId") else None
            topic["guide"] = guide_for_topic.get(topic["id"])
    return phases


def phase_by_number():
    return {phase["number"]: phase for phase in curriculum()}


def topic_index():
    return {topic["id"]: {**topic, "phase": phase} for phase in curriculum() for topic in phase["topics"]}


def stage_order():
    by_number = phase_by_number()
    return [by_number[n] for _, numbers in STAGE_DEFINITIONS for n in numbers]


def stages():
    by_number = phase_by_number()
    return [
        {"name": name, "number": f"{index:02d}", "phases": [by_number[n] for n in numbers]}
        for index, (name, numbers) in enumerate(STAGE_DEFINITIONS, start=1)
    ]


def find_phase(slug):
    return next((phase for phase in curriculum() if phase["id"] == slug), None)


# Search ---------------------------------------------------------------------


@lru_cache(maxsize=1)
def search_catalog():
    results = []
    for phase in curriculum():
        results.append(
            {
                "title": phase["title"],
                "kind": "Chapter",
                "url": f"/learn/{phase['id']}/",
                "search": " ".join([phase["title"], phase["subtitle"], phase["description"]]),
            }
        )
        for topic in phase["topics"]:
            results.append(
                {
                    "title": topic["title"],
                    "kind": phase["title"],
                    "url": f"/learn/{phase['id']}/#{topic['id']}",
                    "search": f"{topic['title']} {topic['summary']} {phase['title']}",
                }
            )
    for guide in guides():
        results.append(
            {
                "title": guide["title"],
                "kind": "Guide",
                "url": f"/guides/{guide['slug']}/",
                "search": f"{guide['title']} {guide['description']} guide",
            }
        )
    for project in projects():
        results.append(
            {
                "title": project["title"],
                "kind": "Project",
                "url": f"/projects/{project['id']}/",
                "search": " ".join(
                    [project["title"], project["problem"], project["dataset"], project["platform"], "project",
                     *project["objectives"]]
                ),
            }
        )
    for sheet in cheatsheets():
        results.append(
            {
                "title": f"{sheet['title']} cheat sheet",
                "kind": "Cheat sheet",
                "url": f"/guides/#sheet-{sheet['id']}",
                "search": " ".join([sheet["title"], "cheat sheet", sheet["principle"], *sheet["notes"]]),
            }
        )
    for question in interview_questions():
        results.append(
            {
                "title": question["question"],
                "kind": f"Interview · {question['category']}",
                "url": f"/interview/#{question['id']}",
                "search": f"{question['question']} {question['category']} interview",
            }
        )
    return results


KIND_RANK = {"Chapter": 0, "Guide": 1, "Project": 2}


def search(query):
    """Every word must appear, in any order. Title matches come first, then chapters, guides, and projects."""
    terms = query.casefold().split()
    if not terms:
        return []
    matches = [item for item in search_catalog() if all(term in item["search"].casefold() for term in terms)]
    matches.sort(
        key=lambda item: (
            not all(term in item["title"].casefold() for term in terms),
            KIND_RANK.get(item["kind"], 3),
        )
    )
    return matches[:60]
