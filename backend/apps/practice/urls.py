from django.urls import path

from .views import (
    BookmarkDeleteView,
    BookmarkListCreateView,
    DashboardView,
    ProgressAnalyticsView,
    QuestionCountView,
    SessionAnswerView,
    SessionDetailView,
    SessionListCreateView,
    SessionProgressView,
    SessionReviewView,
    SessionSubmitView,
)

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("questions/count/", QuestionCountView.as_view(), name="question-count"),
    path("sessions/", SessionListCreateView.as_view(), name="session-list-create"),
    path("sessions/<uuid:pk>/", SessionDetailView.as_view(), name="session-detail"),
    path("sessions/<uuid:pk>/answer/", SessionAnswerView.as_view(), name="session-answer"),
    path("sessions/<uuid:pk>/progress/", SessionProgressView.as_view(), name="session-progress"),
    path("sessions/<uuid:pk>/submit/", SessionSubmitView.as_view(), name="session-submit"),
    path("sessions/<uuid:pk>/review/", SessionReviewView.as_view(), name="session-review"),
    path("bookmarks/", BookmarkListCreateView.as_view(), name="bookmark-list-create"),
    path("bookmarks/<uuid:question_id>/", BookmarkDeleteView.as_view(), name="bookmark-delete"),
    path("progress/analytics/", ProgressAnalyticsView.as_view(), name="progress-analytics"),
]
