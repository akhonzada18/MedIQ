from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.practice.models import ExamSession
from apps.practice.serializers import ExamSessionDetailSerializer
from apps.practice.services import create_exam_session

from .models import MockExamPreset, PastPaper, PublishStatus, TheoryArticle
from .serializers import (
    MockExamPresetSerializer,
    PastPaperDetailSerializer,
    PastPaperListSerializer,
    TheoryArticleDetailSerializer,
    TheoryArticleListSerializer,
)


class PastPaperListView(generics.ListAPIView):
    serializer_class = PastPaperListSerializer

    def get_queryset(self):
        qs = PastPaper.objects.filter(status=PublishStatus.PUBLISHED).select_related(
            "exam", "subject"
        )
        exam_id = self.request.query_params.get("exam")
        year = self.request.query_params.get("year")
        subject_id = self.request.query_params.get("subject")
        if exam_id:
            qs = qs.filter(exam_id=exam_id)
        if year:
            qs = qs.filter(year=year)
        if subject_id:
            qs = qs.filter(subject_id=subject_id)
        return qs


class PastPaperDetailView(generics.RetrieveAPIView):
    serializer_class = PastPaperDetailSerializer

    def get_queryset(self):
        return PastPaper.objects.filter(status=PublishStatus.PUBLISHED).select_related(
            "exam", "subject"
        )


class PastPaperStartView(APIView):
    def post(self, request, pk):
        paper = get_object_or_404(PastPaper, pk=pk, status=PublishStatus.PUBLISHED)
        questions = [
            link.question
            for link in paper.paper_questions.select_related("question")
            .prefetch_related("question__options")
            .filter(question__status=PublishStatus.PUBLISHED)
            .order_by("question_number")
        ]
        if not questions:
            return Response(
                {"detail": "This past paper has no published questions yet."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        session = create_exam_session(
            user=request.user,
            session_type=ExamSession.SessionType.PAST_PAPER,
            title=f"{paper.exam.code} {paper.year} — {paper.title}",
            questions=questions,
            time_limit_seconds=paper.duration_minutes * 60,
            past_paper=paper,
            config_json={"past_paper_id": str(paper.id), "year": paper.year},
        )
        return Response(
            ExamSessionDetailSerializer(session, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class MockExamPresetListView(generics.ListAPIView):
    serializer_class = MockExamPresetSerializer
    pagination_class = None

    def get_queryset(self):
        qs = MockExamPreset.objects.filter(
            status=PublishStatus.PUBLISHED
        ).select_related("exam").prefetch_related("subjects", "systems")
        exam_id = self.request.query_params.get("exam")
        if exam_id:
            qs = qs.filter(exam_id=exam_id)
        return qs


class TheoryArticleListView(generics.ListAPIView):
    serializer_class = TheoryArticleListSerializer

    def get_queryset(self):
        qs = TheoryArticle.objects.filter(
            status=PublishStatus.PUBLISHED
        ).select_related("subject", "system", "topic")
        subject_id = self.request.query_params.get("subject")
        system_id = self.request.query_params.get("system")
        topic_id = self.request.query_params.get("topic")
        q = (self.request.query_params.get("q") or "").strip()

        if subject_id:
            qs = qs.filter(subject_id=subject_id)
        if system_id:
            qs = qs.filter(system_id=system_id)
        if topic_id:
            qs = qs.filter(topic_id=topic_id)
        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(summary__icontains=q)
                | Q(sections__heading__icontains=q)
                | Q(sections__body__icontains=q)
            ).distinct()
        return qs


class TheoryArticleDetailView(generics.RetrieveAPIView):
    serializer_class = TheoryArticleDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return TheoryArticle.objects.filter(
            status=PublishStatus.PUBLISHED
        ).select_related("subject", "system", "topic").prefetch_related("sections")


class TheoryArticlePracticeView(APIView):
    def post(self, request, slug):
        article = get_object_or_404(
            TheoryArticle, slug=slug, status=PublishStatus.PUBLISHED
        )
        mode = request.data.get("mode", "tutor")
        session_type = (
            ExamSession.SessionType.PRACTICE_TIMED
            if mode == "timed"
            else ExamSession.SessionType.PRACTICE_TUTOR
        )
        questions = list(
            article.linked_questions.filter(status=PublishStatus.PUBLISHED)
            .prefetch_related("options")
            .distinct()
        )
        if not questions:
            return Response(
                {"detail": "No published MCQs are linked to this theory topic yet."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        time_limit = len(questions) * 60 if mode == "timed" else None
        session = create_exam_session(
            user=request.user,
            session_type=session_type,
            title=f"Theory Practice: {article.title}",
            questions=questions,
            time_limit_seconds=time_limit,
            config_json={"theory_slug": article.slug},
        )
        return Response(
            ExamSessionDetailSerializer(session, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )
