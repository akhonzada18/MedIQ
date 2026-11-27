import hashlib
import re
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class PublishStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    NEEDS_REVIEW = "NEEDS_REVIEW", "Needs Review"
    APPROVED = "APPROVED", "Approved"
    PUBLISHED = "PUBLISHED", "Published"


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").strip().lower())


def compute_question_hash(stem: str, option_texts: list[str] | None = None) -> str:
    parts = [normalize_text(stem)]
    if option_texts:
        parts.extend(sorted(normalize_text(t) for t in option_texts if normalize_text(t)))
    payload = "||".join(parts)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class PublishableMixin(models.Model):
    status = models.CharField(
        max_length=20,
        choices=PublishStatus.choices,
        default=PublishStatus.DRAFT,
        db_index=True,
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    def _validate_publish_transition(self):
        if self.status != PublishStatus.PUBLISHED:
            return
        if not self.pk:
            raise ValidationError(
                "Content must be saved as Approved before it can be Published."
            )
        previous = (
            type(self).objects.filter(pk=self.pk).values_list("status", flat=True).first()
        )
        if previous not in (PublishStatus.APPROVED, PublishStatus.PUBLISHED):
            raise ValidationError(
                f"Only Approved content can be published (current status: {previous or 'NEW'})."
            )

    def clean(self):
        super().clean()
        self._validate_publish_transition()

    def save(self, *args, **kwargs):
        now = timezone.now()
        if self.status == PublishStatus.APPROVED and not self.approved_at:
            self.approved_at = now
        if self.status == PublishStatus.PUBLISHED and not self.published_at:
            self.published_at = now
        super().save(*args, **kwargs)


class ContentSource(models.Model):
    class SourceType(models.TextChoices):
        HANDWRITTEN_NOTE = "HANDWRITTEN_NOTE", "Handwritten Note"
        TEXT_MCQ = "TEXT_MCQ", "Text-based MCQ"
        WHATSAPP_MESSAGE = "WHATSAPP_MESSAGE", "WhatsApp / Message"
        PAST_PAPER = "PAST_PAPER", "Past Examination Paper"
        PDF_DOCUMENT = "PDF_DOCUMENT", "Document / PDF"
        MANUAL = "MANUAL", "Manual Entry"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    source_type = models.CharField(
        max_length=32, choices=SourceType.choices, default=SourceType.MANUAL
    )
    origin_reference = models.CharField(
        max_length=255,
        blank=True,
        help_text="Original book, university paper, WhatsApp group/date, or note author.",
    )
    raw_file = models.FileField(upload_to="sources/", null=True, blank=True)
    raw_notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="uploaded_sources",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.get_source_type_display()})"


