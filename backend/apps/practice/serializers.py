from rest_framework import serializers

from apps.content.serializers import (
    QuestionOptionPublicSerializer,
    QuestionOptionReviewSerializer,
)
from .models import Bookmark, ExamSession, SessionQuestion


class ExamSessionSummarySerializer(serializers.ModelSerializer):
    answered_count = serializers.SerializerMethodField()

    class Meta:
        model = ExamSession
        fields = (
            "id",
            "session_type",
            "title",
            "status",
            "time_limit_seconds",
            "elapsed_seconds",
            "current_index",
            "total_questions",
            "answered_count",
            "correct_count",
            "incorrect_count",
            "unanswered_count",
            "score_percent",
            "started_at",
            "last_activity_at",
            "completed_at",
        )

    def get_answered_count(self, obj):
        return obj.items.filter(selected_option__isnull=False).count()


class SessionQuestionSerializer(serializers.ModelSerializer):
    question_id = serializers.UUIDField(source="question.id", read_only=True)
    public_code = serializers.CharField(source="question.public_code", read_only=True)
    stem = serializers.CharField(source="question.stem", read_only=True)
    stem_image = serializers.ImageField(source="question.stem_image", read_only=True)
    options = serializers.SerializerMethodField()
    is_bookmarked = serializers.SerializerMethodField()
    explanation = serializers.SerializerMethodField()
    reference = serializers.SerializerMethodField()
    revealed_is_correct = serializers.SerializerMethodField()

    class Meta:
        model = SessionQuestion
        fields = (
            "id",
            "order",
            "question_id",
            "public_code",
            "stem",
            "stem_image",
            "options",
            "selected_option",
            "is_flagged",
            "is_bookmarked",
            "time_spent_seconds",
            "revealed_is_correct",
            "explanation",
            "reference",
        )

    def _should_reveal(self, obj) -> bool:
        if self.context.get("force_reveal"):
            return True
        if obj.session.status == ExamSession.SessionStatus.COMPLETED:
            return True
        return obj.session.is_tutor_mode and obj.selected_option_id is not None

    def get_options(self, obj):
        serializer_cls = (
            QuestionOptionReviewSerializer
            if self._should_reveal(obj)
            else QuestionOptionPublicSerializer
        )
        return serializer_cls(obj.question.options.all(), many=True).data

    def get_is_bookmarked(self, obj):
        bookmarked_ids = self.context.get("bookmarked_ids", set())
        return obj.question_id in bookmarked_ids

    def get_explanation(self, obj):
        return obj.question.explanation if self._should_reveal(obj) else None

    def get_reference(self, obj):
        return obj.question.reference if self._should_reveal(obj) else None

    def get_revealed_is_correct(self, obj):
        return obj.is_correct if self._should_reveal(obj) else None


class ExamSessionDetailSerializer(ExamSessionSummarySerializer):
    items = serializers.SerializerMethodField()

    class Meta(ExamSessionSummarySerializer.Meta):
        fields = ExamSessionSummarySerializer.Meta.fields + ("config_json", "items")

    def get_items(self, obj):
        request = self.context.get("request")
        bookmarked_ids = set()
        if request and request.user.is_authenticated:
            bookmarked_ids = set(
                Bookmark.objects.filter(user=request.user).values_list(
                    "question_id", flat=True
                )
            )
        items = obj.items.select_related("question", "selected_option").prefetch_related(
            "question__options"
        )
        ctx = {**self.context, "bookmarked_ids": bookmarked_ids}
        return SessionQuestionSerializer(items, many=True, context=ctx).data


class SessionCreateSerializer(serializers.Serializer):
    session_type = serializers.ChoiceField(
        choices=[
            ExamSession.SessionType.PRACTICE_TUTOR,
            ExamSession.SessionType.PRACTICE_TIMED,
            ExamSession.SessionType.MOCK_EXAM,
            ExamSession.SessionType.INCORRECT_REVISION,
            ExamSession.SessionType.BOOKMARK_REVIEW,
        ],
        default=ExamSession.SessionType.PRACTICE_TUTOR,
    )
    title = serializers.CharField(max_length=200, required=False, allow_blank=True)
    exam_id = serializers.IntegerField(required=False, allow_null=True)
    subject_ids = serializers.ListField(
        child=serializers.IntegerField(), required=False, default=list
    )
    system_ids = serializers.ListField(
        child=serializers.IntegerField(), required=False, default=list
    )
    topic_ids = serializers.ListField(
        child=serializers.IntegerField(), required=False, default=list
    )
    pool = serializers.ChoiceField(
        choices=["all", "unattempted", "incorrect", "bookmarked"], default="all"
    )
    question_count = serializers.IntegerField(min_value=1, max_value=200, default=15)
    duration_minutes = serializers.IntegerField(
        min_value=1, max_value=360, required=False, allow_null=True
    )
    mock_preset_id = serializers.UUIDField(required=False, allow_null=True)


class AnswerSubmitSerializer(serializers.Serializer):
    session_question_id = serializers.UUIDField()
    option_id = serializers.UUIDField()
    time_spent_seconds = serializers.IntegerField(min_value=0, required=False, default=0)


class ProgressPatchSerializer(serializers.Serializer):
    elapsed_seconds = serializers.IntegerField(min_value=0, required=False)
    current_index = serializers.IntegerField(min_value=0, required=False)
    flag_session_question_id = serializers.UUIDField(required=False)
    is_flagged = serializers.BooleanField(required=False)


class BookmarkSerializer(serializers.ModelSerializer):
    question_id = serializers.UUIDField(source="question.id", read_only=True)
    public_code = serializers.CharField(source="question.public_code", read_only=True)
    stem = serializers.CharField(source="question.stem", read_only=True)
    explanation = serializers.CharField(source="question.explanation", read_only=True)
    reference = serializers.CharField(source="question.reference", read_only=True)
    options = QuestionOptionReviewSerializer(
        source="question.options", many=True, read_only=True
    )
    subjects = serializers.SlugRelatedField(
        source="question.subjects", many=True, read_only=True, slug_field="name"
    )

    class Meta:
        model = Bookmark
        fields = (
            "id",
            "question_id",
            "public_code",
            "stem",
            "explanation",
            "reference",
            "options",
            "subjects",
            "created_at",
        )
