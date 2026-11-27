from django.contrib import admin

from .models import Bookmark, ExamSession, SessionQuestion


class SessionQuestionInline(admin.TabularInline):
    model = SessionQuestion
    extra = 0
    readonly_fields = ("order", "question", "selected_option", "is_correct", "is_flagged")


@admin.register(ExamSession)
class ExamSessionAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "user",
        "session_type",
        "status",
        "score_percent",
        "total_questions",
        "last_activity_at",
    )
    list_filter = ("session_type", "status")
    search_fields = ("title", "user__email")
    inlines = (SessionQuestionInline,)


@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ("user", "question", "created_at")
    search_fields = ("user__email", "question__public_code")
