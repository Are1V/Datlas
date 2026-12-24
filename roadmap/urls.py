from django.urls import path
from . import views

app_name = "roadmap"
urlpatterns = [
    path("", views.home, name="home"),
    path("roadmap/", views.roadmap_view, name="roadmap"),
    path("learn/<slug:slug>/", views.chapter, name="chapter"),
    path("guides/", views.guide_list, name="guides"),
    path("guides/<slug:slug>/", views.guide, name="guide"),
    path("projects/", views.project_list, name="projects"),
    path("projects/<slug:slug>/", views.project, name="project"),
    path("interview/", views.interview, name="interview"),
    path("search/", views.search_view, name="search"),
    path("about/", views.about, name="about"),
]
