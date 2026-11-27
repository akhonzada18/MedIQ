import io

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.content.models import (
    ContentSource,
    PastPaper,
    PastPaperQuestion,
    PublishStatus,
    Question,
    QuestionOption,
)
from apps.ingestion.importer import import_mcqs_from_file


@pytest.mark.django_db
class TestMedIQBackend:
    def setup_method(self):
        call_command("seed_mediq")
        self.client = APIClient()

    def _auth_student(self):
        resp = self.client.post(
            "/api/v1/auth/login/",
            {"email": "student@mediq.local", "password": "StudentPass123!"},
            format="json",
        )
        assert resp.status_code == 200
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")
        return resp.data

    def test_register_login_and_profile_update(self):
        reg = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "newmed@example.com",
                "full_name": "Dr. Bilal",
                "password": "StrongPassword123!",
            },
            format="json",
        )
        assert reg.status_code == 201
        assert "access" in reg.data

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {reg.data['access']}")
        me = self.client.get("/api/v1/me/")
        assert me.status_code == 200
        assert me.data["email"] == "newmed@example.com"

        exams = self.client.get("/api/v1/taxonomy/exams/").data
        assert len(exams) >= 4

        patch = self.client.patch(
            "/api/v1/me/",
            {
                "full_name": "Dr. Bilal Ahmed",
                "profile": {
                    "primary_exam_id": exams[0]["id"],
                    "target_exam_ids": [exams[0]["id"], exams[1]["id"]],
                    "theme_preference": "DARK",
                },
            },
            format="json",
        )
        assert patch.status_code == 200
        assert patch.data["profile"]["theme_preference"] == "DARK"
        assert patch.data["profile"]["primary_exam_id"] == exams[0]["id"]

    def test_editorial_workflow_publishing_gate(self):
        q = Question.objects.create(
            stem="Unapproved question stem?",
            status=PublishStatus.DRAFT,
        )
        QuestionOption.objects.create(
            question=q, label="A", text="Option A", is_correct=True, display_order=1
        )
        QuestionOption.objects.create(
            question=q, label="B", text="Option B", is_correct=False, display_order=2
        )

        # Direct DRAFT -> PUBLISHED must fail
        q.status = PublishStatus.PUBLISHED
        with pytest.raises(ValidationError):
            q.full_clean()

        # Approve first, then publish succeeds
        q.status = PublishStatus.APPROVED
        q.save()
        q.status = PublishStatus.PUBLISHED
        q.full_clean()
        q.save()
        assert q.published_at is not None

    def test_question_without_correct_answer_cannot_publish(self):
        q = Question.objects.create(
            stem="Question missing correct answer?",
            status=PublishStatus.APPROVED,
        )
        QuestionOption.objects.create(
            question=q, label="A", text="Opt 1", is_correct=False, display_order=1
        )
        QuestionOption.objects.create(
            question=q, label="B", text="Opt 2", is_correct=False, display_order=2
        )
        q.status = PublishStatus.PUBLISHED
        with pytest.raises(ValidationError):
            q.full_clean()

    def test_bulk_csv_import_deduplicates_and_never_fabricates_answers(self):
        source = ContentSource.objects.create(
            title="WhatsApp Study Batch",
            source_type=ContentSource.SourceType.WHATSAPP_MESSAGE,
        )
        csv_content = (
            "stem,option_a,option_b,option_c,option_d,correct_option,explanation,reference,exams,subjects,systems,topics,raw_source_excerpt\n"
            "Which artery supplies the SA node in most people?,Right coronary artery,Left anterior descending,Left circumflex,Posterior tibial,A,RCA supplies SA node in ~60% of individuals.,Gray's Anatomy,MBBS,Anatomy,Cardiovascular,Cardiac Blood Supply,WhatsApp msg #1\n"
            "Which artery supplies the SA node in most people?,Right coronary artery,Left anterior descending,Left circumflex,Posterior tibial,A,Duplicate row should be skipped.,Gray's Anatomy,MBBS,Anatomy,Cardiovascular,Cardiac Blood Supply,WhatsApp msg #2\n"
            "Question with missing answer from handwritten notes?,Choice 1,Choice 2,Choice 3,Choice 4,,,,MBBS,Physiology,Renal,,Handwritten page 4\n"
        )
        uploaded = SimpleUploadedFile(
            "batch.csv", csv_content.encode("utf-8"), content_type="text/csv"
        )
        batch = import_mcqs_from_file(uploaded, source=source)

        assert batch.total_rows == 3
        assert batch.created_count == 2
        assert batch.duplicate_skipped_count == 1
        assert batch.flagged_review_count == 1
        assert batch.error_count == 0

        # Never auto-published
        imported = Question.objects.filter(import_batch=batch)
        assert not imported.filter(status=PublishStatus.PUBLISHED).exists()

        # Missing answer row stays DRAFT and has NO fabricated correct answer or reference
        incomplete = imported.get(stem__startswith="Question with missing answer")
        assert incomplete.status == PublishStatus.DRAFT
        assert incomplete.explanation == ""
        assert incomplete.reference == ""
        assert not incomplete.options.filter(is_correct=True).exists()

    def test_multi_paper_mcq_reuse(self):
        papers = list(PastPaper.objects.filter(status=PublishStatus.PUBLISHED))
        assert len(papers) == 2
        q_ids_p1 = set(
            PastPaperQuestion.objects.filter(past_paper=papers[0]).values_list(
                "question_id", flat=True
            )
        )
        q_ids_p2 = set(
            PastPaperQuestion.objects.filter(past_paper=papers[1]).values_list(
                "question_id", flat=True
            )
        )
        assert len(q_ids_p1 & q_ids_p2) >= 2

    def test_practice_tutor_timed_resume_and_incorrect_pool_flow(self):
        self._auth_student()

        # Unpublished draft question must not be included in counts
        count_resp = self.client.get("/api/v1/questions/count/?pool=all")
        assert count_resp.status_code == 200
        assert count_resp.data["count"] == 10

        # 1. Start Tutor Mode session
        create_resp = self.client.post(
            "/api/v1/sessions/",
            {"session_type": "PRACTICE_TUTOR", "question_count": 3, "pool": "all"},
            format="json",
        )
        assert create_resp.status_code == 201
        session_id = create_resp.data["id"]
        first_item = create_resp.data["items"][0]
        # Before answering, explanation is hidden
        assert first_item["explanation"] is None

        # Answer first question intentionally wrong
        q_obj = Question.objects.get(pk=first_item["question_id"])
        wrong_opt = q_obj.options.filter(is_correct=False).first()
        ans_resp = self.client.post(
            f"/api/v1/sessions/{session_id}/answer/",
            {
                "session_question_id": first_item["id"],
                "option_id": str(wrong_opt.id),
            },
            format="json",
        )
        assert ans_resp.status_code == 200
        # Tutor mode reveals immediately
        assert ans_resp.data["revealed_is_correct"] is False
        assert ans_resp.data["explanation"] != ""

        # Bookmark the question
        bm_resp = self.client.post(
            "/api/v1/bookmarks/",
            {"question_id": first_item["question_id"]},
            format="json",
        )
        assert bm_resp.status_code == 201

        # Save progress for resume
        prog_resp = self.client.patch(
            f"/api/v1/sessions/{session_id}/progress/",
            {"elapsed_seconds": 45, "current_index": 1},
            format="json",
        )
        assert prog_resp.status_code == 200
        assert prog_resp.data["elapsed_seconds"] == 45

        # Dashboard shows resumable active session
        dash = self.client.get("/api/v1/dashboard/").data
        assert len(dash["active_sessions"]) == 1
        assert dash["stats"]["incorrect_pool_count"] == 1
        assert dash["stats"]["bookmarked_count"] == 1

        # Submit session
        sub_resp = self.client.post(f"/api/v1/sessions/{session_id}/submit/")
        assert sub_resp.status_code == 200
        assert sub_resp.data["status"] == "COMPLETED"
        assert sub_resp.data["incorrect_count"] == 1

        # Incorrect pool count now returns 1
        inc_count = self.client.get("/api/v1/questions/count/?pool=incorrect").data
        assert inc_count["count"] == 1

    def test_past_paper_timed_hides_answers_until_submit_and_theory_links(self):
        self._auth_student()

        papers = self.client.get("/api/v1/past-papers/").data["results"]
        assert len(papers) == 2
        start = self.client.post(f"/api/v1/past-papers/{papers[0]['id']}/start/")
        assert start.status_code == 201
        session_id = start.data["id"]
        item = start.data["items"][0]

        q_obj = Question.objects.get(pk=item["question_id"])
        correct_opt = q_obj.options.filter(is_correct=True).first()
        ans = self.client.post(
            f"/api/v1/sessions/{session_id}/answer/",
            {"session_question_id": item["id"], "option_id": str(correct_opt.id)},
            format="json",
        )
        assert ans.status_code == 200
        # Timed past paper must withhold answer/explanation until submit
        assert ans.data["explanation"] is None
        assert ans.data["revealed_is_correct"] is None

        submitted = self.client.post(f"/api/v1/sessions/{session_id}/submit/")
        assert submitted.status_code == 200
        assert submitted.data["correct_count"] == 1
        assert submitted.data["items"][0]["explanation"] is not None

        # Theory search & linked MCQ practice
        theory_list = self.client.get("/api/v1/theory/?q=bradykinin").data["results"]
        assert len(theory_list) == 1
        slug = theory_list[0]["slug"]
        detail = self.client.get(f"/api/v1/theory/{slug}/").data
        assert len(detail["sections"]) >= 2
        assert detail["linked_question_count"] >= 1

        practice = self.client.post(
            f"/api/v1/theory/{slug}/practice/", {"mode": "tutor"}, format="json"
        )
        assert practice.status_code == 201
        assert practice.data["total_questions"] == detail["linked_question_count"]

    def test_single_device_session_revocation_and_hard_device_lock(self):
        from django.contrib.auth import get_user_model
        from apps.accounts.models import SecurityEvent

        User = get_user_model()

        # Device A signs in
        login_a = self.client.post(
            "/api/v1/auth/login/",
            {
                "email": "student@mediq.local",
                "password": "StudentPass123!",
                "device_id": "dev-ios-aaa",
                "device_name": "iOS (iPhone 15)",
            },
            format="json",
        )
        assert login_a.status_code == 200
        token_a = login_a.data["access"]
        refresh_a = login_a.data["refresh"]

        # Device A can access /me/
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_a}")
        assert self.client.get("/api/v1/me/").status_code == 200

        # Device B signs in -> revokes Device A immediately
        self.client.credentials()
        login_b = self.client.post(
            "/api/v1/auth/login/",
            {
                "email": "student@mediq.local",
                "password": "StudentPass123!",
                "device_id": "dev-android-bbb",
                "device_name": "Android (Pixel 9)",
            },
            format="json",
        )
        assert login_b.status_code == 200
        token_b = login_b.data["access"]

        # Device A's access token and refresh token are both rejected
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_a}")
        me_a = self.client.get("/api/v1/me/")
        assert me_a.status_code == 401
        assert me_a.data["code"] == "device_session_revoked"

        self.client.credentials()
        ref_a = self.client.post(
            "/api/v1/auth/refresh/", {"refresh": refresh_a}, format="json"
        )
        assert ref_a.status_code == 401
        assert ref_a.data["code"] == "device_session_revoked"

        # Device B works and can log a screenshot security event
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_b}")
        assert self.client.get("/api/v1/me/").status_code == 200
        evt = self.client.post(
            "/api/v1/security/events/",
            {
                "event_type": "SCREENSHOT_ATTEMPT",
                "screen_name": "exam/[id]",
                "detail": "Screenshot detected on iOS",
            },
            format="json",
        )
        assert evt.status_code == 201
        assert SecurityEvent.objects.filter(
            event_type=SecurityEvent.EventType.SCREENSHOT_ATTEMPT
        ).exists()

        # Enable hard device lock -> Device C is blocked with 403
        student = User.objects.get(email="student@mediq.local")
        student.device_lock_enabled = True
        student.save(update_fields=["device_lock_enabled"])

        self.client.credentials()
        login_c = self.client.post(
            "/api/v1/auth/login/",
            {
                "email": "student@mediq.local",
                "password": "StudentPass123!",
                "device_id": "dev-ios-ccc",
                "device_name": "iOS (iPad)",
            },
            format="json",
        )
        assert login_c.status_code == 403
        assert SecurityEvent.objects.filter(
            event_type=SecurityEvent.EventType.DEVICE_SWITCH_BLOCKED
        ).exists()

    def test_web_admin_portal_api_permissions_and_workflows(self):
        # Non-staff student must be denied access to /api/v1/admin/*
        self._auth_student()
        assert self.client.get("/api/v1/admin/overview/").status_code == 403

        # Sign in as admin
        self.client.credentials()
        admin_login = self.client.post(
            "/api/v1/auth/login/",
            {"email": "admin@mediq.local", "password": "AdminPass123!"},
            format="json",
        )
        assert admin_login.status_code == 200
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {admin_login.data['access']}"
        )

        # Overview
        ov = self.client.get("/api/v1/admin/overview/")
        assert ov.status_code == 200
        assert ov.data["questions"]["published"] == 10

        # Create MCQ -> DRAFT -> cannot jump directly to PUBLISHED -> APPROVE -> PUBLISH
        created = self.client.post(
            "/api/v1/admin/questions/",
            {
                "stem": "Which cranial nerve mediates the efferent limb of the pupillary light reflex?",
                "explanation": "Parasympathetic fibers of CN III (oculomotor nerve) constrict the pupil.",
                "reference": "Neuroanatomy — Brainstem Reflexes",
                "options": [
                    {"label": "A", "text": "Optic nerve (CN II)", "is_correct": False, "display_order": 1},
                    {"label": "B", "text": "Oculomotor nerve (CN III)", "is_correct": True, "display_order": 2},
                ],
            },
            format="json",
        )
        assert created.status_code == 201
        qid = created.data["id"]
        assert created.data["status"] == "DRAFT"

        bad_pub = self.client.post(
            f"/api/v1/admin/questions/{qid}/transition/",
            {"status": "PUBLISHED"},
            format="json",
        )
        assert bad_pub.status_code == 400

        approved = self.client.post(
            f"/api/v1/admin/questions/{qid}/transition/",
            {"status": "APPROVED"},
            format="json",
        )
        assert approved.status_code == 200

        published = self.client.post(
            f"/api/v1/admin/questions/{qid}/transition/",
            {"status": "PUBLISHED"},
            format="json",
        )
        assert published.status_code == 200
        assert published.data["status"] == "PUBLISHED"

        # Reset device via admin API
        users = self.client.get("/api/v1/admin/users/").data
        student_row = next(u for u in users if u["email"] == "student@mediq.local")
        reset = self.client.post(f"/api/v1/admin/users/{student_row['id']}/reset-device/")
        assert reset.status_code == 200
        assert reset.data["active_device_id"] == ""
