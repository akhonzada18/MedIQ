import csv

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.urls import path
from django.utils import timezone
from rest_framework import permissions, serializers, status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import SecurityEvent, User
from apps.ingestion.importer import TEMPLATE_HEADERS, import_mcqs_from_file
from apps.taxonomy.models import Exam, Subject, System, Topic

from .models import (
    ContentSource,
    ImportBatch,
    PastPaper,
    PastPaperQuestion,
    PublishStatus,
    Question,
    QuestionOption,
    TheoryArticle,
    TheorySection,
)


def _transition_publishable(obj, new_status: str, actor=None):
    valid = {c[0] for c in PublishStatus.choices}
    if new_status not in valid:
        raise serializers.ValidationError({"status": f"Invalid status '{new_status}'."})
    obj.status = new_status
    if new_status == PublishStatus.APPROVED:
        obj.approved_at = timezone.now()
        if hasattr(obj, "reviewed_by") and actor:
            obj.reviewed_by = actor
    try:
        obj.full_clean()
    except ValidationError as exc:
        raise serializers.ValidationError({"detail": "; ".join(exc.messages)})
    obj.save()
    return obj


# --- Serializers ---


class AdminExamSerializer(serializers.ModelSerializer):
    class Meta:
        model = Exam
        fields = ("id", "name", "code", "description", "is_active", "display_order")


class AdminSubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = ("id", "name", "slug", "description", "display_order")


class AdminSystemSerializer(serializers.ModelSerializer):
    class Meta:
        model = System
        fields = ("id", "name", "slug", "description", "display_order")


class AdminTopicSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True, default=None)
    system_name = serializers.CharField(source="system.name", read_only=True, default=None)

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
            "display_order",
        )


class AdminSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentSource
        fields = ("id", "title", "source_type", "origin_reference", "raw_notes", "created_at")
        read_only_fields = ("id", "created_at")


class AdminImportBatchSerializer(serializers.ModelSerializer):
    source_title = serializers.CharField(source="source.title", read_only=True)

    class Meta:
        model = ImportBatch
        fields = (
            "id",
            "source",
            "source_title",
            "total_rows",
            "created_count",
            "duplicate_skipped_count",
            "flagged_review_count",
            "error_count",
            "report_json",
            "created_at",
        )


class AdminQuestionOptionSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(required=False)

    class Meta:
        model = QuestionOption
        fields = ("id", "label", "text", "is_correct", "display_order")


class AdminQuestionSerializer(serializers.ModelSerializer):
    options = AdminQuestionOptionSerializer(many=True, required=False)
    exam_ids = serializers.PrimaryKeyRelatedField(
        source="exams", queryset=Exam.objects.all(), many=True, required=False
    )
    subject_ids = serializers.PrimaryKeyRelatedField(
        source="subjects", queryset=Subject.objects.all(), many=True, required=False
    )
    system_ids = serializers.PrimaryKeyRelatedField(
        source="systems", queryset=System.objects.all(), many=True, required=False
    )
    topic_ids = serializers.PrimaryKeyRelatedField(
        source="topics", queryset=Topic.objects.all(), many=True, required=False
    )
    source_title = serializers.CharField(source="source.title", read_only=True, default=None)

    class Meta:
        model = Question
        fields = (
            "id",
            "public_code",
            "stem",
            "explanation",
            "reference",
            "status",
            "source",
            "source_title",
            "raw_source_excerpt",
            "exam_ids",
            "subject_ids",
            "system_ids",
            "topic_ids",
            "options",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "public_code", "status", "created_at", "updated_at")

    @transaction.atomic
    def create(self, validated_data):
        options_data = validated_data.pop("options", [])
        exams = validated_data.pop("exams", [])
        subjects = validated_data.pop("subjects", [])
        systems = validated_data.pop("systems", [])
        topics = validated_data.pop("topics", [])

        request = self.context.get("request")
        question = Question.objects.create(
            created_by=request.user if request else None,
            **validated_data,
        )
        if exams:
            question.exams.set(exams)
        if subjects:
            question.subjects.set(subjects)
        if systems:
            question.systems.set(systems)
        if topics:
            question.topics.set(topics)

        for idx, opt in enumerate(options_data, start=1):
            opt.pop("id", None)
            QuestionOption.objects.create(
                question=question,
                label=opt.get("label") or chr(64 + idx),
                text=opt["text"],
                is_correct=bool(opt.get("is_correct", False)),
                display_order=opt.get("display_order", idx),
            )
        question.recompute_hash(save=True)
        return question

    @transaction.atomic
    def update(self, instance, validated_data):
        options_data = validated_data.pop("options", None)
        exams = validated_data.pop("exams", None)
        subjects = validated_data.pop("subjects", None)
        systems = validated_data.pop("systems", None)
        topics = validated_data.pop("topics", None)

        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()

        if exams is not None:
            instance.exams.set(exams)
        if subjects is not None:
            instance.subjects.set(subjects)
        if systems is not None:
            instance.systems.set(systems)
        if topics is not None:
            instance.topics.set(topics)

        if options_data is not None:
            instance.options.all().delete()
            for idx, opt in enumerate(options_data, start=1):
                opt.pop("id", None)
                QuestionOption.objects.create(
                    question=instance,
                    label=opt.get("label") or chr(64 + idx),
                    text=opt["text"],
                    is_correct=bool(opt.get("is_correct", False)),
                    display_order=opt.get("display_order", idx),
                )
        instance.recompute_hash(save=True)
        return instance


