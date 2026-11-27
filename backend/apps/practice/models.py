import uuid
from django.conf import settings
from django.db import models


class ExamSession(models.Model):
    class SessionType(models.TextChoices):
        PRACTICE_TUTOR = "PRACTICE_TUTOR", "Practice (Tutor Mode)"
        PRACTICE_TIMED = "PRACTICE_TIMED", "Practice (Timed Mode)"
        PAST_PAPER = "PAST_PAPER", "Past Paper"
        MOCK_EXAM = "MOCK_EXAM", "Mock Exam"
        INCORRECT_REVISION = "INCORRECT_REVISION", "Incorrect Revision"
        BOOKMARK_REVIEW = "BOOKMARK_REVIEW", "Bookmark Review"

    class SessionStatus(models.TextChoices):
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        ABANDONED = "ABANDONED", "Abandoned"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="exam_sessions",
    )
    session_type = models.CharField(
        max_length=24, choices=SessionType.choices, db_index=True
    )
    title = models.CharField(max_length=200)
    past_paper = models.ForeignKey(
        "content.PastPaper",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sessions",
    )
    mock_preset = models.ForeignKey(
        "content.MockExamPreset",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sessions",
    )
    config_json = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=16,
        choices=SessionStatus.choices,
        default=SessionStatus.IN_PROGRESS,
        db_index=True,
    )
    time_limit_seconds = models.PositiveIntegerField(null=True, blank=True)
    elapsed_seconds = models.PositiveIntegerField(default=0)
    current_index = models.PositiveIntegerField(default=0)

    total_questions = models.PositiveIntegerField(default=0)
    correct_count = models.PositiveIntegerField(default=0)
    incorrect_count = models.PositiveIntegerField(default=0)
    unanswered_count = models.PositiveIntegerField(default=0)
    score_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    started_at = models.DateTimeField(auto_now_add=True)
    last_activity_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-last_activity_at"]

    @property
    def is_tutor_mode(self) -> bool:
        return self.session_type in (
            self.SessionType.PRACTICE_TUTOR,
            self.SessionType.INCORRECT_REVISION,
            self.SessionType.BOOKMARK_REVIEW,
        )

    def __str__(self):
        return f"{self.title} ({self.user.email} - {self.status})"


class SessionQuestion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(
        ExamSession, on_delete=models.CASCADE, related_name="items"
    )
    question = models.ForeignKey(
        "content.Question",
        on_delete=models.CASCADE,
        related_name="session_items",
    )
    order = models.PositiveIntegerField()
    selected_option = models.ForeignKey(
        "content.QuestionOption",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="selected_in_sessions",
    )
    is_correct = models.BooleanField(null=True, blank=True)
    is_flagged = models.BooleanField(default=False)
    time_spent_seconds = models.PositiveIntegerField(default=0)
    answered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "question"], name="unique_question_per_session"
            ),
            models.UniqueConstraint(
                fields=["session", "order"], name="unique_order_per_session"
            ),
        ]

    def __str__(self):
        return f"{self.session_id} #{self.order} ({self.question.public_code})"


class Bookmark(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookmarks",
    )
    question = models.ForeignKey(
        "content.Question",
        on_delete=models.CASCADE,
        related_name="bookmarks",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "question"], name="unique_user_question_bookmark"
            )
        ]

    def __str__(self):
        return f"Bookmark({self.user.email} -> {self.question.public_code})"
