from rest_framework import serializers

from apps.content.models import PublishStatus
from .models import Exam, Subject, System, Topic


class ExamSerializer(serializers.ModelSerializer):
    question_count = serializers.SerializerMethodField()

    class Meta:
        model = Exam
        fields = ("id", "name", "code", "description", "question_count")

    def get_question_count(self, obj):
        return obj.questions.filter(status=PublishStatus.PUBLISHED).count()


class SubjectSerializer(serializers.ModelSerializer):
    question_count = serializers.SerializerMethodField()
    theory_count = serializers.SerializerMethodField()

    class Meta:
        model = Subject
        fields = ("id", "name", "slug", "description", "question_count", "theory_count")

    def get_question_count(self, obj):
        return obj.questions.filter(status=PublishStatus.PUBLISHED).count()

    def get_theory_count(self, obj):
        return obj.theory_articles.filter(status=PublishStatus.PUBLISHED).count()


class SystemSerializer(serializers.ModelSerializer):
    question_count = serializers.SerializerMethodField()

    class Meta:
        model = System
        fields = ("id", "name", "slug", "description", "question_count")

    def get_question_count(self, obj):
        return obj.questions.filter(status=PublishStatus.PUBLISHED).count()


class TopicSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    system_name = serializers.CharField(source="system.name", read_only=True)
    question_count = serializers.SerializerMethodField()

    class Meta:
        model = Topic
        fields = (
            "id",
            "name",
            "slug",
            "subject",
            "subject_name",
            "system",
            "system_name",
            "question_count",
        )

    def get_question_count(self, obj):
        return obj.questions.filter(status=PublishStatus.PUBLISHED).count()
