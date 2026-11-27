import csv

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import path
from django.utils import timezone

from apps.ingestion.importer import TEMPLATE_HEADERS, import_mcqs_from_file

from .models import (
    ContentSource,
    ImportBatch,
    MockExamPreset,
    PastPaper,
    PastPaperQuestion,
    PublishStatus,
    Question,
    QuestionOption,
    TheoryArticle,
    TheorySection,
)


class BulkMCQImportForm(forms.Form):
    source = forms.ModelChoiceField(
        queryset=ContentSource.objects.all(),
        required=False,
        help_text="Select an existing content source, or fill in a new source title below.",
    )
    new_source_title = forms.CharField(
        max_length=200,
        required=False,
        help_text="Creates a new ContentSource if no existing source is selected.",
    )
    new_source_type = forms.ChoiceField(
        choices=ContentSource.SourceType.choices,
        required=False,
        initial=ContentSource.SourceType.TEXT_MCQ,
    )
    file = forms.FileField(help_text="Upload a .csv or .xlsx file using the Med IQ template.")

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("source") and not cleaned.get("new_source_title"):
            raise forms.ValidationError(
                "Select an existing ContentSource or provide a New Source Title."
            )
        return cleaned


class PublishWorkflowActionsMixin:
    actions = ["mark_needs_review", "mark_approved", "mark_published"]

    @admin.action(description="Move selected to Needs Review")
    def mark_needs_review(self, request, queryset):
        updated = queryset.update(status=PublishStatus.NEEDS_REVIEW)
        self.message_user(request, f"{updated} item(s) moved to Needs Review.")

    @admin.action(description="Approve selected items")
    def mark_approved(self, request, queryset):
        now = timezone.now()
        count = 0
        for obj in queryset:
            obj.status = PublishStatus.APPROVED
            obj.approved_at = now
            if hasattr(obj, "reviewed_by"):
                obj.reviewed_by = request.user
            obj.save()
            count += 1
        self.message_user(request, f"{count} item(s) approved.")

    @admin.action(description="Publish selected (Approved items only)")
    def mark_published(self, request, queryset):
        published = 0
        skipped = 0
        for obj in queryset:
            if obj.status != PublishStatus.APPROVED:
                skipped += 1
                continue
            obj.status = PublishStatus.PUBLISHED
            try:
                obj.full_clean()
                obj.save()
                published += 1
            except ValidationError as exc:
                skipped += 1
                self.message_user(
                    request,
                    f"Could not publish {obj}: {'; '.join(exc.messages)}",
                    level=messages.WARNING,
                )
        if published:
            self.message_user(request, f"{published} item(s) published.")
        if skipped:
            self.message_user(
                request,
                f"{skipped} item(s) skipped (must be Approved and valid before publishing).",
                level=messages.WARNING,
            )


class QuestionOptionInline(admin.TabularInline):
    model = QuestionOption
    extra = 4
    fields = ("display_order", "label", "text", "image", "is_correct")


@admin.register(ContentSource)
class ContentSourceAdmin(admin.ModelAdmin):
    list_display = ("title", "source_type", "origin_reference", "uploaded_by", "created_at")
    list_filter = ("source_type", "created_at")
    search_fields = ("title", "origin_reference", "raw_notes")


@admin.register(ImportBatch)
class ImportBatchAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "source",
        "total_rows",
        "created_count",
        "duplicate_skipped_count",
        "flagged_review_count",
        "error_count",
        "created_at",
    )
    list_filter = ("created_at",)
    readonly_fields = (
        "source",
        "uploaded_file",
        "uploaded_by",
        "total_rows",
        "created_count",
        "duplicate_skipped_count",
        "flagged_review_count",
        "error_count",
        "report_json",
        "created_at",
    )


