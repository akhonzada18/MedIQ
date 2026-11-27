from decimal import Decimal
import random

from django.db import transaction
from django.utils import timezone

from apps.content.models import PublishStatus, Question
from .models import Bookmark, ExamSession, SessionQuestion


def get_incorrect_question_ids(user) -> set:
    """Return question IDs whose most recent answered attempt by the user was incorrect."""
    answered = (
        SessionQuestion.objects.filter(
            session__user=user,
            selected_option__isnull=False,
        )
        .order_by("question_id", "-answered_at")
        .values("question_id", "is_correct")
    )
    latest_by_question: dict = {}
    for row in answered:
        qid = row["question_id"]
        if qid not in latest_by_question:
            latest_by_question[qid] = row["is_correct"]
    return {qid for qid, is_correct in latest_by_question.items() if is_correct is False}


def filter_published_questions(
    user,
    *,
    exam_id=None,
    subject_ids=None,
    system_ids=None,
    topic_ids=None,
    pool: str = "all",
):
    qs = Question.objects.filter(status=PublishStatus.PUBLISHED).distinct()
    if exam_id:
        qs = qs.filter(exams__id=exam_id)
    if subject_ids:
        qs = qs.filter(subjects__id__in=subject_ids)
    if system_ids:
        qs = qs.filter(systems__id__in=system_ids)
    if topic_ids:
        qs = qs.filter(topics__id__in=topic_ids)

    if pool == "unattempted":
        attempted_ids = SessionQuestion.objects.filter(
            session__user=user, selected_option__isnull=False
        ).values_list("question_id", flat=True)
        qs = qs.exclude(id__in=attempted_ids)
    elif pool == "incorrect":
        incorrect_ids = get_incorrect_question_ids(user)
        qs = qs.filter(id__in=incorrect_ids)
    elif pool == "bookmarked":
        bookmarked_ids = Bookmark.objects.filter(user=user).values_list(
            "question_id", flat=True
        )
        qs = qs.filter(id__in=bookmarked_ids)

    return qs.distinct()


@transaction.atomic
def create_exam_session(
    *,
    user,
    session_type: str,
    title: str,
    questions: list[Question],
    time_limit_seconds: int | None = None,
    past_paper=None,
    mock_preset=None,
    config_json: dict | None = None,
    shuffle: bool = False,
) -> ExamSession:
    ordered_questions = list(questions)
    if shuffle:
        random.shuffle(ordered_questions)

    session = ExamSession.objects.create(
        user=user,
        session_type=session_type,
        title=title,
        past_paper=past_paper,
        mock_preset=mock_preset,
        config_json=config_json or {},
        time_limit_seconds=time_limit_seconds,
        total_questions=len(ordered_questions),
        unanswered_count=len(ordered_questions),
    )

    SessionQuestion.objects.bulk_create(
        [
            SessionQuestion(session=session, question=q, order=idx)
            for idx, q in enumerate(ordered_questions, start=1)
        ]
    )
    return session


@transaction.atomic
def grade_and_complete_session(session: ExamSession) -> ExamSession:
    items = list(session.items.select_related("selected_option"))
    total = len(items)
    correct = sum(1 for item in items if item.is_correct is True)
    incorrect = sum(1 for item in items if item.is_correct is False)
    unanswered = total - correct - incorrect
    score = (
        (Decimal(correct) * Decimal(100) / Decimal(total)).quantize(Decimal("0.01"))
        if total > 0
        else Decimal("0.00")
    )

    session.total_questions = total
    session.correct_count = correct
    session.incorrect_count = incorrect
    session.unanswered_count = unanswered
    session.score_percent = score
    session.status = ExamSession.SessionStatus.COMPLETED
    session.completed_at = timezone.now()
    session.save()
    return session
