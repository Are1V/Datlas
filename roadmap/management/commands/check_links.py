import time
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from django.core.management.base import BaseCommand, CommandError

from roadmap.services import curriculum, projects, resources

# Some hosts drop requests that name a bot or claim to be a full browser; a bare "Mozilla/5.0" gets through.
USER_AGENT = "Mozilla/5.0"
# Only these prove a link is dead. Bot walls, rate limits, timeouts, and server errors
# say nothing about whether the page exists, so they are reported without failing the run.
GONE = {404, 410}
DEAD_HOST_HINTS = ("Name or service not known", "nodename nor servname", "No address associated", "getaddrinfo failed")


def collect_links():
    links = {}
    for phase in curriculum():
        for topic in phase["topics"]:
            if topic["video_url"]:
                links.setdefault(topic["video_url"], f"Video for {phase['title']} › {topic['title']}")
        for resource in phase["resources"]:
            links.setdefault(resource["url"], f"Resource {resource['title']}")
    for resource in resources().values():
        links.setdefault(resource["url"], f"Resource {resource['title']}")
    for project in projects():
        links.setdefault(project["external_url"], f"Dataset for project {project['title']}")
    return links


def probe(url):
    """Return (status, detail). YouTube is checked through oEmbed, which fails for removed or private videos."""
    target = url
    if "youtube.com/watch" in url or "youtu.be/" in url:
        target = f"https://www.youtube.com/oembed?format=json&url={quote(url, safe='')}"
    last = None
    for attempt in range(3):
        try:
            with urlopen(Request(target, headers={"User-Agent": USER_AGENT}), timeout=25) as response:
                return response.status, ""
        except HTTPError as error:
            last = (error.code, error.reason)
            if error.code not in {429, 500, 502, 503, 504}:
                break
        except (URLError, TimeoutError, OSError) as error:
            last = (0, str(getattr(error, "reason", error)))
        time.sleep(2 * (attempt + 1))
    return last


class Command(BaseCommand):
    help = "Check that every linked video, dataset, and resource still resolves."

    def add_arguments(self, parser):
        parser.add_argument("--workers", type=int, default=12)

    def handle(self, *args, **options):
        links = collect_links()
        with ThreadPoolExecutor(max_workers=options["workers"]) as pool:
            results = dict(zip(links, pool.map(probe, links)))

        def is_gone(status, detail):
            return status in GONE or (status == 0 and any(hint in detail for hint in DEAD_HOST_HINTS))

        broken = {url: result for url, result in results.items() if is_gone(*result)}
        unsure = {url: result for url, result in results.items() if url not in broken and not 200 <= result[0] < 400}

        for url, (status, detail) in sorted(unsure.items()):
            self.stdout.write(self.style.WARNING(f"? {status or 'no response'} {url}  ({links[url]}) {detail}"))
        for url, (status, detail) in sorted(broken.items()):
            self.stdout.write(self.style.ERROR(f"✗ {status or 'no response'} {url}  ({links[url]}) {detail}"))

        summary = f"Checked {len(links)} links: {len(broken)} broken, {len(unsure)} could not be verified."
        if broken:
            raise CommandError(summary)
        self.stdout.write(self.style.SUCCESS(summary))
