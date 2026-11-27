import csv
import io
from typing import Iterable

from django.db import transaction
from openpyxl import load_workbook

from apps.content.models import (
    ContentSource,
    ImportBatch,
    PublishStatus,
    Question,
    QuestionOption,
    compute_question_hash,
)
from apps.taxonomy.models import Exam, Subject, System, Topic

TEMPLATE_HEADERS = [
    "stem",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "option_e",
    "correct_option",
    "explanation",
    "reference",
    "exams",
    "subjects",
    "systems",
    "topics",
    "raw_source_excerpt",
]

OPTION_COLUMNS = [
    ("A", "option_a"),
    ("B", "option_b"),
    ("C", "option_c"),
    ("D", "option_d"),
    ("E", "option_e"),
    ("F", "option_f"),
]


def _split_tags(raw: str) -> list[str]:
    if not raw:
        return []
    normalized = str(raw).replace(";", ",")
    return [part.strip() for part in normalized.split(",") if part.strip()]


def _iter_rows_from_file(uploaded_file) -> Iterable[tuple[int, dict[str, str]]]:
    filename = (getattr(uploaded_file, "name", "") or "").lower()
    uploaded_file.seek(0)

    if filename.endswith(".xlsx") or filename.endswith(".xlsm"):
        wb = load_workbook(uploaded_file, read_only=True, data_only=True)
        ws = wb.active
        rows = ws.iter_rows(values_only=True)
        headers = [
            str(cell).strip().lower() if cell is not None else ""
            for cell in next(rows, [])
        ]
        for idx, values in enumerate(rows, start=2):
            row = {
                headers[i]: ("" if values[i] is None else str(values[i]).strip())
                for i in range(min(len(headers), len(values)))
                if headers[i]
            }
            yield idx, row
        wb.close()
        return

    raw_bytes = uploaded_file.read()
    text = raw_bytes.decode("utf-8-sig") if isinstance(raw_bytes, bytes) else str(raw_bytes)
    reader = csv.DictReader(io.StringIO(text))
    for idx, raw_row in enumerate(reader, start=2):
        row = {
            (k or "").strip().lower(): ("" if v is None else str(v).strip())
            for k, v in raw_row.items()
            if k
        }
        yield idx, row


def _resolve_exams(tags: list[str]) -> list[Exam]:
    results = []
    for tag in tags:
        exam = (
            Exam.objects.filter(code__iexact=tag).first()
            or Exam.objects.filter(name__iexact=tag).first()
        )
        if exam:
            results.append(exam)
    return results


def _resolve_named(model_cls, tags: list[str]):
    results = []
    for tag in tags:
        obj = model_cls.objects.filter(name__iexact=tag).first()
        if not obj:
            obj = model_cls.objects.create(name=tag)
        results.append(obj)
    return results


@transaction.atomic
def import_mcqs_from_file(
    uploaded_file,
    source: ContentSource,
    uploaded_by=None,
) -> ImportBatch:
    """Import MCQs from CSV or XLSX while preserving provenance and avoiding fabrication.

    - Never auto-fills missing correct answers, explanations, or references.
    - Never auto-publishes imported questions (saved as DRAFT or NEEDS_REVIEW).
    - Skips exact duplicates based on normalized stem + sorted option texts.
    """
    batch = ImportBatch.objects.create(
        source=source,
        uploaded_file=uploaded_file,
        uploaded_by=uploaded_by,
    )

    seen_hashes = set(
        Question.objects.exclude(normalized_hash="").values_list(
            "normalized_hash", flat=True
        )
    )
    report: list[dict] = []
    total_rows = 0
    created_count = 0
    duplicate_skipped_count = 0
    flagged_review_count = 0
    error_count = 0

    for row_num, row in _iter_rows_from_file(uploaded_file):
        if not any(row.values()):
            continue
        total_rows += 1

        stem = row.get("stem", "").strip()
        if not stem:
            error_count += 1
            report.append({"row": row_num, "status": "error", "reason": "Missing stem."})
            continue

        options_data = []
        for order_idx, (label, col) in enumerate(OPTION_COLUMNS, start=1):
            text = row.get(col, "").strip()
            if text:
                options_data.append((label, text, order_idx))

        if len(options_data) < 2:
            error_count += 1
            report.append(
                {
                    "row": row_num,
                    "status": "error",
                    "reason": "At least 2 options are required.",
                }
            )
            continue

        q_hash = compute_question_hash(stem, [opt[1] for opt in options_data])
        if q_hash in seen_hashes:
            duplicate_skipped_count += 1
            report.append(
                {
                    "row": row_num,
                    "status": "duplicate_skipped",
                    "reason": "Exact duplicate detected by normalized hash.",
                }
            )
            continue

        correct_raw = row.get("correct_option", "").strip().upper()
        valid_labels = {opt[0] for opt in options_data}
        warnings = []

        if not correct_raw:
            warnings.append("Missing correct_option (left blank; not invented).")
            correct_label = ""
        elif correct_raw not in valid_labels:
            warnings.append(
                f"Unrecognized correct_option '{correct_raw}' (left unmarked; not invented)."
            )
            correct_label = ""
        else:
            correct_label = correct_raw

        explanation = row.get("explanation", "").strip()
        reference = row.get("reference", "").strip()
        if not explanation:
            warnings.append("Missing explanation (left blank).")
        if not reference:
            warnings.append("Missing reference (left blank).")

        initial_status = (
            PublishStatus.DRAFT if not correct_label else PublishStatus.NEEDS_REVIEW
        )
        if warnings:
            flagged_review_count += 1

        question = Question.objects.create(
            stem=stem,
            normalized_hash=q_hash,
            explanation=explanation,
            reference=reference,
            status=initial_status,
            source=source,
            raw_source_excerpt=row.get("raw_source_excerpt", "").strip(),
            import_batch=batch,
            created_by=uploaded_by,
        )

        QuestionOption.objects.bulk_create(
            [
                QuestionOption(
                    question=question,
                    label=label,
                    text=text,
                    is_correct=(label == correct_label),
                    display_order=order_idx,
                )
                for label, text, order_idx in options_data
            ]
        )

        exams = _resolve_exams(_split_tags(row.get("exams", "")))
        subjects = _resolve_named(Subject, _split_tags(row.get("subjects", "")))
        systems = _resolve_named(System, _split_tags(row.get("systems", "")))
        topics = _resolve_named(Topic, _split_tags(row.get("topics", "")))
        if exams:
            question.exams.set(exams)
        if subjects:
            question.subjects.set(subjects)
        if systems:
            question.systems.set(systems)
        if topics:
            question.topics.set(topics)

        seen_hashes.add(q_hash)
        created_count += 1
        report.append(
            {
                "row": row_num,
                "status": "created",
                "public_code": question.public_code,
                "question_status": initial_status,
                "warnings": warnings,
            }
        )

    batch.total_rows = total_rows
    batch.created_count = created_count
    batch.duplicate_skipped_count = duplicate_skipped_count
    batch.flagged_review_count = flagged_review_count
    batch.error_count = error_count
    batch.report_json = report
    batch.save()
    return batch