class AdminPastPaperSerializer(serializers.ModelSerializer):
    exam_code = serializers.CharField(source="exam.code", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True, default=None)
    question_ids = serializers.ListField(
        child=serializers.UUIDField(), write_only=True, required=False
    )
    attached_questions = serializers.SerializerMethodField()

    class Meta:
        model = PastPaper
        fields = (
            "id",
            "title",
            "exam",
            "exam_code",
            "subject",
            "subject_name",
            "year",
            "duration_minutes",
            "instructions",
            "status",
            "source",
            "question_ids",
            "attached_questions",
            "created_at",
        )
        read_only_fields = ("id", "status", "created_at")

    def get_attached_questions(self, obj):
        return [
            {
                "question_number": link.question_number,
                "question_id": str(link.question_id),
                "public_code": link.question.public_code,
                "stem": link.question.stem[:100],
            }
            for link in obj.paper_questions.select_related("question").order_by("question_number")
        ]

    @transaction.atomic
    def create(self, validated_data):
        q_ids = validated_data.pop("question_ids", [])
        paper = PastPaper.objects.create(**validated_data)
        self._sync_questions(paper, q_ids)
        return paper

    @transaction.atomic
    def update(self, instance, validated_data):
        q_ids = validated_data.pop("question_ids", None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()
        if q_ids is not None:
            self._sync_questions(instance, q_ids)
        return instance

    def _sync_questions(self, paper, q_ids):
        paper.paper_questions.all().delete()
        seen = set()
        num = 1
        for qid in q_ids:
            if qid in seen:
                continue
            if Question.objects.filter(pk=qid).exists():
                PastPaperQuestion.objects.create(
                    past_paper=paper, question_id=qid, question_number=num
                )
                seen.add(qid)
                num += 1


class AdminTheorySectionSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(required=False)

    class Meta:
        model = TheorySection
        fields = ("id", "order", "section_type", "heading", "body", "caption")


class AdminTheoryArticleSerializer(serializers.ModelSerializer):
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    system_name = serializers.CharField(source="system.name", read_only=True, default=None)
    topic_name = serializers.CharField(source="topic.name", read_only=True, default=None)
    sections = AdminTheorySectionSerializer(many=True, required=False)
    linked_question_ids = serializers.PrimaryKeyRelatedField(
        source="linked_questions", queryset=Question.objects.all(), many=True, required=False
    )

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
            "status",
            "source",
            "sections",
            "linked_question_ids",
            "updated_at",
        )
        read_only_fields = ("id", "slug", "status", "updated_at")

    @transaction.atomic
    def create(self, validated_data):
        sections_data = validated_data.pop("sections", [])
        linked = validated_data.pop("linked_questions", [])
        article = TheoryArticle.objects.create(**validated_data)
        if linked:
            article.linked_questions.set(linked)
        for idx, sec in enumerate(sections_data, start=1):
            sec.pop("id", None)
            TheorySection.objects.create(
                article=article,
                order=sec.get("order", idx),
                section_type=sec.get("section_type", TheorySection.SectionType.PARAGRAPH),
                heading=sec.get("heading", ""),
                body=sec.get("body", ""),
                caption=sec.get("caption", ""),
            )
        return article

    @transaction.atomic
    def update(self, instance, validated_data):
        sections_data = validated_data.pop("sections", None)
        linked = validated_data.pop("linked_questions", None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()
        if linked is not None:
            instance.linked_questions.set(linked)
        if sections_data is not None:
            instance.sections.all().delete()
            for idx, sec in enumerate(sections_data, start=1):
                sec.pop("id", None)
                TheorySection.objects.create(
                    article=instance,
                    order=sec.get("order", idx),
                    section_type=sec.get("section_type", TheorySection.SectionType.PARAGRAPH),
                    heading=sec.get("heading", ""),
                    body=sec.get("body", ""),
                    caption=sec.get("caption", ""),
                )
        return instance


# --- Views ---


class AdminOverviewView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        return Response(
            {
                "questions": {
                    "total": Question.objects.count(),
                    "published": Question.objects.filter(status=PublishStatus.PUBLISHED).count(),
                    "approved": Question.objects.filter(status=PublishStatus.APPROVED).count(),
                    "needs_review": Question.objects.filter(status=PublishStatus.NEEDS_REVIEW).count(),
                    "draft": Question.objects.filter(status=PublishStatus.DRAFT).count(),
                },
                "past_papers_total": PastPaper.objects.count(),
                "past_papers_published": PastPaper.objects.filter(status=PublishStatus.PUBLISHED).count(),
                "theory_total": TheoryArticle.objects.count(),
                "theory_published": TheoryArticle.objects.filter(status=PublishStatus.PUBLISHED).count(),
                "users_total": User.objects.count(),
                "device_locked_users": User.objects.filter(device_lock_enabled=True).count(),
                "security_events_total": SecurityEvent.objects.count(),
                "recent_imports": AdminImportBatchSerializer(
                    ImportBatch.objects.select_related("source")[:5], many=True
                ).data,
            }
        )


def _make_taxonomy_views(model_cls, serializer_cls):
    class ListCreate(APIView):
        permission_classes = [permissions.IsAdminUser]

        def get(self, request):
            return Response(serializer_cls(model_cls.objects.all(), many=True).data)

        def post(self, request):
            ser = serializer_cls(data=request.data)
            ser.is_valid(raise_exception=True)
            obj = ser.save()
            return Response(serializer_cls(obj).data, status=status.HTTP_201_CREATED)

    class Detail(APIView):
        permission_classes = [permissions.IsAdminUser]

        def patch(self, request, pk):
            obj = get_object_or_404(model_cls, pk=pk)
            ser = serializer_cls(obj, data=request.data, partial=True)
            ser.is_valid(raise_exception=True)
            ser.save()
            return Response(ser.data)

        def delete(self, request, pk):
            obj = get_object_or_404(model_cls, pk=pk)
            obj.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

    return ListCreate, Detail


AdminExamListView, AdminExamDetailView = _make_taxonomy_views(Exam, AdminExamSerializer)
AdminSubjectListView, AdminSubjectDetailView = _make_taxonomy_views(Subject, AdminSubjectSerializer)
AdminSystemListView, AdminSystemDetailView = _make_taxonomy_views(System, AdminSystemSerializer)
AdminTopicListView, AdminTopicDetailView = _make_taxonomy_views(Topic, AdminTopicSerializer)


class AdminSourceListCreateView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        return Response(AdminSourceSerializer(ContentSource.objects.all()[:100], many=True).data)

    def post(self, request):
        ser = AdminSourceSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        obj = ser.save(uploaded_by=request.user)
        return Response(AdminSourceSerializer(obj).data, status=status.HTTP_201_CREATED)


class AdminImportBatchListView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        qs = ImportBatch.objects.select_related("source")[:30]
        return Response(AdminImportBatchSerializer(qs, many=True).data)


class AdminQuestionImportTemplateView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="mediq_mcq_template.csv"'
        writer = csv.writer(response)
        writer.writerow(TEMPLATE_HEADERS)
        writer.writerow(
            [
                "Which artery most commonly supplies the sinoatrial (SA) node?",
                "Right coronary artery",
                "Left anterior descending artery",
                "Left circumflex artery",
                "Posterior interventricular artery",
                "",
                "A",
                "The SA node is supplied by the right coronary artery in approximately 60% of individuals.",
                "Standard Gross Anatomy — Coronary Circulation",
                "MBBS,USMLE",
                "Anatomy",
                "Cardiovascular",
                "Thoracic Anatomy",
                "Template example",
            ]
        )
        return response


class AdminBulkImportView(APIView):
    permission_classes = [permissions.IsAdminUser]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded_file = request.FILES.get("file")
        if not uploaded_file:
            return Response(
                {"detail": "Please attach a .csv or .xlsx file."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        source_id = request.data.get("source_id")
        new_source_title = (request.data.get("new_source_title") or "").strip()
        new_source_type = (
            request.data.get("new_source_type") or ContentSource.SourceType.TEXT_MCQ
        )

        if source_id:
            source = get_object_or_404(ContentSource, pk=source_id)
        elif new_source_title:
            source = ContentSource.objects.create(
                title=new_source_title,
                source_type=new_source_type,
                uploaded_by=request.user,
            )
        else:
            return Response(
                {"detail": "Select an existing source or provide a new source title."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        batch = import_mcqs_from_file(
            uploaded_file=uploaded_file, source=source, uploaded_by=request.user
        )
        return Response(
            AdminImportBatchSerializer(batch).data, status=status.HTTP_201_CREATED
        )


class AdminQuestionListCreateView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        qs = Question.objects.select_related("source").prefetch_related(
            "options", "exams", "subjects", "systems", "topics"
        )
        st = request.query_params.get("status")
        q = (request.query_params.get("q") or "").strip()
        subject_id = request.query_params.get("subject")
        if st:
            qs = qs.filter(status=st)
        if subject_id:
            qs = qs.filter(subjects__id=subject_id)
        if q:
            qs = qs.filter(
                Q(public_code__icontains=q)
                | Q(stem__icontains=q)
                | Q(reference__icontains=q)
            )
        return Response(
            AdminQuestionSerializer(qs.distinct()[:100], many=True).data
        )

    def post(self, request):
        ser = AdminQuestionSerializer(data=request.data, context={"request": request})
        ser.is_valid(raise_exception=True)
        question = ser.save()
        return Response(
            AdminQuestionSerializer(question).data, status=status.HTTP_201_CREATED
        )


class AdminQuestionDetailView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request, pk):
        q = get_object_or_404(
            Question.objects.prefetch_related("options", "exams", "subjects", "systems", "topics"),
            pk=pk,
        )
        return Response(AdminQuestionSerializer(q).data)

    def patch(self, request, pk):
        q = get_object_or_404(Question, pk=pk)
        ser = AdminQuestionSerializer(q, data=request.data, partial=True, context={"request": request})
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(AdminQuestionSerializer(q).data)

    def delete(self, request, pk):
        q = get_object_or_404(Question, pk=pk)
        q.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminQuestionTransitionView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        q = get_object_or_404(Question, pk=pk)
        _transition_publishable(q, request.data.get("status", ""), actor=request.user)
        return Response(AdminQuestionSerializer(q).data)


class AdminPastPaperListCreateView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        qs = PastPaper.objects.select_related("exam", "subject").prefetch_related(
            "paper_questions__question"
        )
        return Response(AdminPastPaperSerializer(qs, many=True).data)

    def post(self, request):
        ser = AdminPastPaperSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        paper = ser.save()
        return Response(AdminPastPaperSerializer(paper).data, status=status.HTTP_201_CREATED)


class AdminPastPaperDetailView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def patch(self, request, pk):
        paper = get_object_or_404(PastPaper, pk=pk)
        ser = AdminPastPaperSerializer(paper, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(AdminPastPaperSerializer(paper).data)

    def delete(self, request, pk):
        paper = get_object_or_404(PastPaper, pk=pk)
        paper.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminPastPaperTransitionView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        paper = get_object_or_404(PastPaper, pk=pk)
        _transition_publishable(paper, request.data.get("status", ""), actor=request.user)
        return Response(AdminPastPaperSerializer(paper).data)


class AdminTheoryListCreateView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        qs = TheoryArticle.objects.select_related("subject", "system", "topic").prefetch_related(
            "sections", "linked_questions"
        )
        return Response(AdminTheoryArticleSerializer(qs, many=True).data)

    def post(self, request):
        ser = AdminTheoryArticleSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        article = ser.save()
        return Response(
            AdminTheoryArticleSerializer(article).data, status=status.HTTP_201_CREATED
        )


class AdminTheoryDetailView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def patch(self, request, pk):
        article = get_object_or_404(TheoryArticle, pk=pk)
        ser = AdminTheoryArticleSerializer(article, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(AdminTheoryArticleSerializer(article).data)

    def delete(self, request, pk):
        article = get_object_or_404(TheoryArticle, pk=pk)
        article.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminTheoryTransitionView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def post(self, request, pk):
        article = get_object_or_404(TheoryArticle, pk=pk)
        _transition_publishable(article, request.data.get("status", ""), actor=request.user)
        return Response(AdminTheoryArticleSerializer(article).data)


urlpatterns = [
    path("overview/", AdminOverviewView.as_view(), name="admin-overview"),
    path("exams/", AdminExamListView.as_view(), name="admin-exams"),
    path("exams/<int:pk>/", AdminExamDetailView.as_view(), name="admin-exam-detail"),
    path("subjects/", AdminSubjectListView.as_view(), name="admin-subjects"),
    path("subjects/<int:pk>/", AdminSubjectDetailView.as_view(), name="admin-subject-detail"),
    path("systems/", AdminSystemListView.as_view(), name="admin-systems"),
    path("systems/<int:pk>/", AdminSystemDetailView.as_view(), name="admin-system-detail"),
    path("topics/", AdminTopicListView.as_view(), name="admin-topics"),
    path("topics/<int:pk>/", AdminTopicDetailView.as_view(), name="admin-topic-detail"),
    path("sources/", AdminSourceListCreateView.as_view(), name="admin-sources"),
    path("import-batches/", AdminImportBatchListView.as_view(), name="admin-import-batches"),
    path("questions/import-template/", AdminQuestionImportTemplateView.as_view(), name="admin-import-template"),
    path("questions/bulk-import/", AdminBulkImportView.as_view(), name="admin-bulk-import"),
    path("questions/", AdminQuestionListCreateView.as_view(), name="admin-questions"),
    path("questions/<uuid:pk>/", AdminQuestionDetailView.as_view(), name="admin-question-detail"),
    path("questions/<uuid:pk>/transition/", AdminQuestionTransitionView.as_view(), name="admin-question-transition"),
    path("past-papers/", AdminPastPaperListCreateView.as_view(), name="admin-past-papers"),
    path("past-papers/<uuid:pk>/", AdminPastPaperDetailView.as_view(), name="admin-past-paper-detail"),
    path("past-papers/<uuid:pk>/transition/", AdminPastPaperTransitionView.as_view(), name="admin-past-paper-transition"),
    path("theory/", AdminTheoryListCreateView.as_view(), name="admin-theory"),
    path("theory/<uuid:pk>/", AdminTheoryDetailView.as_view(), name="admin-theory-detail"),
    path("theory/<uuid:pk>/transition/", AdminTheoryTransitionView.as_view(), name="admin-theory-transition"),
]
