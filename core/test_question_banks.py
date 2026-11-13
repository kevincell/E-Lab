"""Bank refreshes are idempotent, transactional and preserve existing work."""
import json
import tempfile
from copy import deepcopy
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone
from django.utils.text import slugify

from .models import (
    AssignedQuestion, Course, Module, ModuleQuestionAssignment, Question,
    StudentQuestionHint, Submission, TestCase as JudgeTest, User,
)
from .question_banks import BANK_SPECS, question_bank_slug, refresh_question_bank, validate_question_bank


COMMANDS = (
    ("seed_placement_training", "placement_training", "placement_training_questions.json", 11, 109),
    ("seed_advanced_placement_training", "advanced_placement_training", "advanced_placement_training_questions.json", 10, 80),
    ("seed_third_year_training", "third_year_training", "third_year_training_questions.json", 6, 30),
    ("seed_dbms_course", "dbms_sql", "dbms_questions.json", 3, 36),
)


def small_bank(category="placement_training", questions=1):
    """Use real canonical identities without the cost of a full-bank refresh."""
    filename = next(row[2] for row in COMMANDS if row[1] == category)
    bank = json.loads((Path(settings.BASE_DIR) / "data" / filename).read_text())
    bank["modules"] = bank["modules"][:1]
    bank["modules"][0]["questions"] = bank["modules"][0]["questions"][:questions]
    for i, question in enumerate(bank["modules"][0]["questions"]):
        question["is_mandatory"] = i == 0
    return bank


