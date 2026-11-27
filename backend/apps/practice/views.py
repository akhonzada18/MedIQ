from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.content.models import MockExamPreset, PublishStatus, Question, QuestionOption
from apps.taxonomy.models import Subject

from .models import Bookmark, ExamSession, SessionQuestion
from .serializers import (
    AnswerSubmitSerializer,
    BookmarkSerializer,
    ExamSessionDetailSerializer,
    ExamSessionSummarySerializer,
    ProgressPatchSerializer,
    SessionCreateSerializer,
    SessionQuestionSerializer,
)
from .services import (
    create_exam_session,
    filter_published_questions,
    get_incorrect_question_ids,
    grade_and_complete_session,
)


def _parse_int_list(raw: str | None) -> list[int]:
    if not raw:
        return []
    out = []
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit():
            out.append(int(part))
    return out


class DashboardView(APIView):
    def get(self, request):
        user = request.user
        active_sessions = ExamSession.objects.filter(
            user=user, status=ExamSession.SessionStatus.IN_PROGRESS
        ).order_by("-last_activity_at")[:3]

        answered_qs = SessionQuestion.objects.filter(
            session__user=user, selected_option__isnull=False
        )
        total_answered = answered_qs.count()
        total_correct = answered_qs.filter(is_correct=True).count()
        accuracy = round((total_correct / total_answered) * 100, 1) if total_answered else 0.0
        completed_sessions = ExamSession.objects.filter(
            user=user, status=ExamSession.SessionStatus.COMPLETED
        ).count()

        return Response(
            {
                "active_sessions": ExamSessionSummarySerializer(
                    active_sessions, many=True
                ).data,
                "stats": {
                    "total_questions_answered": total_answered,
                    "total_correct": total_correct,
                    "accuracy_percent": accuracy,
                    "completed_sessions": completed_sessions,
                    "bookmarked_count": Bookmark.objects.filter(user=user).count(),
                    "incorrect_pool_count": len(get_incorrect_question_ids(user)),
                },
            }
        )


class QuestionCountView(APIView):
    def get(self, request):
        exam_id = request.query_params.get("exam")
        subject_ids = _parse_int_list(request.query_params.get("subjects"))
        system_ids = _parse_int_list(request.query_params.get("systems"))
        topic_ids = _parse_int_list(request.query_params.get("topics"))
        pool = request.query_params.get("pool", "all")

        qs = filter_published_questions(
            request.user,
            exam_id=int(exam_id) if exam_id and exam_id.isdigit() else None,
            subject_ids=subject_ids,
            system_ids=system_ids,
            topic_ids=topic_ids,
            pool=pool,
        )
        return Response({"count": qs.count()})