class ImportBatch(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.ForeignKey(
        ContentSource, on_delete=models.PROTECT, related_name="import_batches"
    )
    uploaded_file = models.FileField(upload_to="imports/", null=True, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="import_batches",
    )
    total_rows = models.PositiveIntegerField(default=0)
    created_count = models.PositiveIntegerField(default=0)
    duplicate_skipped_count = models.PositiveIntegerField(default=0)
    flagged_review_count = models.PositiveIntegerField(default=0)
    error_count = models.PositiveIntegerField(default=0)
    report_json = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Import {str(self.id)[:8]} ({self.created_count}/{self.total_rows} created)"


class Question(PublishableMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    public_code = models.CharField(
        max_length=20, unique=True, editable=False, blank=True
    )
    stem = models.TextField()
    stem_image = models.ImageField(upload_to="questions/", null=True, blank=True)
    normalized_hash = models.CharField(max_length=64, db_index=True, blank=True)
    explanation = models.TextField(blank=True)
    reference = models.TextField(blank=True)

    source = models.ForeignKey(
        ContentSource,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="questions",
    )
    raw_source_excerpt = models.TextField(blank=True)
    import_batch = models.ForeignKey(
        ImportBatch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="questions",
    )

    exams = models.ManyToManyField("taxonomy.Exam", blank=True, related_name="questions")
    subjects = models.ManyToManyField(
        "taxonomy.Subject", blank=True, related_name="questions"
    )
    systems = models.ManyToManyField(
        "taxonomy.System", blank=True, related_name="questions"
    )
    topics = models.ManyToManyField(
        "taxonomy.Topic", blank=True, related_name="questions"
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_questions",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_questions",
    )

    class Meta:
        ordering = ["-created_at"]

    def _generate_public_code(self) -> str:
        last_code = (
            Question.objects.exclude(public_code="")
            .order_by("-public_code")
            .values_list("public_code", flat=True)
            .first()
        )
        next_num = 1
        if last_code and last_code.startswith("MIQ-"):
            try:
                next_num = int(last_code.split("-")[1]) + 1
            except (IndexError, ValueError):
                next_num = Question.objects.count() + 1
        while Question.objects.filter(public_code=f"MIQ-{next_num:06d}").exists():
            next_num += 1
        return f"MIQ-{next_num:06d}"

    def recompute_hash(self, save: bool = True) -> str:
        option_texts = list(self.options.values_list("text", flat=True)) if self.pk else []
        new_hash = compute_question_hash(self.stem, option_texts)
        self.normalized_hash = new_hash
        if save and self.pk:
            Question.objects.filter(pk=self.pk).update(normalized_hash=new_hash)
        return new_hash

    def clean(self):
        super().clean()
        if self.status == PublishStatus.PUBLISHED and self.pk:
            options = list(self.options.all())
            if len(options) < 2:
                raise ValidationError(
                    "A question must have at least 2 options before publishing."
                )
            if not any(opt.is_correct for opt in options):
                raise ValidationError(
                    "A question must have a marked correct answer before publishing."
                )

    def save(self, *args, **kwargs):
        if not self.public_code:
            self.public_code = self._generate_public_code()
        if not self.normalized_hash:
            self.normalized_hash = compute_question_hash(self.stem)
        super().save(*args, **kwargs)

    def __str__(self):
        preview = (self.stem[:65] + "...") if len(self.stem) > 65 else self.stem
        return f"[{self.public_code}] {preview}"


class QuestionOption(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="options"
    )
    label = models.CharField(max_length=8, help_text="e.g. A, B, C, D, E")
    text = models.TextField()
    image = models.ImageField(upload_to="question_options/", null=True, blank=True)
    is_correct = models.BooleanField(default=False)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "label"]

    def __str__(self):
        mark = " ✓" if self.is_correct else ""
        return f"{self.label}. {self.text[:50]}{mark}"


class PastPaper(PublishableMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    exam = models.ForeignKey(
        "taxonomy.Exam", on_delete=models.PROTECT, related_name="past_papers"
    )
    subject = models.ForeignKey(
        "taxonomy.Subject",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="past_papers",
    )
    year = models.PositiveSmallIntegerField()
    duration_minutes = models.PositiveIntegerField(default=60)
    instructions = models.TextField(blank=True)
    source = models.ForeignKey(
        ContentSource,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="past_papers",
    )

    class Meta:
        ordering = ["-year", "title"]

    def __str__(self):
        return f"{self.exam.code} {self.year} — {self.title}"


class PastPaperQuestion(models.Model):
    past_paper = models.ForeignKey(
        PastPaper, on_delete=models.CASCADE, related_name="paper_questions"
    )
    question = models.ForeignKey(
        Question, on_delete=models.PROTECT, related_name="paper_links"
    )
    question_number = models.PositiveIntegerField()

    class Meta:
        ordering = ["question_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["past_paper", "question"],
                name="unique_question_per_past_paper",
            ),
            models.UniqueConstraint(
                fields=["past_paper", "question_number"],
                name="unique_number_per_past_paper",
            ),
        ]

    def __str__(self):
        return f"{self.past_paper} Q#{self.question_number} ({self.question.public_code})"


class MockExamPreset(PublishableMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    exam = models.ForeignKey(
        "taxonomy.Exam",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mock_presets",
    )
    subjects = models.ManyToManyField(
        "taxonomy.Subject", blank=True, related_name="mock_presets"
    )
    systems = models.ManyToManyField(
        "taxonomy.System", blank=True, related_name="mock_presets"
    )
    question_count = models.PositiveIntegerField(default=25)
    duration_minutes = models.PositiveIntegerField(default=30)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} ({self.question_count} Qs / {self.duration_minutes}m)"


class TheoryArticle(PublishableMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=220)
    slug = models.SlugField(max_length=240, unique=True, blank=True)
    summary = models.TextField(blank=True)
    subject = models.ForeignKey(
        "taxonomy.Subject", on_delete=models.PROTECT, related_name="theory_articles"
    )
    system = models.ForeignKey(
        "taxonomy.System",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="theory_articles",
    )
    topic = models.ForeignKey(
        "taxonomy.Topic",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="theory_articles",
    )
    linked_questions = models.ManyToManyField(
        Question, blank=True, related_name="theory_articles"
    )
    source = models.ForeignKey(
        ContentSource,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="theory_articles",
    )

    class Meta:
        ordering = ["subject__display_order", "title"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:220]
            candidate = base
            counter = 1
            while TheoryArticle.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                counter += 1
                candidate = f"{base}-{counter}"
            self.slug = candidate
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class TheorySection(models.Model):
    class SectionType(models.TextChoices):
        HEADING = "HEADING", "Heading"
        PARAGRAPH = "PARAGRAPH", "Paragraph"
        BULLET_LIST = "BULLET_LIST", "Bullet List"
        CALLOUT = "CALLOUT", "High-Yield Callout"
        IMAGE_DIAGRAM = "IMAGE_DIAGRAM", "Image / Diagram"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    article = models.ForeignKey(
        TheoryArticle, on_delete=models.CASCADE, related_name="sections"
    )
    order = models.PositiveIntegerField(default=0)
    section_type = models.CharField(
        max_length=20, choices=SectionType.choices, default=SectionType.PARAGRAPH
    )
    heading = models.CharField(max_length=200, blank=True)
    body = models.TextField(blank=True)
    image = models.ImageField(upload_to="theory_diagrams/", null=True, blank=True)
    caption = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.article.title} #{self.order} ({self.section_type})"
