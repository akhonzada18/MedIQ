from django.urls import path

from .views import (
    MockExamPresetListView,
    PastPaperDetailView,
    PastPaperListView,
    PastPaperStartView,
    TheoryArticleDetailView,
    TheoryArticleListView,
    TheoryArticlePracticeView,
)

urlpatterns = [
    path("past-papers/", PastPaperListView.as_view(), name="past-paper-list"),
    path("past-papers/<uuid:pk>/", PastPaperDetailView.as_view(), name="past-paper-detail"),
    path("past-papers/<uuid:pk>/start/", PastPaperStartView.as_view(), name="past-paper-start"),
    path("mock-presets/", MockExamPresetListView.as_view(), name="mock-preset-list"),
    path("theory/", TheoryArticleListView.as_view(), name="theory-list"),
    path("theory/<slug:slug>/", TheoryArticleDetailView.as_view(), name="theory-detail"),
    path("theory/<slug:slug>/practice/", TheoryArticlePracticeView.as_view(), name="theory-practice"),
]
