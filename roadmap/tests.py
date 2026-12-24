from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from django.utils.html import escape
from django.core.management import call_command
from pathlib import Path
from tempfile import TemporaryDirectory

from .services import (
    cheatsheets,
    curriculum,
    guides,
    interview_questions,
    projects,
    render_markdown,
    search,
    search_catalog,
    stages,
)


class ContentTests(SimpleTestCase):
    def test_curriculum_is_complete_and_unique(self):
        phases = curriculum()
        topics = [topic for phase in phases for topic in phase["topics"]]
        self.assertEqual(len(phases), 42)
        self.assertEqual(len(topics), 729)
        self.assertEqual(len({topic["id"] for topic in topics}), len(topics))
        self.assertTrue(all(topic["summary"] for topic in topics))

    def test_stages_include_every_chapter_once(self):
        numbers = [phase["number"] for stage in stages() for phase in stage["phases"]]
        self.assertCountEqual(numbers, range(42))

    def test_every_project_has_an_external_source(self):
        self.assertEqual(len(projects()), 29)
        self.assertTrue(all(item["external_url"] == item["datasetUrl"] for item in projects()))
        self.assertTrue(all("github.com/Are1V/Datlas" not in item["external_url"] for item in projects()))
        self.assertTrue(all(item["platform"] != "Original source" for item in projects()))

    def test_search_matches_every_word_in_any_order(self):
        results = search("regression linear")
        self.assertEqual(results[0]["kind"], "Guide")
        self.assertTrue(all("linear" in r["search"].lower() and "regression" in r["search"].lower() for r in results))
        self.assertEqual(search("   "), [])

    def test_every_guide_links_to_real_content(self):
        topic_ids = {topic["id"] for phase in curriculum() for topic in phase["topics"]}
        project_ids = {project["id"] for project in projects()}
        slugs = {guide["slug"] for guide in guides()}
        self.assertEqual(len(guides()), 23)
        for guide in guides():
            self.assertIn(guide["topic_id"], topic_ids, guide["slug"])
            self.assertIn(guide["project_id"], project_ids, guide["slug"])
            self.assertTrue(set(guide["prerequisite_slugs"]) <= slugs, guide["slug"])
            self.assertNotIn("MATHTOKEN", guide["content"], guide["slug"])

    def test_markdown_keeps_math_and_code_intact(self):
        body, sections = render_markdown("## Math\n\nLet $a_1 * b_2$ and\n\n$$x_{i}^2$$\n\n```python\nprice = '$5'\n```\n")
        self.assertIn("$a_1 * b_2$", body)
        self.assertIn("$$x_{i}^2$$", body)
        self.assertIn("price = '$5'", body)
        self.assertEqual(sections, [{"id": "math", "title": "Math"}])

    def test_every_lesson_links_to_real_topics_projects_and_verified_videos(self):
        import json
        from django.conf import settings
        data = settings.BASE_DIR / "src" / "data"
        lessons = json.loads((data / "topic-lessons.json").read_text(encoding="utf-8"))
        videos = json.loads((data / "videos.json").read_text(encoding="utf-8"))
        topic_ids = {topic["id"] for phase in curriculum() for topic in phase["topics"]}
        project_ids = {project["id"] for project in projects()}
        self.assertEqual(set(lessons), topic_ids)
        for topic_id, lesson in lessons.items():
            self.assertTrue(set(lesson["prerequisites"]) <= topic_ids, topic_id)
            self.assertIn(lesson["projectId"], project_ids, topic_id)
            video = videos[lesson["videoId"]]
            # Each lesson opens its own video: on YouTube, or on 3Blue1Brown's page for that lesson.
            self.assertTrue(
                video["sourceUrl"] == f"https://www.youtube.com/watch?v={lesson['videoId']}"
                or video["sourceUrl"].startswith("https://www.3blue1brown.com/lessons/"),
                topic_id,
            )
            self.assertEqual(video["verification"], "YouTube watch metadata reported public and playable")
        self.assertEqual(set(videos), {lesson["videoId"] for lesson in lessons.values()})

    def test_frontier_chapters_are_on_the_roadmap(self):
        frontier = next(stage for stage in stages() if stage["name"] == "Frontier AI")
        self.assertEqual(
            [phase["id"] for phase in frontier["phases"]],
            ["generative-models", "multimodal-ai", "reinforcement-learning", "ai-agents"],
        )
        self.assertEqual({p["platform"] for p in projects() if p["id"] in {"rl-agent", "taxi-analytics"}},
                         {"Gymnasium", "NYC TLC"})

    def test_reference_content_is_loaded(self):
        self.assertEqual(len(cheatsheets()), 14)
        self.assertEqual(len(interview_questions()), 40)

    def test_search_finds_topics_and_projects(self):
        self.assertTrue(any(item["title"] == "Transformers" for item in search("transformers")))
        self.assertTrue(any(item["kind"] == "Project" for item in search("Titanic")))

    def test_browser_search_catalog_contains_all_content_types(self):
        catalog = search_catalog()
        self.assertEqual(len(catalog), 42 + 729 + 23 + 29 + 14 + 40)
        self.assertTrue(any(item["kind"] == "Guide" for item in catalog))
        self.assertTrue(any(item["kind"] == "Chapter" for item in catalog))
        self.assertTrue(any(item["kind"] == "Project" for item in catalog))
        self.assertTrue(any(item["title"] == "Transformers" for item in catalog))


