import shutil
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from django.conf import settings
from django.core.management.base import BaseCommand
from django.test import Client, override_settings
from django.urls import set_script_prefix

from roadmap.services import curriculum, guides, projects


def site_routes():
    routes = ["/", "/roadmap/", "/guides/", "/projects/", "/interview/", "/about/", "/search/"]
    routes.extend(f"/learn/{phase['id']}/" for phase in curriculum())
    routes.extend(f"/guides/{guide['slug']}/" for guide in guides())
    routes.extend(f"/projects/{project['id']}/" for project in projects())
    return routes


class Command(BaseCommand):
    help = "Export the Django site as static HTML for GitHub Pages."

    def add_arguments(self, parser):
        parser.add_argument("--output", default="site", help="Export directory")
        parser.add_argument("--base-path", default="/", help="Public URL prefix")
        parser.add_argument("--site-origin", default=settings.SITE_ORIGIN, help="Public origin, e.g. https://are1v.github.io")

    def handle(self, *args, **options):
        output = Path(options["output"]).resolve()
        base_path = "/" + options["base_path"].strip("/")
        if base_path != "/":
            base_path += "/"
        origin = options["site_origin"].rstrip("/")

        if output.exists():
            shutil.rmtree(output)
        output.mkdir(parents=True)

        static_url = f"{base_path}static/"
        script_name = "" if base_path == "/" else base_path.rstrip("/")
        routes = site_routes()

        with override_settings(
            DEBUG=True,
            ALLOWED_HOSTS=["testserver"],
            STATIC_URL=static_url,
            FORCE_SCRIPT_NAME=script_name,
            SECURE_SSL_REDIRECT=False,
            SITE_ORIGIN=origin,
        ):
            set_script_prefix(base_path)
            client = Client()
            for route in routes:
                response = client.get(route)
                if response.status_code != 200:
                    raise RuntimeError(f"Could not export {route}: HTTP {response.status_code}")
                destination = output / route.strip("/") / "index.html" if route != "/" else output / "index.html"
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(response.content)
            not_found = client.get("/page-not-found/")
            if not_found.status_code != 404:
                raise RuntimeError("Could not render the custom 404 page")
            (output / "404.html").write_bytes(not_found.content)
            set_script_prefix("/")

        static_source = settings.BASE_DIR / "roadmap" / "static"
        shutil.copytree(static_source, output / "static", dirs_exist_ok=True)
        (output / ".nojekyll").write_text("", encoding="utf-8")

        today = date.today().isoformat()
        pages = [r for r in routes if r != "/search/"]
        entries = "\n".join(
            f"  <url><loc>{escape(origin + base_path + route.lstrip('/'))}</loc><lastmod>{today}</lastmod></url>"
            for route in pages
        )
        (output / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{entries}\n</urlset>\n",
            encoding="utf-8",
        )
        # Crawlers only read robots.txt at a domain's root, so this one matters when the site has its own domain.
        (output / "robots.txt").write_text(
            f"User-agent: *\nAllow: /\nSitemap: {origin}{base_path}sitemap.xml\n", encoding="utf-8"
        )

        self.stdout.write(self.style.SUCCESS(f"Exported {len(routes)} pages to {output}"))
