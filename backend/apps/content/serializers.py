from rest_framework import serializers

from apps.practice.models import ExamSession
from .models import (
    MockExamPreset,
    PastPaper,
    PublishStatus,
    QuestionOption,
    TheoryArticle,
    TheorySection,
)


class QuestionOptionPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuestionOption
        fields = ("id", "label", "text", "image", "display_order")


class QuestionOptionReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuestionOption
        fields = ("id", "label", "text", "image", "display_order", "is_correct")


class PastPaperListSerializer(serializers.ModelSerializer):
    exam_code = serializers.CharField(source="exam.code", read_only=True)
    exam_name = serializers.CharField(source="exam.name", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True, default=None)
    question_count = serializers.SerializerMethodField()
    user_attempt_count = serializers.SerializerMethodField()
    best_score_percent = serializers.SerializerMethodField()

    class Meta:
        model = PastPaper
        fields = (
            "id",
            "title",
            "exam",
            "exam_code",
            "exam_name",
            "subject",
            "subject_name",
            "year",
            "duration_minutes",
            "question_count",
            "user_attempt_count",
            "best_score_percent",
        )

    def get_question_count(self, obj):
        return obj.paper_questions.filter(
            question__status=PublishStatus.PUBLISHED
        ).count()

    def get_user_attempt_count(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return 0
        return ExamSession.objects.filter(
            user=request.user,
            past_paper=obj,
            status=ExamSession.SessionStatus.COMPLETED,
        ).count()

    def get_best_score_percent(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        best = (
            ExamSession.objects.filter(
                user=request.user,
                past_paper=obj,
                status=ExamSession.SessionStatus.COMPLETED,
            )
            .order_by("-score_percent")
            .values_list("score_percent", flat=True)
            .first()
        )
        return float(best) if best is not None else None


class PastPaperAttemptBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamSession
        fields = (
            "id",
            "status",
            "score_percent",
            "correct_count",
            "total_questions",
            "started_at",
            "completed_at",
        )


class PastPaperDetailSerializer(PastPaperListSerializer):
    previous_attempts = serializers.SerializerMethodField()

    class Meta(PastPaperListSerializer.Meta):
        fields = PastPaperListSerializer.Meta.fields + ("instructions", "previous_attempts")

    def get_previous_attempts(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return []
        sessions = ExamSession.objects.filter(
            user=request.user, past_paper=obj
        ).order_by("-started_at")[:10]
        return PastPaperAttemptBriefSerializer(sessions, many=True).data


class MockExamPresetSerializer(serializers.ModelSerializer):
    exam_code = serializers.CharField(source="exam.code", read_only=True, default=None)
    subject_names = serializers.SlugRelatedField(
        source="subjects", many=True, read_only=True, slug_field="name"
    )
    system_names = serializers.SlugRelatedField(
        source="systems", many=True, read_only=True, slug_field="name"
    )

    class Meta:
        model = MockExamPreset
        fields = (
            "id",
            "title",
            "description",
            "exam",
            "exam_code",
            "subject_names",
            "system_names",
            "question_count",
            "duration_minutes",
        )


class TheorySectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TheorySection
        fields = ("id", "order", "section_type", "heading", "body", "image", "caption")


class TheoryArticleListSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    system_name = serializers.CharField(source="system.name", read_only=True, default=None)
    topic_name = serializers.CharField(source="topic.name", read_only=True, default=None)
    linked_question_count = serializers.SerializerMethodField()

    class Meta:
        model = TheoryArticle
        fields = (
            "id",
            "title",
            "slug",
            "summary",
            "subject",
            "subject_name",
            "system",
            "system_name",
            "topic",
            "topic_name",
            "linked_question_count",
            "updated_at",
        )

    def get_linked_question_count(self, obj):
        return obj.linked_questions.filter(status=PublishStatus.PUBLISHED).count()


class TheoryArticleDetailSerializer(TheoryArticleListSerializer):
    sections = TheorySectionSerializer(many=True, read_only=True)

    class Meta(TheoryArticleListSerializer.Meta):
        fields = TheoryArticleListSerializer.Meta.fields + ("sections",)