@override_settings(SECURE_SSL_REDIRECT=False)
class PageTests(SimpleTestCase):
    def test_public_pages_render(self):
        for name in ["home", "roadmap", "guides", "projects", "interview", "about"]:
            response = self.client.get(reverse(f"roadmap:{name}"))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Datlas")

    def test_chapter_renders_video_links(self):
        response = self.client.get(reverse("roadmap:chapter", args=["large-language-models"]))
        self.assertContains(response, "Large language models")
        self.assertContains(response, "data-watch-topic", count=25)
        self.assertContains(response, "https://www.youtube.com/")

    def test_homepage_map_links_to_learning_stages(self):
        response = self.client.get(reverse("roadmap:home"))
        for slug in ["python-foundations", "numpy-pandas", "machine-learning-foundations", "large-language-models"]:
            self.assertContains(response, reverse("roadmap:chapter", args=[slug]))

    def test_roadmap_renders_progress_and_filter_controls(self):
        response = self.client.get(reverse("roadmap:roadmap"))
        self.assertContains(response, "data-phase-card", count=42)
        self.assertContains(response, "data-chapter-id", count=42)
        self.assertContains(response, "data-roadmap-search")
        self.assertContains(response, "data-progress-reset")
        self.assertNotContains(response, "Mark done")

    def test_chapter_completion_is_driven_by_watched_videos(self):
        response = self.client.get(reverse("roadmap:chapter", args=["python-foundations"]))
        self.assertContains(response, "data-watch-topic", count=33)
        self.assertContains(response, "data-topic-id", count=33)
        self.assertContains(response, "data-chapter-progress")
        self.assertNotContains(response, "Mark chapter complete")

    def test_projects_render_filter_control(self):
        response = self.client.get(reverse("roadmap:projects"))
        self.assertContains(response, "data-project-search")
        self.assertContains(response, "data-project-card", count=29)

    def test_search_page_embeds_catalog_for_static_hosting(self):
        response = self.client.get(reverse("roadmap:search"))
        self.assertContains(response, 'id="datlas-search-catalog"')
        self.assertContains(response, "Transformers")
        self.assertContains(response, "Titanic survival analysis")

    def test_project_cards_open_their_briefs(self):
        response = self.client.get(reverse("roadmap:projects"))
        self.assertContains(response, 'class="project-card"', count=29)
        self.assertContains(response, reverse("roadmap:project", args=["titanic"]))

    def test_every_project_brief_links_to_its_dataset(self):
        for project in projects():
            response = self.client.get(reverse("roadmap:project", args=[project["id"]]))
            self.assertContains(response, escape(project["external_url"]))
            self.assertContains(response, escape(project["evaluation"]))

    def test_every_guide_renders_with_math_support(self):
        for guide in guides():
            response = self.client.get(reverse("roadmap:guide", args=[guide["slug"]]))
            self.assertContains(response, "katex.min.js")
            self.assertContains(response, "data-math")
        response = self.client.get(reverse("roadmap:guide", args=["gradient-descent"]))
        self.assertContains(response, "$$\\theta_{t+1}")
        self.assertContains(response, 'id="mathematics"')

    def test_guides_page_lists_guides_sheets_and_resources(self):
        response = self.client.get(reverse("roadmap:guides"))
        self.assertContains(response, 'class="guide-card"', count=23)
        self.assertContains(response, 'class="sheet"', count=14)
        self.assertContains(response, "https://docs.python.org/3/tutorial/index.html")

    def test_interview_page_lists_every_question(self):
        response = self.client.get(reverse("roadmap:interview"))
        self.assertContains(response, 'class="question"', count=40)

    def test_chapter_shows_brief_and_topic_details(self):
        response = self.client.get(reverse("roadmap:chapter", args=["mathematics-for-data-science"]))
        self.assertContains(response, "Key idea")
        self.assertContains(response, "Common mistake")
        self.assertContains(response, "Practice and context")
        self.assertContains(response, reverse("roadmap:guide", args=["vectors"]))
        self.assertContains(response, 'rel="canonical"')

    def test_new_chapters_render_with_their_videos(self):
        for slug, count in [("generative-models", 9), ("multimodal-ai", 8), ("reinforcement-learning", 14), ("ai-agents", 11)]:
            response = self.client.get(reverse("roadmap:chapter", args=[slug]))
            self.assertContains(response, "data-watch-topic", count=count)
        response = self.client.get(reverse("roadmap:chapter", args=["ai-agents"]))
        self.assertContains(response, reverse("roadmap:guide", args=["tool-calling-agents"]))

    def test_next_chapter_follows_the_roadmap_order(self):
        response = self.client.get(reverse("roadmap:chapter", args=["exploratory-data-analysis"]))
        self.assertContains(response, reverse("roadmap:chapter", args=["data-visualization"]))

    def test_unknown_guide_and_project_return_404(self):
        self.assertEqual(self.client.get("/guides/not-a-guide/").status_code, 404)
        self.assertEqual(self.client.get("/projects/not-a-project/").status_code, 404)

    def test_unknown_chapter_returns_404(self):
        self.assertEqual(self.client.get("/learn/not-a-chapter/").status_code, 404)


