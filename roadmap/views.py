from django.http import Http404
from django.shortcuts import render

from .services import (
    cheatsheets,
    curriculum,
    find_guide,
    find_phase,
    find_project,
    guide_details,
    guides,
    guides_by_chapter,
    interview_categories,
    interview_questions,
    project_details,
    projects,
    resources_by_type,
    search,
    search_catalog,
    stage_order,
    stages,
)


def home(request):
    phases = curriculum()
    context = {
        "active": "home",
        "page_description": (
            f"A free, open roadmap from Python to machine learning, deep learning, LLMs and AI agents: "
            f"{len(phases)} chapters, {sum(len(p['topics']) for p in phases)} topics with a hand-picked video each, "
            "in-depth guides and real-data projects."
        ),
        "topic_count": sum(len(phase["topics"]) for phase in phases),
        "chapter_count": len(phases),
        "project_count": len(projects()),
        "guide_count": len(guides()),
        "featured": [phases[n] for n in [1, 8, 12, 23, 37, 41]],
        "projects": projects()[:4],
    }
    return render(request, "roadmap/home.html", context)


def roadmap_view(request):
    return render(request, "roadmap/roadmap.html", {
            "active": "roadmap",
            "stages": stages(),
            "chapter_count": len(curriculum()),
            "page_title": "Roadmap",
            "page_description": f"All {len(curriculum())} chapters of the Datlas roadmap, from Python basics to "
            "AI agents and production systems. Progress is saved in your browser.",
        })


def chapter(request, slug):
    phase = find_phase(slug)
    if phase is None:
        raise Http404("Chapter not found")
    phases = stage_order()
    position = phases.index(phase)
    next_phase = phases[position + 1] if position + 1 < len(phases) else None
    return render(
        request,
        "roadmap/chapter.html",
        {
            "active": "roadmap",
            "phase": phase,
            "next_phase": next_phase,
            "page_title": phase["title"],
            "page_description": phase["description"],
        },
    )


def guide_list(request):
    return render(
        request,
        "roadmap/guides.html",
        {
            "active": "guides",
            "page_title": "Guides",
            "page_description": "In-depth guides with the math, a worked example and code for core ideas in data science, "
            "plus cheat sheets and the best free references.",
            "chapters": guides_by_chapter(),
            "guide_count": len(guides()),
            "sheets": cheatsheets(),
            "resource_groups": resources_by_type(),
        },
    )


def guide(request, slug):
    item = find_guide(slug)
    if item is None:
        raise Http404("Guide not found")
    return render(request, "roadmap/guide.html", {
            "active": "guides",
            "guide": guide_details(item),
            "page_title": item["title"],
            "page_description": item["description"],
        })


def project_list(request):
    return render(request, "roadmap/projects.html", {
            "active": "projects",
            "projects": projects(),
            "page_title": "Projects",
            "page_description": f"{len(projects())} portfolio projects on real datasets from Kaggle, UCI, GitHub, "
            "OpenML and Hugging Face, each with a brief, a deliverable and a way to evaluate it.",
        })


def project(request, slug):
    item = find_project(slug)
    if item is None:
        raise Http404("Project not found")
    return render(request, "roadmap/project.html", {
            "active": "projects",
            "project": project_details(item),
            "page_title": item["title"],
            "page_description": item["problem"],
        })


def interview(request):
    return render(
        request,
        "roadmap/interview.html",
        {
            "active": "interview",
            "categories": interview_categories(),
            "question_count": len(interview_questions()),
            "page_title": "Interview questions",
            "page_description": "Data science and AI interview questions with short model answers: Python, SQL, statistics, "
            "machine learning, experimentation, MLOps, LLMs and agents, generative AI and reinforcement learning.",
        },
    )


def search_view(request):
    query = request.GET.get("q", "")
    return render(
        request,
        "roadmap/search.html",
        {
            "active": "search",
            "page_title": "Search",
            "query": query,
            "results": search(query),
            "search_catalog": search_catalog(),
        },
    )


def about(request):
    return render(request, "roadmap/about.html", {
            "active": "about",
            "page_title": "About",
            "page_description": "Why Datlas exists and how to help improve it.",
        })