class SessionListCreateView(APIView):
    def get(self, request):
        qs = ExamSession.objects.filter(user=request.user)
        status_filter = request.query_params.get("status")
        type_filter = request.query_params.get("type")
        if status_filter:
            qs = qs.filter(status=status_filter)
        if type_filter:
            qs = qs.filter(session_type=type_filter)
        return Response(ExamSessionSummarySerializer(qs[:50], many=True).data)

    def post(self, request):
        serializer = SessionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        session_type = data["session_type"]
        exam_id = data.get("exam_id")
        subject_ids = data.get("subject_ids") or []
        system_ids = data.get("system_ids") or []
        topic_ids = data.get("topic_ids") or []
        pool = data["pool"]
        question_count = data["question_count"]
        duration_minutes = data.get("duration_minutes")
        title = data.get("title") or ""
        mock_preset = None

        if data.get("mock_preset_id"):
            mock_preset = get_object_or_404(
                MockExamPreset,
                pk=data["mock_preset_id"],
                status=PublishStatus.PUBLISHED,
            )
            session_type = ExamSession.SessionType.MOCK_EXAM
            exam_id = mock_preset.exam_id
            subject_ids = list(mock_preset.subjects.values_list("id", flat=True))
            system_ids = list(mock_preset.systems.values_list("id", flat=True))
            question_count = mock_preset.question_count
            duration_minutes = mock_preset.duration_minutes
            title = title or mock_preset.title

        if session_type == ExamSession.SessionType.INCORRECT_REVISION:
            pool = "incorrect"
            title = title or "Incorrect Questions Revision"
        elif session_type == ExamSession.SessionType.BOOKMARK_REVIEW:
            pool = "bookmarked"
            title = title or "Bookmarked Questions Review"

        qs = filter_published_questions(
            request.user,
            exam_id=exam_id,
            subject_ids=subject_ids,
            system_ids=system_ids,
            topic_ids=topic_ids,
            pool=pool,
        ).prefetch_related("options")

        available = list(qs[: max(question_count * 2, question_count)])
        if not available:
            return Response(
                {"detail": "No published questions match your selected filters."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        selected = available[:question_count]
        time_limit_seconds = None
        if duration_minutes:
            time_limit_seconds = duration_minutes * 60
        elif session_type in (
            ExamSession.SessionType.PRACTICE_TIMED,
            ExamSession.SessionType.MOCK_EXAM,
        ):
            time_limit_seconds = len(selected) * 60

        default_titles = {
            ExamSession.SessionType.PRACTICE_TUTOR: "MCQ Practice (Tutor)",
            ExamSession.SessionType.PRACTICE_TIMED: "MCQ Practice (Timed)",
            ExamSession.SessionType.MOCK_EXAM: "Custom Mock Exam",
        }
        session = create_exam_session(
            user=request.user,
            session_type=session_type,
            title=title or default_titles.get(session_type, "Practice Session"),
            questions=selected,
            time_limit_seconds=time_limit_seconds,
            mock_preset=mock_preset,
            config_json={
                "exam_id": exam_id,
                "subject_ids": subject_ids,
                "system_ids": system_ids,
                "topic_ids": topic_ids,
                "pool": pool,
            },
            shuffle=True,
        )
        return Response(
            ExamSessionDetailSerializer(session, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class SessionDetailView(APIView):
    def get(self, request, pk):
        session = get_object_or_404(ExamSession, pk=pk, user=request.user)
        return Response(
            ExamSessionDetailSerializer(session, context={"request": request}).data
        )


class SessionAnswerView(APIView):
    def post(self, request, pk):
        session = get_object_or_404(ExamSession, pk=pk, user=request.user)
        if session.status != ExamSession.SessionStatus.IN_PROGRESS:
            return Response(
                {"detail": "Cannot modify answers on a completed session."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AnswerSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        item = get_object_or_404(
            SessionQuestion.objects.select_related("question", "session").prefetch_related(
                "question__options"
            ),
            pk=data["session_question_id"],
            session=session,
        )
        option = get_object_or_404(
            QuestionOption, pk=data["option_id"], question=item.question
        )

        item.selected_option = option
        item.is_correct = option.is_correct
        item.time_spent_seconds = data["time_spent_seconds"]
        item.answered_at = timezone.now()
        item.save()

        session.save(update_fields=["last_activity_at"])

        bookmarked_ids = set(
            Bookmark.objects.filter(
                user=request.user, question=item.question
            ).values_list("question_id", flat=True)
        )
        return Response(
            SessionQuestionSerializer(
                item,
                context={"request": request, "bookmarked_ids": bookmarked_ids},
            ).data
        )


class SessionProgressView(APIView):
    def patch(self, request, pk):
        session = get_object_or_404(ExamSession, pk=pk, user=request.user)
        serializer = ProgressPatchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        updated_fields = ["last_activity_at"]
        if "elapsed_seconds" in data:
            session.elapsed_seconds = data["elapsed_seconds"]
            updated_fields.append("elapsed_seconds")
        if "current_index" in data:
            session.current_index = data["current_index"]
            updated_fields.append("current_index")
        session.save(update_fields=updated_fields)

        if "flag_session_question_id" in data and "is_flagged" in data:
            SessionQuestion.objects.filter(
                pk=data["flag_session_question_id"], session=session
            ).update(is_flagged=data["is_flagged"])

        return Response(ExamSessionSummarySerializer(session).data)


class SessionSubmitView(APIView):
    def post(self, request, pk):
        session = get_object_or_404(ExamSession, pk=pk, user=request.user)
        if session.status == ExamSession.SessionStatus.IN_PROGRESS:
            grade_and_complete_session(session)
        return Response(
            ExamSessionDetailSerializer(
                session, context={"request": request, "force_reveal": True}
            ).data
        )


class SessionReviewView(APIView):
    def get(self, request, pk):
        session = get_object_or_404(ExamSession, pk=pk, user=request.user)
        if session.status == ExamSession.SessionStatus.IN_PROGRESS:
            return Response(
                {"detail": "Submit the session before viewing full review."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            ExamSessionDetailSerializer(
                session, context={"request": request, "force_reveal": True}
            ).data
        )


class BookmarkListCreateView(generics.ListCreateAPIView):
    serializer_class = BookmarkSerializer

    def get_queryset(self):
        return (
            Bookmark.objects.filter(
                user=self.request.user, question__status=PublishStatus.PUBLISHED
            )
            .select_related("question")
            .prefetch_related("question__options", "question__subjects")
        )

    def create(self, request, *args, **kwargs):
        question_id = request.data.get("question_id")
        question = get_object_or_404(
            Question, pk=question_id, status=PublishStatus.PUBLISHED
        )
        bookmark, created = Bookmark.objects.get_or_create(
            user=request.user, question=question
        )
        return Response(
            BookmarkSerializer(bookmark).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class BookmarkDeleteView(APIView):
    def delete(self, request, question_id):
        Bookmark.objects.filter(user=request.user, question_id=question_id).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProgressAnalyticsView(APIView):
    def get(self, request):
        user = request.user
        answered = SessionQuestion.objects.filter(
            session__user=user, selected_option__isnull=False
        )
        total_answered = answered.count()
        total_correct = answered.filter(is_correct=True).count()
        overall_accuracy = (
            round((total_correct / total_answered) * 100, 1) if total_answered else 0.0
        )

        subject_breakdown = []
        subjects = Subject.objects.annotate(
            answered_count=Count(
                "questions__session_items",
                filter=Q(
                    questions__session_items__session__user=user,
                    questions__session_items__selected_option__isnull=False,
                ),
                distinct=True,
            ),
            correct_count=Count(
                "questions__session_items",
                filter=Q(
                    questions__session_items__session__user=user,
                    questions__session_items__is_correct=True,
                ),
                distinct=True,
            ),
        ).filter(answered_count__gt=0)

        for subj in subjects:
            acc = (
                round((subj.correct_count / subj.answered_count) * 100, 1)
                if subj.answered_count
                else 0.0
            )
            subject_breakdown.append(
                {
                    "subject_id": subj.id,
                    "subject_name": subj.name,
                    "answered": subj.answered_count,
                    "correct": subj.correct_count,
                    "accuracy_percent": acc,
                }
            )

        return Response(
            {
                "total_answered": total_answered,
                "total_correct": total_correct,
                "overall_accuracy_percent": overall_accuracy,
                "completed_sessions": ExamSession.objects.filter(
                    user=user, status=ExamSession.SessionStatus.COMPLETED
                ).count(),
                "bookmarked_count": Bookmark.objects.filter(user=user).count(),
                "incorrect_pool_count": len(get_incorrect_question_ids(user)),
                "subject_breakdown": subject_breakdown,
            }
        )
