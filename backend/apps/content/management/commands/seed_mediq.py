from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.content.models import (
    ContentSource,
    MockExamPreset,
    PastPaper,
    PastPaperQuestion,
    PublishStatus,
    Question,
    QuestionOption,
    TheoryArticle,
    TheorySection,
)
from apps.taxonomy.models import Exam, Subject, System, Topic

User = get_user_model()

SAMPLE_MCQS = [
    {
        "stem": "Which structure passes through the diaphragm at the level of the T10 vertebral body?",
        "options": [
            ("A", "Inferior vena cava", False),
            ("B", "Esophagus and vagal trunks", True),
            ("C", "Descending thoracic aorta", False),
            ("D", "Thoracic duct", False),
        ],
        "explanation": "The esophageal hiatus lies at T10 and transmits the esophagus along with the anterior and posterior vagal trunks. The IVC passes at T8 and the aorta/thoracic duct pass at T12.",
        "reference": "Standard Gross Anatomy — Diaphragmatic Apertures",
        "exams": ["MBBS", "FCPS", "USMLE"],
        "subjects": ["Anatomy"],
        "systems": ["Respiratory"],
        "topics": ["Thoracic Anatomy"],
    },
    {
        "stem": "During the ventricular action potential of cardiac myocytes, which ion current is primarily responsible for the plateau phase (Phase 2)?",
        "options": [
            ("A", "Rapid sodium influx via voltage-gated Na+ channels", False),
            ("B", "Calcium influx via L-type Ca2+ channels balanced by potassium efflux", True),
            ("C", "Pure potassium efflux via inward rectifier channels", False),
            ("D", "Chloride influx via ligand-gated channels", False),
        ],
        "explanation": "Phase 2 (plateau) results from slow inward Ca2+ current through L-type calcium channels balancing outward delayed rectifier K+ current, prolonging the refractory period and preventing tetany.",
        "reference": "Medical Physiology — Cardiac Electrophysiology",
        "exams": ["MBBS", "FCPS", "USMLE", "PLAB"],
        "subjects": ["Physiology"],
        "systems": ["Cardiovascular"],
        "topics": ["Cardiac Action Potential"],
    },
    {
        "stem": "A patient with longstanding hypertension develops concentric left ventricular hypertrophy. Which cellular adaptation best describes the myocardial response?",
        "options": [
            ("A", "Hyperplasia of cardiac myocytes", False),
            ("B", "Hypertrophy with parallel addition of sarcomeres", True),
            ("C", "Metaplasia of endocardium", False),
            ("D", "Coagulative necrosis with fibrosis", False),
        ],
        "explanation": "Adult cardiac myocytes are permanent cells incapable of significant division; chronic pressure overload induces hypertrophy with sarcomeres added in parallel, thickening the ventricular wall.",
        "reference": "General Pathology — Cellular Adaptations",
        "exams": ["MBBS", "FCPS", "USMLE"],
        "subjects": ["Pathology"],
        "systems": ["Cardiovascular"],
        "topics": ["Heart Failure & Remodeling"],
    },
    {
        "stem": "Which antihypertensive drug class is most strongly associated with a persistent dry cough mediated by increased bradykinin levels?",
        "options": [
            ("A", "Angiotensin II receptor blockers (ARBs)", False),
            ("B", "ACE inhibitors", True),
            ("C", "Dihydropyridine calcium channel blockers", False),
            ("D", "Thiazide diuretics", False),
        ],
        "explanation": "ACE (kininase II) normally degrades bradykinin. Inhibiting ACE elevates bradykinin levels, which can cause a dry cough and, rarely, angioedema.",
        "reference": "Clinical Pharmacology — Renin-Angiotensin System Agents",
        "exams": ["MBBS", "FCPS", "USMLE", "PLAB"],
        "subjects": ["Pharmacology", "Internal Medicine"],
        "systems": ["Cardiovascular", "Renal"],
        "topics": ["Hypertension Pharmacology"],
    },
    {
        "stem": "In normal quiet inspiration, contraction of the diaphragm causes which of the following pressure changes?",
        "options": [
            ("A", "Intrapleural pressure becomes more negative and alveolar pressure falls below atmospheric pressure", True),
            ("B", "Intrapleural pressure becomes positive", False),
            ("C", "Alveolar pressure rises above atmospheric pressure", False),
            ("D", "Transpulmonary pressure decreases to zero", False),
        ],
        "explanation": "Diaphragmatic contraction expands thoracic volume, making intrapleural pressure more negative (e.g., -5 to -8 cmH2O), expanding alveoli so alveolar pressure drops below atmospheric pressure and air flows in.",
        "reference": "Respiratory Physiology — Mechanics of Breathing",
        "exams": ["MBBS", "FCPS", "USMLE"],
        "subjects": ["Physiology"],
        "systems": ["Respiratory"],
        "topics": ["Pulmonary Mechanics"],
    },
    {
        "stem": "Which loop diuretic mechanism accounts for its high natriuretic efficacy in acute pulmonary edema?",
        "options": [
            ("A", "Inhibition of Na+/Cl- cotransporter in the distal convoluted tubule", False),
            ("B", "Inhibition of Na+/K+/2Cl- cotransporter in the thick ascending limb of the loop of Henle", True),
            ("C", "Antagonism of aldosterone receptors in the collecting duct", False),
            ("D", "Inhibition of carbonic anhydrase in the proximal tubule", False),
        ],
        "explanation": "Loop diuretics (e.g., furosemide) inhibit NKCC2 in the thick ascending limb, abolishing the corticomedullary osmotic gradient and producing marked diuresis.",
        "reference": "Clinical Pharmacology — Diuretics",
        "exams": ["MBBS", "FCPS", "USMLE", "PLAB"],
        "subjects": ["Pharmacology"],
        "systems": ["Renal", "Cardiovascular"],
        "topics": ["Diuretics & Fluid Balance"],
    },
    {
        "stem": "A 54-year-old presents with sudden-onset severe headache, photophobia, and neck stiffness. Non-contrast CT shows hyperdensity in the basal cisterns. What is the most common nontraumatic cause?",
        "options": [
            ("A", "Rupture of a saccular (berry) aneurysm", True),
            ("B", "Cavernous sinus thrombosis", False),
            ("C", "Epidural hematoma from middle meningeal artery tear", False),
            ("D", "Subdural bridging vein rupture", False),
        ],
        "explanation": "Nontraumatic subarachnoid hemorrhage is most commonly caused by rupture of a saccular (berry) aneurysm around the circle of Willis.",
        "reference": "Internal Medicine & Neurology — Cerebrovascular Disease",
        "exams": ["MBBS", "USMLE", "PLAB"],
        "subjects": ["Internal Medicine", "Pathology"],
        "systems": ["Central Nervous System"],
        "topics": ["Cerebrovascular Disorders"],
    },
    {
        "stem": "Which cranial nerve provides general sensation to the anterior two-thirds of the tongue?",
        "options": [
            ("A", "Facial nerve (CN VII)", False),
            ("B", "Mandibular division of trigeminal nerve (CN V3) via lingual nerve", True),
            ("C", "Glossopharyngeal nerve (CN IX)", False),
            ("D", "Hypoglossal nerve (CN XII)", False),
        ],
        "explanation": "General sensation (touch, pain, temperature) to the anterior two-thirds of the tongue is carried by the lingual nerve (CN V3), while taste is carried by chorda tympani (CN VII).",
        "reference": "Neuroanatomy — Cranial Nerves",
        "exams": ["MBBS", "FCPS", "USMLE"],
        "subjects": ["Anatomy"],
        "systems": ["Central Nervous System"],
        "topics": ["Cranial Nerves"],
    },
    {
        "stem": "Which laboratory finding is most characteristic of primary hyperthyroidism (e.g., Graves disease)?",
        "options": [
            ("A", "Elevated TSH and decreased free T4", False),
            ("B", "Suppressed TSH and elevated free T4", True),
            ("C", "Elevated TSH and elevated free T4", False),
            ("D", "Suppressed TSH and decreased free T4", False),
        ],
        "explanation": "Autonomous excess thyroid hormone production suppresses pituitary TSH secretion via negative feedback, yielding low TSH and elevated free T4/T3.",
        "reference": "Endocrinology — Thyroid Disorders",
        "exams": ["MBBS", "FCPS", "USMLE", "PLAB"],
        "subjects": ["Internal Medicine", "Physiology"],
        "systems": ["Endocrine"],
        "topics": ["Thyroid Physiology & Disease"],
    },
    {
        "stem": "Which first-line oral medication for type 2 diabetes mellitus primarily acts by decreasing hepatic gluconeogenesis and improving insulin sensitivity?",
        "options": [
            ("A", "Metformin", True),
            ("B", "Glibenclamide", False),
            ("C", "Acarbose", False),
            ("D", "Repaglinide", False),
        ],
        "explanation": "Metformin (a biguanide) activates hepatic AMPK to reduce hepatic gluconeogenesis and improves peripheral insulin sensitivity without causing weight gain or hypoglycemia as monotherapy.",
        "reference": "Clinical Pharmacology — Antidiabetic Agents",
        "exams": ["MBBS", "USMLE", "PLAB"],
        "subjects": ["Pharmacology", "Internal Medicine"],
        "systems": ["Endocrine"],
        "topics": ["Diabetes Management"],
    },
]