@admin.register(Question)
class QuestionAdmin(PublishWorkflowActionsMixin, admin.ModelAdmin):
    change_list_template = "admin/content/question/change_list.html"
    list_display = ("public_code", "short_stem", "status", "source", "updated_at")
    list_filter = ("status", "exams", "subjects", "systems", "source__source_type")
    search_fields = ("public_code", "stem", "explanation", "reference")
    filter_horizontal = ("exams", "subjects", "systems", "topics")
    readonly_fields = ("id", "public_code", "normalized_hash", "approved_at", "published_at")
    inlines = (QuestionOptionInline,)

    def short_stem(self, obj):
        return (obj.stem[:80] + "...") if len(obj.stem) > 80 else obj.stem

    short_stem.short_description = "Question Stem"

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        question = form.instance
        new_hash = question.recompute_hash(save=True)
        dup_exists = (
            Question.objects.filter(normalized_hash=new_hash)
            .exclude(pk=question.pk)
            .exists()
        )
        if dup_exists:
            self.message_user(
                request,
                f"Warning: {question.public_code} matches an existing question's normalized content hash.",
                level=messages.WARNING,
            )

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "import-mcqs/",
                self.admin_site.admin_view(self.import_mcqs_view),
                name="content_question_import",
            ),
            path(
                "import-template/",
                self.admin_site.admin_view(self.download_template_view),
                name="content_question_import_template",
            ),
        ]
        return custom + urls

    def download_template_view(self, request):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="mediq_mcq_template.csv"'
        writer = csv.writer(response)
        writer.writerow(TEMPLATE_HEADERS)
        writer.writerow(
            [
                "A 62-year-old patient presents with exertional dyspnea and a harsh systolic ejection murmur radiating to the carotids. What is the most likely diagnosis?",
                "Aortic stenosis",
                "Mitral regurgitation",
                "Aortic regurgitation",
                "Tricuspid stenosis",
                "",
                "A",
                "Crescendo-decrescendo systolic murmur at the right upper sternal border radiating to the carotids is classic for aortic stenosis.",
                "Harrison's Principles of Internal Medicine (Valvular Heart Disease)",
                "MBBS,USMLE",
                "Medicine",
                "Cardiovascular",
                "Valvular Heart Disease",
                "Sample template row",
            ]
        )
        return response

    def import_mcqs_view(self, request):
        if request.method == "POST":
            form = BulkMCQImportForm(request.POST, request.FILES)
            if form.is_valid():
                source = form.cleaned_data["source"]
                if not source:
                    source = ContentSource.objects.create(
                        title=form.cleaned_data["new_source_title"],
                        source_type=form.cleaned_data["new_source_type"]
                        or ContentSource.SourceType.TEXT_MCQ,
                        uploaded_by=request.user,
                    )
                batch = import_mcqs_from_file(
                    uploaded_file=form.cleaned_data["file"],
                    source=source,
                    uploaded_by=request.user,
                )
                self.message_user(
                    request,
                    f"Import complete: {batch.created_count} created, "
                    f"{batch.duplicate_skipped_count} duplicates skipped, "
                    f"{batch.flagged_review_count} flagged for review, "
                    f"{batch.error_count} errors.",
                )
                return redirect(f"/admin/content/importbatch/{batch.pk}/change/")
        else:
            form = BulkMCQImportForm()

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "form": form,
            "title": "Bulk Import MCQs (CSV / Excel)",
        }
        return render(request, "admin/content/question/import_mcqs.html", context)


class PastPaperQuestionInline(admin.TabularInline):
    model = PastPaperQuestion
    extra = 3
    autocomplete_fields = ("question",)


@admin.register(PastPaper)
class PastPaperAdmin(PublishWorkflowActionsMixin, admin.ModelAdmin):
    list_display = ("title", "exam", "year", "subject", "duration_minutes", "status")
    list_filter = ("status", "exam", "year", "subject")
    search_fields = ("title",)
    inlines = (PastPaperQuestionInline,)


@admin.register(MockExamPreset)
class MockExamPresetAdmin(PublishWorkflowActionsMixin, admin.ModelAdmin):
    list_display = ("title", "exam", "question_count", "duration_minutes", "status")
    list_filter = ("status", "exam")
    filter_horizontal = ("subjects", "systems")


class TheorySectionInline(admin.StackedInline):
    model = TheorySection
    extra = 2
    fields = ("order", "section_type", "heading", "body", "image", "caption")


@admin.register(TheoryArticle)
class TheoryArticleAdmin(PublishWorkflowActionsMixin, admin.ModelAdmin):
    list_display = ("title", "subject", "system", "topic", "status", "updated_at")
    list_filter = ("status", "subject", "system")
    search_fields = ("title", "summary")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("linked_questions",)
    inlines = (TheorySectionInline,)
