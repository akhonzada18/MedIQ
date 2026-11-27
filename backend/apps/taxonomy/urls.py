from django.urls import path

from .views import ExamListView, SubjectListView, SystemListView, TopicListView

urlpatterns = [
    path("taxonomy/exams/", ExamListView.as_view(), name="taxonomy-exams"),
    path("taxonomy/subjects/", SubjectListView.as_view(), name="taxonomy-subjects"),
    path("taxonomy/systems/", SystemListView.as_view(), name="taxonomy-systems"),
    path("taxonomy/topics/", TopicListView.as_view(), name="taxonomy-topics"),
]
