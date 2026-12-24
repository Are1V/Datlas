from django.conf import settings


def brand(request):
    return {
        "brand_name": "Datlas",
        "brand_line": "The open roadmap to Data Science.",
        "github_url": "https://github.com/Are1V/Datlas",
        "site_origin": settings.SITE_ORIGIN,
        "page_url": settings.SITE_ORIGIN + request.path,
    }