class QuestionBankTests(TestCase):
    def setUp(self):
        self.faculty = User.objects.create_user("bank-faculty", role=User.Role.FACULTY)
        self.student = User.objects.create_user("bank-student", semester=5)

    def snapshot(self):
        return {
            model.__name__: list(model.objects.order_by("pk").values())
            for model in (Course, Module, Question, JudgeTest, Submission, ModuleQuestionAssignment,
                          AssignedQuestion, StudentQuestionHint, User)
        }

    def test_all_four_commands_twice_keep_ids_counts_and_gates(self):
        for command, category, filename, module_count, question_count in COMMANDS:
            with self.subTest(command=command):
                call_command(command, stdout=StringIO())
                course = Course.objects.get(slug=BANK_SPECS[category]["slug"])
                self.assertEqual(course.modules.count(), module_count)
                self.assertEqual(Question.objects.filter(module__course=course).count(), question_count)
                before = self.snapshot()
                call_command(command, stdout=StringIO())
                self.assertEqual(self.snapshot(), before)
                self.assertEqual(course.available_from_semester, BANK_SPECS[category]["semester"])
                self.assertFalse(course.is_accessible_to(course.available_from_semester - 1))
                self.assertTrue(course.is_accessible_to(course.available_from_semester))
                for module in course.modules.all():
                    self.assertEqual(module.questions.filter(is_mandatory=True).count(), 1)
                    for question in module.questions.all():
                        self.assertTrue(question.test_cases.filter(is_sample=True).exists())
                        self.assertTrue(question.test_cases.filter(is_sample=False).exists())
                        sample = question.test_cases.filter(is_sample=True).first()
                        self.assertEqual((question.sample_input, question.sample_output), (sample.stdin, sample.expected_output))
                        self.assertEqual(question.created_by, self.faculty)
                        if category == "dbms_sql":
                            self.assertEqual(question.language_id, 82)
                            self.assertFalse(question.allow_multiple_languages)
                            self.assertTrue(question.slug.startswith(f"dbms-m{module.order}-"))
                            self.assertNotRegex(question.slug, r"-q\d+$")
                        else:
                            self.assertTrue(question.allow_multiple_languages)
                            self.assertEqual(set(question.starter_codes), {"50", "54", "62", "71"})
                            self.assertNotIn("#include", question.starter_codes["62"])
                            self.assertNotIn("#include", question.starter_codes["71"])

    def test_all_four_dry_runs_save_nothing(self):
        before = self.snapshot()
        for command, *_ in COMMANDS:
            output = StringIO()
            call_command(command, dry_run=True, stdout=output)
            self.assertIn("nothing saved", output.getvalue())
            self.assertEqual(self.snapshot(), before)

    def test_dry_run_on_existing_bank_rolls_back_refresh(self):
        bank = small_bank()
        refresh_question_bank(bank, bank["category"])
        before = self.snapshot()
        bank["modules"][0]["questions"][0]["description"] = "A changed task description."
        stats = refresh_question_bank(bank, bank["category"], dry_run=True)
        self.assertEqual(stats["questions_updated"], 1)
        self.assertEqual(self.snapshot(), before)

    def test_json_path_override_and_missing_or_malformed_files(self):
        bank = small_bank()
        with tempfile.TemporaryDirectory(prefix="elab-banks-", dir="/tmp/opencode") as directory:
            path = Path(directory) / "bank.json"
            path.write_text(json.dumps(bank))
            call_command("seed_placement_training", json_path=str(path), stdout=StringIO())
            self.assertEqual(Question.objects.count(), 1)
            before = self.snapshot()
            path.write_text("{bad json")
            with self.assertRaises(CommandError):
                call_command("seed_placement_training", json_path=str(path), stdout=StringIO())
            with self.assertRaises(CommandError):
                call_command("seed_placement_training", json_path=str(path.with_name("missing.json")), stdout=StringIO())
            self.assertEqual(self.snapshot(), before)

    def test_refresh_preserves_authorship_activation_and_student_work(self):
        bank = small_bank()
        refresh_question_bank(bank, bank["category"])
        question = Question.objects.get()
        course, module = question.module.course, question.module
        original_author = User.objects.create_user("original-author", role=User.Role.FACULTY)
        Question.objects.filter(pk=question.pk).update(created_by=original_author, is_active=False, proctoring_enabled=False)
        Module.objects.filter(pk=module.pk).update(is_active=False)
        Course.objects.filter(pk=course.pk).update(is_active=False, proctoring_enabled=False, name="Faculty course name")
        self.faculty.managed_courses.add(course)
        submission = Submission.objects.create(student=self.student, question=question, code="saved student code",
                                                status="accepted", judge_output="saved feedback", score=100)
        assignment = ModuleQuestionAssignment.objects.create(student=self.student, module=module, difficulty="all")
        slot = AssignedQuestion.objects.create(assignment=assignment, question=question, order=1, completed_at=timezone.now())
        hint = StudentQuestionHint.objects.create(student=self.student, question=question, submission=submission,
                                                  hint_number=1, hint_text="keep unlocked guidance", context_key="old-context")
        preserved = {model: list(model.objects.values()) for model in (Submission, ModuleQuestionAssignment, AssignedQuestion, StudentQuestionHint)}
        bank["modules"][0]["questions"][0]["description"] += "\nImproved instructions."
        refresh_question_bank(bank, bank["category"])
        question.refresh_from_db()
        module.refresh_from_db()
        course.refresh_from_db()
        self.assertEqual(question.created_by, original_author)
        self.assertFalse(question.is_active)
        self.assertFalse(question.proctoring_enabled)
        self.assertFalse(module.is_active)
        self.assertFalse(course.is_active)
        self.assertFalse(course.proctoring_enabled)
        self.assertEqual(course.name, "Faculty course name")
        self.assertTrue(self.faculty.managed_courses.filter(pk=course.pk).exists())
        for model, rows in preserved.items():
            self.assertEqual(list(model.objects.values()), rows)
        self.assertTrue(AssignedQuestion.objects.filter(pk=slot.pk).exists())
        self.assertTrue(StudentQuestionHint.objects.filter(pk=hint.pk).exists())

    def test_refresh_uses_first_public_test_and_updates_tests_in_place(self):
        bank = small_bank()
        refresh_question_bank(bank, bank["category"])
        question = Question.objects.get()
        first_test_id = question.test_cases.first().pk
        data = bank["modules"][0]["questions"][0]
        data["test_cases"] = [
            {"input": "hidden input", "expected_output": "hidden output", "is_sample": False},
            {"input": "", "expected_output": "", "is_sample": True},
        ]
        refresh_question_bank(bank, bank["category"])
        question.refresh_from_db()
        self.assertEqual((question.sample_input, question.sample_output), ("", ""))
        self.assertEqual(question.test_cases.count(), 2)
        self.assertEqual(question.test_cases.first().pk, first_test_id)
        self.assertEqual(question.test_cases.first().expected_output, "hidden output")

    def test_unseen_faculty_questions_tests_and_modules_are_untouched(self):
        bank = small_bank(questions=2)
        refresh_question_bank(bank, bank["category"])
        module = Module.objects.get()
        unrelated = Question.objects.create(module=module, title="Faculty custom task", slug="custom-task",
                                             description="Keep my instructions", created_by=self.faculty, is_mandatory=False)
        test = JudgeTest.objects.create(question=unrelated, expected_output="Keep my test")
        extra_module = Module.objects.create(course=module.course, name="Additional faculty module", category=module.category, order=99)
        omitted_question = module.questions.exclude(pk=unrelated.pk).last()
        before_question = Question.objects.filter(pk__in=[unrelated.pk, omitted_question.pk]).order_by("pk").values()
        before_question = list(before_question)
        bank["modules"][0]["questions"] = bank["modules"][0]["questions"][:1]
        refresh_question_bank(bank, bank["category"])
        self.assertEqual(list(Question.objects.filter(pk__in=[unrelated.pk, omitted_question.pk]).order_by("pk").values()), before_question)
        self.assertTrue(JudgeTest.objects.filter(pk=test.pk, expected_output="Keep my test").exists())
        self.assertTrue(Module.objects.filter(pk=extra_module.pk).exists())

    def test_legacy_placement_and_advanced_modules_are_adopted(self):
        for category in ("placement_training", "advanced_placement_training"):
            with self.subTest(category=category):
                bank = small_bank(category)
                data = bank["modules"][0]
                data["module_order"] = 3
                spec = BANK_SPECS[category]
                course = Course.objects.create(slug=spec["slug"], name="Keep faculty name", semester=1, available_from_semester=1)
                module = Module.objects.create(name=spec["legacy_names"][3][0], category=category, order=3, course=course)
                qdata = data["questions"][0]
                question = Question.objects.create(module=module, title=qdata["title"], slug=question_bank_slug(category, 3, qdata),
                                                   description="old task", created_by=self.faculty)
                refresh_question_bank(bank, category)
                question.refresh_from_db()
                module.refresh_from_db()
                course.refresh_from_db()
                self.assertEqual(module.name, data["module"])
                self.assertEqual(question.description, qdata["description"])
                self.assertEqual(course.available_from_semester, spec["semester"])
                self.assertEqual(course.name, "Keep faculty name")

    def test_course_alias_keeps_existing_course_id(self):
        bank = small_bank()
        course = Course.objects.create(name="Alias course", slug="placement-training", available_from_semester=1)
        refresh_question_bank(bank, bank["category"])
        self.assertEqual(Course.objects.count(), 1)
        self.assertEqual(Module.objects.get().course_id, course.pk)

    def test_third_year_legacy_script_signature_is_adopted_without_new_users(self):
        bank = small_bank("third_year_training")
        data, qdata = bank["modules"][0], bank["modules"][0]["questions"][0]
        legacy_author = User.objects.create_user("faculty_admin", role=User.Role.FACULTY)
        module = Module.objects.create(name=data["module"], order=data["module_order"],
                                       description=f"Third Year {data['module']} Module")
        question = Question.objects.create(module=module, title=qdata["title"], slug=f"{slugify(qdata['title'])}-{len(qdata['title'])}",
                                           description="legacy", created_by=legacy_author)
        users = User.objects.count()
        refresh_question_bank(bank, bank["category"])
        module.refresh_from_db()
        question.refresh_from_db()
        self.assertEqual(Module.objects.count(), 1)
        self.assertEqual(Question.objects.count(), 1)
        self.assertEqual(module.category, "third_year_training")
        self.assertEqual(module.course.slug, "third-year-training")
        self.assertEqual(question.slug, question_bank_slug(bank["category"], data["module_order"], qdata))
        self.assertEqual(question.created_by, legacy_author)
        self.assertEqual(User.objects.count(), users)

    def test_same_named_unrelated_module_is_not_adopted(self):
        bank = small_bank("third_year_training")
        data = bank["modules"][0]
        module = Module.objects.create(name=data["module"], order=data["module_order"], description="Independent faculty material")
        before = Module.objects.filter(pk=module.pk).values().get()
        refresh_question_bank(bank, bank["category"])
        self.assertEqual(Module.objects.filter(pk=module.pk).values().get(), before)
        self.assertEqual(Module.objects.count(), 2)

    def test_numbered_dbms_demo_cannot_collide_with_new_tasks(self):
        bank = small_bank("dbms_sql")
        data = bank["modules"][0]
        course = Course.objects.create(slug="dbms-sql", name="DBMS")
        module = Module.objects.create(course=course, name="Module 1: Basics of SQL", category="dbms-sql", order=1)
        old = Question.objects.create(module=module, title="SQL Query 1.1", slug="dbms-m1-q1", description="Faculty demo")
        old_test = JudgeTest.objects.create(question=old, expected_output="Demo output")
        before = Question.objects.filter(pk=old.pk).values().get()
        refresh_question_bank(bank, bank["category"])
        self.assertEqual(Question.objects.filter(pk=old.pk).values().get(), before)
        self.assertTrue(JudgeTest.objects.filter(pk=old_test.pk, expected_output="Demo output").exists())
        self.assertEqual(Question.objects.count(), 2)
        self.assertEqual(Module.objects.count(), 1)

    def test_matching_numbered_dbms_import_keeps_question_and_submission_ids(self):
        bank = small_bank("dbms_sql")
        data, qdata = bank["modules"][0], bank["modules"][0]["questions"][0]
        course = Course.objects.create(slug="dbms-sql", name="DBMS")
        module = Module.objects.create(course=course, name=data["module"], category="dbms-sql", order=1)
        old = Question.objects.create(module=module, title=qdata["title"], slug="dbms-m1-q1", description="old")
        submission = Submission.objects.create(student=self.student, question=old, code="SELECT saved;", status="accepted")
        refresh_question_bank(bank, bank["category"])
        old.refresh_from_db()
        self.assertEqual(old.slug, qdata["slug"])
        self.assertEqual(Question.objects.count(), 1)
        self.assertTrue(Submission.objects.filter(pk=submission.pk, question=old, code="SELECT saved;").exists())

    def test_different_title_slug_collision_aborts_entire_refresh(self):
        bank = small_bank(questions=2)
        refresh_question_bank(bank, bank["category"])
        second = bank["modules"][0]["questions"][1]
        Question.objects.filter(slug=question_bank_slug(bank["category"], 1, second)).update(title="Different faculty task")
        before = self.snapshot()
        bank["modules"][0]["questions"][0]["description"] += "Should roll back."
        with self.assertRaisesMessage(CommandError, "Slug collision"):
            refresh_question_bank(bank, bank["category"])
        self.assertEqual(self.snapshot(), before)

    def test_ambiguous_legacy_question_and_module_matches_abort(self):
        bank = small_bank()
        data, qdata = bank["modules"][0], bank["modules"][0]["questions"][0]
        module = Module.objects.create(name=data["module"], category=bank["category"])
        for suffix in (1, 2):
            Question.objects.create(module=module, title=qdata["title"], slug=f"{slugify(qdata['title'])}-{suffix}", description="old")
        before = self.snapshot()
        with self.assertRaisesMessage(CommandError, "Ambiguous legacy questions"):
            refresh_question_bank(bank, bank["category"])
        self.assertEqual(self.snapshot(), before)
        Module.objects.create(name=module.name, category=module.category)
        before = self.snapshot()
        with self.assertRaisesMessage(CommandError, "Ambiguous legacy modules"):
            refresh_question_bank(bank, bank["category"])
        self.assertEqual(self.snapshot(), before)

    def test_ambiguous_course_aliases_abort(self):
        bank = small_bank()
        for slug in ("technical-placement-training", "placement-training"):
            Course.objects.create(name=slug, slug=slug)
        before = self.snapshot()
        with self.assertRaisesMessage(CommandError, "Multiple legacy courses"):
            refresh_question_bank(bank, bank["category"])
        self.assertEqual(self.snapshot(), before)

    def test_test_case_write_failure_rolls_back_content_samples_and_tests(self):
        bank = small_bank()
        refresh_question_bank(bank, bank["category"])
        before = self.snapshot()
        data = bank["modules"][0]["questions"][0]
        data["description"] += "Must roll back."
        data["test_cases"][0]["expected_output"] = "changed sample"
        data["test_cases"].append({"input": "extra", "expected_output": "extra", "is_sample": False})
        with patch("core.question_banks.TestCase.objects.create", side_effect=RuntimeError("database unavailable")):
            with self.assertRaises(RuntimeError):
                refresh_question_bank(bank, bank["category"])
        self.assertEqual(self.snapshot(), before)

    def test_new_bank_write_failure_leaves_no_partial_course(self):
        before = self.snapshot()
        bank = small_bank()
        with patch("core.question_banks.TestCase.objects.create", side_effect=RuntimeError("database unavailable")):
            with self.assertRaises(RuntimeError):
                refresh_question_bank(bank, bank["category"])
        self.assertEqual(self.snapshot(), before)

    def test_invalid_payloads_fail_before_writes(self):
        base = small_bank()
        mutants = []
        for field, value in (("difficulty", "unknown"), ("language_id", 999), ("time_limit", float("nan")),
                             ("memory_limit_kb", -1), ("level", 0), ("is_mandatory", "true"),
                             ("starter_codes", {"71": 123}), ("level_range", "x" * 33), ("description", "")):
            bank = deepcopy(base)
            bank["modules"][0]["questions"][0][field] = value
            mutants.append(bank)
        for tests in ([], [{"input": "a", "expected_output": "b", "is_sample": True}],
                      [{"input": "a", "expected_output": None, "is_sample": False}]):
            bank = deepcopy(base)
            bank["modules"][0]["questions"][0]["test_cases"] = tests
            mutants.append(bank)
        bank = deepcopy(base)
        bank["modules"][0]["module_order"] = -1
        mutants.append(bank)
        bank = deepcopy(base)
        bank["modules"].append(deepcopy(bank["modules"][0]))
        mutants.append(bank)
        bank = deepcopy(base)
        bank["modules"][0]["questions"].append(deepcopy(bank["modules"][0]["questions"][0]))
        mutants.append(bank)
        before = self.snapshot()
        for bank in mutants:
            with self.subTest(bank=bank):
                with self.assertRaises(CommandError):
                    refresh_question_bank(bank, bank["category"])
                self.assertEqual(self.snapshot(), before)

    def test_dbms_language_cannot_be_silently_coerced(self):
        bank = small_bank("dbms_sql")
        bank["modules"][0]["questions"][0]["language_id"] = 50
        with self.assertRaisesMessage(CommandError, "must use SQL"):
            validate_question_bank(bank, bank["category"])