class StaticExportTests(SimpleTestCase):
    def test_export_builds_github_pages_with_repository_prefix(self):
        with TemporaryDirectory() as directory:
            call_command("export_static", output=directory, base_path="/Datlas/", verbosity=0)
            root = Path(directory)
            homepage = (root / "index.html").read_text(encoding="utf-8")
            self.assertIn('href="/Datlas/roadmap/"', homepage)
            self.assertTrue((root / "roadmap" / "index.html").exists())
            self.assertTrue((root / "learn" / "large-language-models" / "index.html").exists())
            self.assertTrue((root / "static" / "roadmap" / "site.css").exists())
            self.assertTrue((root / "static" / "roadmap" / "site.js").exists())
            self.assertTrue((root / "404.html").exists())
            self.assertTrue((root / "guides" / "gradient-descent" / "index.html").exists())
            self.assertTrue((root / "projects" / "titanic" / "index.html").exists())
            self.assertTrue((root / "interview" / "index.html").exists())
            self.assertTrue((root / "static" / "roadmap" / "vendor" / "katex" / "katex.min.js").exists())
            sitemap = (root / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("<loc>https://are1v.github.io/Datlas/guides/pca/</loc>", sitemap)
            self.assertNotIn("/search/", sitemap)
            self.assertIn("Sitemap: https://are1v.github.io/Datlas/sitemap.xml", (root / "robots.txt").read_text())
            self.assertIn('<link rel="canonical" href="https://are1v.github.io/Datlas/">', homepage)
            search_page = (root / "search" / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="datlas-search-catalog"', search_page)
            self.assertIn("Titanic survival analysis", search_page)
