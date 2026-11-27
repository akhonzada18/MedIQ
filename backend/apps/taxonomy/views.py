from rest_framework import generics, permissions

from .models import Exam, Subject, System, Topic
from .serializers import (
    ExamSerializer,
    SubjectSerializer,
    SystemSerializer,
    TopicSerializer,
)


class ExamListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    queryset = Exam.objects.filter(is_active=True)
    serializer_class = ExamSerializer
    pagination_class = None


class SubjectListView(generics.ListAPIView):
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    pagination_class = None


class SystemListView(generics.ListAPIView):
    queryset = System.objects.all()
    serializer_class = SystemSerializer
    pagination_class = None


class TopicListView(generics.ListAPIView):
    serializer_class = TopicSerializer
    pagination_class = None

    def get_queryset(self):
        qs = Topic.objects.select_related("subject", "system")
        subject_id = self.request.query_params.get("subject")
        system_id = self.request.query_params.get("system")
        if subject_id:
            qs = qs.filter(subject_id=subject_id)
        if system_id:
            qs = qs.filter(system_id=system_id)
        return qs