class Command(BaseCommand):
    help = "Seed realistic original sample medical data for Med IQ MVP."

    def handle(self, *args, **options):
        admin_user, _ = User.objects.get_or_create(
            email="admin@mediq.local",
            defaults={
                "full_name": "Med IQ Admin",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin_user.set_password("AdminPass123!")
        admin_user.save()

        student_user, _ = User.objects.get_or_create(
            email="student@mediq.local",
            defaults={"full_name": "Aisha Khan (MBBS)"},
        )
        student_user.set_password("StudentPass123!")
        student_user.save()

        exams_map = {}
        for idx, (code, name) in enumerate(
            [
                ("MBBS", "MBBS Professional Examinations"),
                ("FCPS", "FCPS Part-1"),
                ("USMLE", "USMLE Step 1 & 2 CK"),
                ("PLAB", "PLAB Part 1"),
            ],
            start=1,
        ):
            exam, _ = Exam.objects.get_or_create(
                code=code, defaults={"name": name, "display_order": idx}
            )
            exams_map[code] = exam

        student_user.profile.primary_exam = exams_map["MBBS"]
        student_user.profile.save()
        student_user.profile.target_exams.set([exams_map["MBBS"], exams_map["FCPS"]])

        subjects_map = {}
        for idx, name in enumerate(
            ["Anatomy", "Physiology", "Pathology", "Pharmacology", "Internal Medicine"],
            start=1,
        ):
            subj, _ = Subject.objects.get_or_create(
                name=name, defaults={"display_order": idx}
            )
            subjects_map[name] = subj

        systems_map = {}
        for idx, name in enumerate(
            [
                "Cardiovascular",
                "Respiratory",
                "Central Nervous System",
                "Renal",
                "Endocrine",
            ],
            start=1,
        ):
            sys_obj, _ = System.objects.get_or_create(
                name=name, defaults={"display_order": idx}
            )
            systems_map[name] = sys_obj

        topics_map = {}
        topic_defs = [
            ("Thoracic Anatomy", "Anatomy", "Respiratory"),
            ("Cardiac Action Potential", "Physiology", "Cardiovascular"),
            ("Heart Failure & Remodeling", "Pathology", "Cardiovascular"),
            ("Hypertension Pharmacology", "Pharmacology", "Cardiovascular"),
            ("Pulmonary Mechanics", "Physiology", "Respiratory"),
            ("Diuretics & Fluid Balance", "Pharmacology", "Renal"),
            ("Cerebrovascular Disorders", "Internal Medicine", "Central Nervous System"),
            ("Cranial Nerves", "Anatomy", "Central Nervous System"),
            ("Thyroid Physiology & Disease", "Internal Medicine", "Endocrine"),
            ("Diabetes Management", "Pharmacology", "Endocrine"),
        ]
        for idx, (name, subj_name, sys_name) in enumerate(topic_defs, start=1):
            topic, _ = Topic.objects.get_or_create(
                name=name,
                defaults={
                    "subject": subjects_map[subj_name],
                    "system": systems_map[sys_name],
                    "display_order": idx,
                },
            )
            topics_map[name] = topic

        source_bank, _ = ContentSource.objects.get_or_create(
            title="Med IQ Original Editorial Question Bank v1",
            defaults={
                "source_type": ContentSource.SourceType.MANUAL,
                "origin_reference": "Internal synthetic curriculum set",
                "uploaded_by": admin_user,
            },
        )
        source_notes, _ = ContentSource.objects.get_or_create(
            title="High-Yield Physiology & Pharmacology Revision Notes",
            defaults={
                "source_type": ContentSource.SourceType.HANDWRITTEN_NOTE,
                "origin_reference": "Editorial faculty notes",
                "uploaded_by": admin_user,
            },
        )

        created_questions = []
        now = timezone.now()
        for item in SAMPLE_MCQS:
            q = Question.objects.filter(stem=item["stem"]).first()
            if not q:
                q = Question.objects.create(
                    stem=item["stem"],
                    explanation=item["explanation"],
                    reference=item["reference"],
                    status=PublishStatus.APPROVED,
                    source=source_bank,
                    created_by=admin_user,
                    reviewed_by=admin_user,
                    approved_at=now,
                )
                for order_idx, (label, text, is_correct) in enumerate(
                    item["options"], start=1
                ):
                    QuestionOption.objects.create(
                        question=q,
                        label=label,
                        text=text,
                        is_correct=is_correct,
                        display_order=order_idx,
                    )
                q.recompute_hash(save=True)
                q.status = PublishStatus.PUBLISHED
                q.full_clean()
                q.save()
                q.exams.set([exams_map[c] for c in item["exams"]])
                q.subjects.set([subjects_map[s] for s in item["subjects"]])
                q.systems.set([systems_map[s] for s in item["systems"]])
                q.topics.set([topics_map[t] for t in item["topics"]])
            created_questions.append(q)

        # One unpublished draft MCQ to demonstrate editorial gating
        draft_stem = "Draft question pending medical review: Which nerve innervates the serratus anterior muscle?"
        if not Question.objects.filter(stem=draft_stem).exists():
            dq = Question.objects.create(
                stem=draft_stem,
                status=PublishStatus.NEEDS_REVIEW,
                source=source_bank,
                created_by=admin_user,
            )
            QuestionOption.objects.create(
                question=dq, label="A", text="Long thoracic nerve", is_correct=True, display_order=1
            )
            QuestionOption.objects.create(
                question=dq, label="B", text="Thoracodorsal nerve", is_correct=False, display_order=2
            )
            dq.recompute_hash(save=True)

        # Past Papers (intentionally sharing questions across two papers)
        paper1, created = PastPaper.objects.get_or_create(
            title="Cardiovascular & Respiratory Block Paper",
            exam=exams_map["MBBS"],
            year=2024,
            defaults={
                "subject": subjects_map["Physiology"],
                "duration_minutes": 15,
                "instructions": "Attempt all questions. Review explanations after submission.",
                "status": PublishStatus.APPROVED,
                "source": source_bank,
            },
        )
        if created:
            paper1.status = PublishStatus.PUBLISHED
            paper1.save()
            for idx, q in enumerate(created_questions[:6], start=1):
                PastPaperQuestion.objects.get_or_create(
                    past_paper=paper1, question=q, defaults={"question_number": idx}
                )

        paper2, created = PastPaper.objects.get_or_create(
            title="Basic & Clinical Sciences Recall Paper",
            exam=exams_map["FCPS"],
            year=2023,
            defaults={
                "subject": subjects_map["Pharmacology"],
                "duration_minutes": 20,
                "instructions": "Timed FCPS Part-1 style practice paper.",
                "status": PublishStatus.APPROVED,
                "source": source_bank,
            },
        )
        if created:
            paper2.status = PublishStatus.PUBLISHED
            paper2.save()
            # Reuse questions 2, 4, 6 alongside 7-10 to demonstrate multi-paper MCQ reuse
            shared_set = [created_questions[1], created_questions[3], created_questions[5]] + created_questions[6:10]
            for idx, q in enumerate(shared_set, start=1):
                PastPaperQuestion.objects.get_or_create(
                    past_paper=paper2, question=q, defaults={"question_number": idx}
                )

        # Mock Exam Presets
        preset1, created = MockExamPreset.objects.get_or_create(
            title="MBBS Quick Clinical & Basic Mock",
            defaults={
                "description": "Balanced 8-question timed mock across major organ systems.",
                "exam": exams_map["MBBS"],
                "question_count": 8,
                "duration_minutes": 10,
                "status": PublishStatus.APPROVED,
            },
        )
        if created:
            preset1.status = PublishStatus.PUBLISHED
            preset1.save()
            preset1.subjects.set(
                [subjects_map["Physiology"], subjects_map["Pharmacology"], subjects_map["Internal Medicine"]]
            )

        # Structured Theory Articles
        theory_defs = [
            {
                "title": "Cardiac Action Potential & Antiarrhythmic Physiology",
                "summary": "High-yield overview of ventricular myocyte phases 0–4 and their clinical relevance.",
                "subject": subjects_map["Physiology"],
                "system": systems_map["Cardiovascular"],
                "topic": topics_map["Cardiac Action Potential"],
                "linked": [created_questions[1], created_questions[2]],
                "sections": [
                    (1, TheorySection.SectionType.HEADING, "Phases of the Ventricular Action Potential", ""),
                    (
                        2,
                        TheorySection.SectionType.PARAGRAPH,
                        "",
                        "Ventricular myocytes exhibit a fast-response action potential lasting ~250–300 ms. The prolonged plateau prevents tetanic contraction and allows adequate ventricular filling.",
                    ),
                    (
                        3,
                        TheorySection.SectionType.BULLET_LIST,
                        "Key Ion Currents",
                        "- Phase 0 (Upstroke): Rapid Na+ influx through voltage-gated fast Na+ channels.\n- Phase 1 (Initial repolarization): Transient outward K+ current.\n- Phase 2 (Plateau): Slow L-type Ca2+ influx balanced by delayed rectifier K+ efflux.\n- Phase 3 (Repolarization): K+ efflux predominates as Ca2+ channels close.\n- Phase 4 (Resting potential): Maintained near -90 mV by inward rectifier K+ channels and Na+/K+-ATPase.",
                    ),
                    (
                        4,
                        TheorySection.SectionType.CALLOUT,
                        "Exam Pearl",
                        "Calcium entry during Phase 2 triggers calcium-induced calcium release (CICR) from the sarcoplasmic reticulum via ryanodine receptors.",
                    ),
                ],
            },
            {
                "title": "Renin-Angiotensin System & Diuretic Pharmacology",
                "summary": "Mechanisms, indications, and adverse effects of ACE inhibitors, ARBs, and loop diuretics.",
                "subject": subjects_map["Pharmacology"],
                "system": systems_map["Cardiovascular"],
                "topic": topics_map["Hypertension Pharmacology"],
                "linked": [created_questions[3], created_questions[5]],
                "sections": [
                    (1, TheorySection.SectionType.HEADING, "ACE Inhibitors vs. ARBs", ""),
                    (
                        2,
                        TheorySection.SectionType.PARAGRAPH,
                        "",
                        "ACE inhibitors block conversion of angiotensin I to angiotensin II and simultaneously inhibit bradykinin degradation, whereas ARBs selectively block AT1 receptors without raising bradykinin.",
                    ),
                    (
                        3,
                        TheorySection.SectionType.BULLET_LIST,
                        "High-Yield Adverse Effects",
                        "- ACE Inhibitors: Dry cough, angioedema, hyperkalemia, teratogenicity, bilateral renal artery stenosis contraindication.\n- Loop Diuretics (Furosemide): Inhibit NKCC2 in the thick ascending limb; cause hypokalemia, hypomagnesemia, hyperuricemia, and ototoxicity.",
                    ),
                ],
            },
            {
                "title": "Cranial Nerve Innervation of the Tongue",
                "summary": "Quick revision of motor, general sensory, and taste pathways of the tongue.",
                "subject": subjects_map["Anatomy"],
                "system": systems_map["Central Nervous System"],
                "topic": topics_map["Cranial Nerves"],
                "linked": [created_questions[7]],
                "sections": [
                    (1, TheorySection.SectionType.HEADING, "Anterior Two-Thirds vs. Posterior One-Third", ""),
                    (
                        2,
                        TheorySection.SectionType.BULLET_LIST,
                        "Sensory & Motor Map",
                        "- Anterior 2/3 general sensation: Lingual nerve (CN V3).\n- Anterior 2/3 taste: Chorda tympani (CN VII).\n- Posterior 1/3 general sensation & taste: Glossopharyngeal nerve (CN IX).\n- Motor to all intrinsic/extrinsic muscles except palatoglossus (CN X): Hypoglossal nerve (CN XII).",
                    ),
                ],
            },
        ]

        for td in theory_defs:
            article, created = TheoryArticle.objects.get_or_create(
                title=td["title"],
                defaults={
                    "summary": td["summary"],
                    "subject": td["subject"],
                    "system": td["system"],
                    "topic": td["topic"],
                    "status": PublishStatus.APPROVED,
                    "source": source_notes,
                },
            )
            if created:
                article.status = PublishStatus.PUBLISHED
                article.save()
                article.linked_questions.set(td["linked"])
                for order, s_type, heading, body in td["sections"]:
                    TheorySection.objects.create(
                        article=article,
                        order=order,
                        section_type=s_type,
                        heading=heading,
                        body=body,
                    )

        self.stdout.write(self.style.SUCCESS("Med IQ sample dataset seeded successfully."))
        self.stdout.write("  Admin:   admin@mediq.local / AdminPass123!")
        self.stdout.write("  Student: student@mediq.local / StudentPass123!")
