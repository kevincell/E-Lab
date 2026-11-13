"""Work-preserving assignments, consistent progress and terminal judge states."""
import importlib
import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from django.core.cache import cache
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    AssignedQuestion, Course, Module, ModuleQuestionAssignment, PointsLedger,
    Question, StudentQuestionHint, Submission, SubQuestion, SubQuestionTestCase, TestCase as JudgeTest, User,
)
from .services import (
    completed_question_ids, evaluate_submission, get_or_create_module_assignment,
    module_question_quota, overall_percentage, progress_counts_for_modules,
    submission_feedback, sync_assignment_completion, update_progress,
)


class LifecycleBase(TestCase):
    def setUp(self):
        cache.clear()
        self.student = User.objects.create_user("lifecycle-student", password="pw", semester=5)
        self.faculty = User.objects.create_user("lifecycle-faculty", password="pw", role=User.Role.FACULTY)
        self.course = Course.objects.create(name="Course", slug="lifecycle-course")
        self.module = Module.objects.create(name="Module", course=self.course)

    def questions(self, count, difficulty="easy", module=None):
        module = module or self.module
        return [Question.objects.create(
            module=module, title=f"{difficulty}-{i}", slug=f"{difficulty}-{i}",
            description="Read the input and print the result.", difficulty=difficulty,
            is_mandatory=(i == 0),
        ) for i in range(count)]

    def submit(self, question, status="accepted", **kwargs):
        return Submission.objects.create(student=self.student, question=question, code="saved code", status=status, **kwargs)

    def slot(self, assignment, question, order, **kwargs):
        return AssignedQuestion.objects.create(assignment=assignment, question=question, order=order, **kwargs)


class QuotaAndProgressTests(LifecycleBase):
    def test_regular_quota_cannot_be_satisfied_by_extra_easy_answers(self):
        easy = self.questions(8)
        self.questions(5, "medium")
        self.questions(4, "hard")
        for question in easy:
            self.submit(question)
        stats = progress_counts_for_modules([self.student.pk], [self.module])[self.student.pk, self.module.pk]
        self.assertEqual((stats["total"], stats["completed"], stats["attempted"]), (12, 5, 5))
        self.assertAlmostEqual(overall_percentage(self.student, self.course), 100 * 5 / 12)
        self.assertEqual(update_progress(self.student, self.module).completed, 5)

    def test_default_assignments_use_authoritative_level_quotas(self):
        for level, quota in (("easy", 5), ("medium", 4), ("hard", 3)):
            self.questions(8, level)
            assignment = get_or_create_module_assignment(self.student, self.module, level)
            self.assertEqual(assignment.assigned_questions.count(), quota)
            self.assertEqual(set(assignment.assigned_questions.values_list("question__difficulty", flat=True)), {level})

    def test_quotas_are_capped_by_available_questions(self):
        self.questions(2)
        self.questions(1, "medium")
        self.assertEqual(module_question_quota(self.module), 3)
        self.assertEqual(get_or_create_module_assignment(self.student, self.module).assigned_questions.count(), 2)
        self.assertEqual(get_or_create_module_assignment(self.student, self.module, "hard").assigned_questions.count(), 0)

    def test_flat_categories_have_one_assignment_across_all_levels(self):
        for category, quota in (("placement_training", 7), ("advanced_placement_training", 7), ("dbms-sql", 5)):
            module = Module.objects.create(name=category, course=self.course, category=category)
            self.questions(4, module=module)
            self.questions(4, "medium", module=module)
            self.questions(4, "hard", module=module)
            assignments = [get_or_create_module_assignment(self.student, module, level) for level in ("easy", "medium", "hard", "all")]
            self.assertEqual(len({a.pk for a in assignments}), 1)
            self.assertEqual(assignments[0].difficulty, "all")
            self.assertEqual(assignments[0].assigned_questions.count(), quota)

    def test_dbms_main_requires_every_active_part(self):
        self.module.category = "dbms-sql"
        self.module.save()
        question = self.questions(1)[0]
        parts = [SubQuestion.objects.create(main_question=question, type=kind, title=kind, slug=kind,
                                           description="SQL task", language_id=82) for kind in ("select", "insert", "update")]
        assignment = get_or_create_module_assignment(self.student, self.module)
        self.submit(question)  # a legacy accepted main row cannot bypass the parts
        self.submit(question, subquestion=parts[0])
        self.submit(question, subquestion=parts[0])  # duplicates do not count twice
        self.assertEqual(completed_question_ids(self.student, [question]), set())
        self.assertEqual(update_progress(self.student, self.module).completed, 0)
        self.assertIsNone(sync_assignment_completion(assignment)[0].completed_at)
        self.submit(question, subquestion=parts[1])
        self.assertEqual(completed_question_ids(self.student, [question]), set())
        self.submit(question, subquestion=parts[2])
        self.assertEqual(completed_question_ids(self.student, [question]), {question.pk})
        self.assertEqual(update_progress(self.student, self.module).percentage, 100)
        self.assertIsNotNone(sync_assignment_completion(assignment)[0].completed_at)

    def test_inactive_parts_do_not_block_completion(self):
        question = self.questions(1)[0]
        part = SubQuestion.objects.create(main_question=question, type="select", title="part", slug="part", description="d")
        SubQuestion.objects.create(main_question=question, type="update", title="archived", slug="archived", description="d", is_active=False)
        self.submit(question, subquestion=part)
        self.assertEqual(completed_question_ids(self.student, [question]), {question.pk})

    def test_student_and_faculty_cards_ignore_stale_slot_timestamps(self):
        self.student.semester = 1
        self.student.save(update_fields=["semester"])
        questions = self.questions(6)
        assignment = ModuleQuestionAssignment.objects.create(student=self.student, module=self.module)
        self.slot(assignment, questions[0], 1, completed_at=timezone.now())
        self.submit(questions[-1])  # the accepted question need not be in a legacy slot
        self.client.force_login(self.student)
        student_page = self.client.get(reverse("dashboard"), {"course": self.course.pk})
        self.assertEqual(student_page.context["module_cards"][0]["module_completed"], 1)
        self.client.force_login(self.faculty)
        faculty_page = self.client.get(reverse("faculty_student_detail", args=[self.student.pk]))
        card = faculty_page.context["module_cards"][0]
        self.assertEqual((card["module_completed"], card["module_total"]), (1, 5))
        self.assertEqual(card["question_statuses"].count("completed"), 1)
        self.assertEqual(card["questions_with_subs"][0]["question"].pk, questions[-1].pk)


class AssignmentRepairTests(LifecycleBase):
    def test_legacy_flat_assignments_merge_without_losing_work(self):
        self.module.category = "placement_training"
        self.module.save()
        questions = self.questions(10)
        old = ModuleQuestionAssignment.objects.create(student=self.student, module=self.module, difficulty="easy")
        other = ModuleQuestionAssignment.objects.create(student=self.student, module=self.module, difficulty="medium")
        original = self.slot(old, questions[0], 1, unlocked_at=timezone.now() - timedelta(days=1))
        self.slot(other, questions[0], 1)
        worked = self.slot(other, questions[1], 2)
        submission = self.submit(questions[1], "wrong_answer")
        merged = get_or_create_module_assignment(self.student, self.module, "hard")
        self.assertEqual(ModuleQuestionAssignment.objects.filter(student=self.student, module=self.module).count(), 1)
        self.assertEqual(merged.assigned_questions.count(), 7)
        self.assertTrue(merged.assigned_questions.filter(pk=original.pk).exists())
        self.assertTrue(merged.assigned_questions.filter(pk=worked.pk).exists())
        self.assertTrue(Submission.objects.filter(pk=submission.pk, code="saved code").exists())

    def test_stale_unattempted_slots_removed_and_worked_slots_retained(self):
        questions = self.questions(8)
        assignment = ModuleQuestionAssignment.objects.create(student=self.student, module=self.module)
        unused = self.slot(assignment, questions[0], 1)
        worked = self.slot(assignment, questions[1], 2)
        self.submit(questions[1], "wrong_answer")
        Question.objects.filter(pk__in=[questions[0].pk, questions[1].pk]).update(is_active=False)
        assignment = get_or_create_module_assignment(self.student, self.module)
        self.assertFalse(AssignedQuestion.objects.filter(pk=unused.pk).exists())
        self.assertTrue(AssignedQuestion.objects.filter(pk=worked.pk).exists())
        self.assertEqual(assignment.assigned_questions.filter(question__is_active=True).count(), 5)
        self.assertEqual(len(sync_assignment_completion(assignment)), 5)

    def test_surplus_work_does_not_block_quota_completion(self):
        questions = self.questions(8)
        assignment = ModuleQuestionAssignment.objects.create(student=self.student, module=self.module)
        for i, question in enumerate(questions, 1):
            self.slot(assignment, question, i)
            self.submit(question, "accepted" if i <= 5 else "wrong_answer")
        assignment = get_or_create_module_assignment(self.student, self.module)
        self.assertEqual(assignment.assigned_questions.count(), 8)
        assignment.refresh_from_db()
        self.assertIsNotNone(assignment.completed_at)

    def test_undersized_legacy_assignment_is_refilled(self):
        questions = self.questions(8)
        assignment = ModuleQuestionAssignment.objects.create(student=self.student, module=self.module, completed_at=timezone.now())
        self.slot(assignment, questions[0], 1, completed_at=timezone.now())
        self.submit(questions[0])
        assignment = get_or_create_module_assignment(self.student, self.module)
        self.assertEqual(assignment.assigned_questions.count(), 5)
        assignment.refresh_from_db()
        self.assertIsNone(assignment.completed_at)

    def test_migration_merges_slots_but_not_submissions_or_hints(self):
        self.module.category = "dbms-sql"
        self.module.save()
        questions = self.questions(2)
        old = ModuleQuestionAssignment.objects.create(student=self.student, module=self.module, difficulty="easy")
        other = ModuleQuestionAssignment.objects.create(student=self.student, module=self.module, difficulty="hard")
        earlier = timezone.now() - timedelta(days=1)
        first = self.slot(old, questions[0], 1, unlocked_at=timezone.now())
        self.slot(other, questions[0], 1, unlocked_at=earlier, completed_at=earlier)
        second = self.slot(other, questions[1], 2)
        submission = self.submit(questions[1])
        hint = StudentQuestionHint.objects.create(student=self.student, question=questions[0], hint_number=1, hint_text="Keep this hint")
        apps = MigrationExecutor(connection).loader.project_state([("core", "0032_hint_context_identity")]).apps
        migration = importlib.import_module("core.migrations.0033_canonical_assignments")
        migration.merge_flat_assignments(apps, SimpleNamespace(connection=connection))
        old.refresh_from_db()
        self.assertEqual(old.difficulty, "all")
        first.refresh_from_db()
        self.assertEqual(first.unlocked_at, earlier)
        self.assertEqual(first.completed_at, earlier)
        self.assertTrue(AssignedQuestion.objects.filter(pk=second.pk, assignment=old).exists())
        self.assertFalse(ModuleQuestionAssignment.objects.filter(pk=other.pk).exists())
        self.assertTrue(Submission.objects.filter(pk=submission.pk).exists())
        self.assertTrue(StudentQuestionHint.objects.filter(pk=hint.pk, hint_text="Keep this hint").exists())


class JudgeTerminalStateTests(LifecycleBase):
    def setUp(self):
        super().setUp()
        self.question = self.questions(1)[0]
        JudgeTest.objects.create(question=self.question, stdin="1", expected_output="1")
        self.submission = self.submit(self.question, "pending")

    @patch("core.services.run_code", return_value={"status_id": 3, "stdout": "1", "time": "0.1", "memory": 10})
    def test_duplicate_delivery_runs_and_awards_only_once(self, runner):
        evaluate_submission(self.submission.pk)
        evaluate_submission(self.submission.pk)
        runner.assert_called_once()
        self.assertEqual(PointsLedger.objects.filter(submission=self.submission).count(), 1)

    @patch("core.services.run_code")
    def test_running_or_manual_rows_cannot_be_claimed(self, runner):
        for status, manual in (("running", False), ("pending", True), ("accepted", True), ("internal_error", False)):
            Submission.objects.filter(pk=self.submission.pk).update(status=status, manually_graded=manual)
            evaluate_submission(self.submission.pk)
            self.submission.refresh_from_db()
            self.assertEqual(self.submission.status, status)
        runner.assert_not_called()

    def test_late_worker_cannot_revive_an_expired_submission(self):
        def expire(*args, **kwargs):
            Submission.objects.filter(pk=self.submission.pk).update(status="internal_error", error_output="Expired")
            return {"status_id": 3, "stdout": "1"}
        with patch("core.services.run_code", side_effect=expire):
            evaluate_submission(self.submission.pk)
        self.submission.refresh_from_db()
        self.assertEqual((self.submission.status, self.submission.error_output), ("internal_error", "Expired"))
        self.assertFalse(PointsLedger.objects.exists())

    def test_worker_cannot_overwrite_a_manual_grade(self):
        def grade(*args, **kwargs):
            Submission.objects.filter(pk=self.submission.pk).update(status="accepted", score=100,
                manually_graded=True, graded_by=self.faculty, judge_output="Faculty decision")
            return {"status_id": 4, "stdout": "wrong"}
        with patch("core.services.run_code", side_effect=grade):
            evaluate_submission(self.submission.pk)
        self.submission.refresh_from_db()
        self.assertEqual((self.submission.status, self.submission.score, self.submission.judge_output), ("accepted", 100, "Faculty decision"))
        self.assertEqual(self.submission.graded_by, self.faculty)

    def test_no_tests_and_sandbox_errors_are_honest_terminal_failures(self):
        self.question.test_cases.all().delete()
        result = evaluate_submission(self.submission.pk)
        self.assertEqual(result.status, "internal_error")
        self.assertEqual(result.score, 0)
        self.assertFalse(PointsLedger.objects.exists())

    @patch("core.views.evaluate_submission_task.delay", side_effect=RuntimeError("private queue credentials"))
    def test_queue_failure_keeps_code_and_returns_a_safe_terminal_status(self, _delay):
        self.submission.delete()
        get_or_create_module_assignment(self.student, self.module)
        self.client.force_login(self.student)
        response = self.client.post("/api/submissions/", data=json.dumps({"question": self.question.pk, "code": "keep my code"}), content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["status"], "internal_error")
        self.assertEqual(Submission.objects.get().code, "keep my code")
        self.assertNotIn("credentials", response.content.decode())

    def test_unauthorized_result_page_does_not_expire_another_students_work(self):
        outsider = User.objects.create_user("outsider", password="pw")
        Submission.objects.filter(pk=self.submission.pk).update(submitted_at=timezone.now() - timedelta(hours=1))
        self.client.force_login(outsider)
        response = self.client.get(reverse("submission_detail", args=[self.submission.pk]))
        self.assertEqual(response.status_code, 403)
        self.submission.refresh_from_db()
        self.assertEqual(self.submission.status, "pending")
        self.client.get(reverse("dashboard"))
        self.submission.refresh_from_db()
        self.assertEqual(self.submission.status, "pending")


class FeedbackPrivacyTests(LifecycleBase):
    def setUp(self):
        super().setUp()
        self.question = self.questions(1)[0]
        self.submission = self.submit(self.question, "runtime_error", judge_output=json.dumps([
            {"is_sample": True, "stdin": "PUBLIC INPUT", "expected": "PUBLIC EXPECTED", "actual": "PUBLIC OUTPUT", "passed": False, "status": "wrong_answer"},
            {"is_sample": False, "stdin": "SECRET INPUT", "expected": "SECRET EXPECTED", "actual": "SECRET OUTPUT", "error": "SECRET STDERR", "passed": False, "status": "runtime_error"},
        ]), error_output="SECRET STDERR")

    def test_result_page_and_all_submission_apis_redact_hidden_data(self):
        self.client.force_login(self.student)
        for path in (reverse("submission_detail", args=[self.submission.pk]), f"/api/submissions/{self.submission.pk}/",
                     "/api/submissions/", f"/api/submission-latest/latest/?question_id={self.question.pk}"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            body = response.content.decode()
            for secret in ("SECRET INPUT", "SECRET EXPECTED", "SECRET OUTPUT", "SECRET STDERR"):
                self.assertNotIn(secret, body, path)
            self.assertIn("PUBLIC INPUT", body, path)

    def test_faculty_can_inspect_hidden_feedback(self):
        self.client.force_login(self.faculty)
        response = self.client.get(reverse("submission_detail", args=[self.submission.pk]))
        self.assertContains(response, "SECRET INPUT")
        self.assertContains(response, "SECRET STDERR")

    def test_legacy_feedback_blobs_and_invalid_statuses_are_not_disclosed(self):
        self.submission.judge_output = "SECRET LEGACY BLOB"
        self.assertEqual(submission_feedback(self.submission)[0], "[]")
        self.submission.judge_output = json.dumps([{"status": "SECRET LEGACY BLOB", "actual": "SECRET", "passed": True}])
        self.assertNotIn("SECRET", submission_feedback(self.submission)[0])

    def test_compile_diagnostics_remain_useful(self):
        self.submission.status = "compile_error"
        self.submission.error_output = "Line 3: missing semicolon"
        self.assertEqual(submission_feedback(self.submission)[1], "Line 3: missing semicolon")


class SubquestionWorkflowTests(LifecycleBase):
    def setUp(self):
        super().setUp()
        self.module.category = "dbms-sql"
        self.module.save(update_fields=["category"])
        self.question = self.questions(1)[0]
        self.question.starter_code = "#include <stdio.h>\n"
        self.question.save(update_fields=["starter_code"])
        self.part = SubQuestion.objects.create(
            main_question=self.question, type="insert", title="Insert rows", slug="insert-rows",
            description="Insert a row into the given SQLite table.", language_id=82,
            starter_code="-- Write your SQL here", time_limit=1.5, memory_limit_kb=32768,
            sample_input="PART FALLBACK INPUT", sample_output="PART FALLBACK OUTPUT",
        )
        JudgeTest.objects.create(question=self.question, stdin="MAIN INPUT", expected_output="MAIN OUTPUT", is_sample=True)
        SubQuestionTestCase.objects.create(subquestion=self.part, stdin="PART PUBLIC INPUT", expected_output="PART PUBLIC OUTPUT", is_sample=True)
        SubQuestionTestCase.objects.create(subquestion=self.part, stdin="PRIVATE PART INPUT", expected_output="PRIVATE PART OUTPUT", is_sample=False)
        get_or_create_module_assignment(self.student, self.module)
        self.client.force_login(self.student)

    def post(self, path, **overrides):
        payload = {"question": self.question.pk, "subquestion": self.part.pk, "code": "SELECT 1;", "language_id": 50}
        payload.update(overrides)
        return self.client.post(path, data=json.dumps(payload), content_type="application/json")

    @patch("core.views.evaluate_submission_task.delay")
    def test_submission_keeps_the_selected_part_and_its_language(self, queue):
        response = self.post("/api/submissions/")
        self.assertEqual(response.status_code, 201)
        data = response.json()
        submission = Submission.objects.get(pk=data["id"])
        self.assertEqual((submission.question_id, submission.subquestion_id, submission.language_id),
                         (self.question.pk, self.part.pk, 82))
        self.assertEqual((data["subquestion"], data["subquestion_type"], data["status_display"]), (self.part.pk, "insert", "Pending"))
        queue.assert_called_once_with(submission.pk)
        with patch("core.services.run_code", return_value={"status_id": 3, "stdout": "PRIVATE PART OUTPUT"}) as runner:
            evaluate_submission(submission.pk)
        runner.assert_called_once()
        self.assertEqual(runner.call_args.args[0], "sql")
        self.assertEqual(runner.call_args.kwargs["stdin"], "PRIVATE PART INPUT")
        self.assertEqual(runner.call_args.kwargs["time_limit"], 1.5)
        self.assertNotIn("#include", runner.call_args.kwargs["source_code"])
        result = self.client.get(f"/api/submissions/{submission.pk}/").json()
        self.assertEqual(result["status"], "accepted")
        self.assertNotIn("PRIVATE PART", json.dumps(result))

    @patch("core.views.sandbox_run_code", return_value={"status_id": 3, "stdout": "PART PUBLIC OUTPUT", "status": "Accepted"})
    def test_sample_run_uses_only_part_public_fixtures_starter_and_limits(self, runner):
        response = self.post("/api/run/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("PRIVATE PART", response.content.decode())
        self.assertNotIn("MAIN INPUT", response.content.decode())
        runner.assert_called_once_with("sql", source_code="SELECT 1;", stdin="PART PUBLIC INPUT",
                                       expected_output="PART PUBLIC OUTPUT", time_limit=1.5, memory_limit_kb=32768)

    @patch("core.views.sandbox_run_code", return_value={"status_id": 3, "stdout": "PART FALLBACK OUTPUT"})
    def test_sample_fallback_is_from_the_part_never_a_hidden_test(self, runner):
        self.part.test_cases.filter(is_sample=True).delete()
        response = self.post("/api/run/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(runner.call_args.kwargs["stdin"], "PART FALLBACK INPUT")
        self.assertEqual(runner.call_args.kwargs["expected_output"], "PART FALLBACK OUTPUT")
        self.assertNotIn("PRIVATE PART", response.content.decode())

    @patch("core.views.sandbox_run_code")
    def test_custom_execution_is_not_graded_but_never_calls_a_failure_passed(self, runner):
        for status, passed in ((3, True), (4, False), (6, False), (11, False), (5, False), (13, False)):
            with self.subTest(status=status):
                cache.clear()
                runner.return_value = {"status_id": status, "stdout": "value", "status": "Wrong Answer" if status == 4 else "Error"}
                response = self.post("/api/run/", custom_input="")
                self.assertEqual(response.status_code, 200)
                result = response.json()["tests"][0]
                self.assertEqual(result["passed"], passed)
                if passed:
                    self.assertEqual(result["status"], "Executed")
                self.assertEqual(runner.call_args.args[0], "sql")
                self.assertEqual(runner.call_args.kwargs["stdin"], "")

    @patch("core.views.evaluate_submission_task.delay")
    @patch("core.views.sandbox_run_code")
    def test_missing_inactive_mismatched_and_unknown_parts_are_rejected(self, runner, queue):
        other_question = Question.objects.create(module=self.module, title="Other", slug="other", description="Other task")
        other = SubQuestion.objects.create(main_question=other_question, type="select", title="Other part", slug="other-part", description="d")
        inactive = SubQuestion.objects.create(main_question=self.question, type="update", title="Inactive", slug="inactive", description="d", is_active=False)
        for path in ("/api/run/", "/api/submissions/"):
            for part in (None, inactive.pk, other.pk, -1, "not-an-id"):
                with self.subTest(path=path, part=part):
                    self.assertEqual(self.post(path, subquestion=part).status_code, 400)
            payload = {"question": self.question.pk, "code": "SELECT 1;"}
            self.assertEqual(self.client.post(path, data=json.dumps(payload), content_type="application/json").status_code, 400)
        self.assertFalse(Submission.objects.exists())
        runner.assert_not_called()
        queue.assert_not_called()
        # Invalid targets do not consume the run/submission cooldown.
        runner.return_value = {"status_id": 3}
        self.assertEqual(self.post("/api/run/").status_code, 200)
        self.assertEqual(self.post("/api/submissions/").status_code, 201)

    @patch("core.views.evaluate_submission_task.delay")
    @patch("core.views.sandbox_run_code")
    def test_parts_do_not_bypass_assignment_authorization(self, runner, queue):
        outsider = User.objects.create_user("unassigned-part-student")
        self.client.force_login(outsider)
        for path in ("/api/run/", "/api/submissions/"):
            self.assertEqual(self.post(path).status_code, 403)
        self.assertFalse(Submission.objects.exists())
        runner.assert_not_called()
        queue.assert_not_called()

    @patch("core.views.evaluate_submission_task.delay")
    def test_main_only_questions_still_work_without_a_part(self, queue):
        self.part.is_active = False
        self.part.save(update_fields=["is_active"])
        response = self.post("/api/submissions/", subquestion=None, language_id=71)
        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.json()["subquestion"])
        self.assertEqual(response.json()["language_id"], 50)

    @patch("core.views.sandbox_run_code", side_effect=RuntimeError("sandbox password=private"))
    def test_run_errors_do_not_disclose_service_secrets(self, _runner):
        response = self.post("/api/run/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["tests"][0]["passed"])
        self.assertNotIn("password", response.content.decode())
        self.assertIn("unavailable", response.json()["tests"][0]["error"])

    def test_invalid_run_request_types_fail_safely(self):
        for payload in ([], None, {"question": self.question.pk, "code": ["SQL"]},
                        {"question": self.question.pk, "code": "SQL", "custom_input": {"x": 1}}):
            with self.subTest(payload=payload):
                response = self.client.post("/api/run/", data=json.dumps(payload), content_type="application/json")
                self.assertEqual(response.status_code, 400)

    @patch("core.views.evaluate_submission_task.delay")
    def test_non_ajax_form_submits_the_displayed_part(self, queue):
        url = reverse("question_detail", args=[self.question.pk]) + "?subtype=insert"
        response = self.client.post(url, {"code": "SELECT 1;", "subquestion": self.part.pk, "language_id": "50"})
        self.assertEqual(response.status_code, 302)
        submission = Submission.objects.get()
        self.assertEqual((submission.subquestion_id, submission.language_id), (self.part.pk, 82))
        self.assertEqual(response.url, reverse("submission_detail", args=[submission.pk]))
        queue.assert_called_once_with(submission.pk)

    @patch("core.views.evaluate_submission_task.delay")
    def test_non_ajax_form_cannot_silently_switch_parts(self, queue):
        other = SubQuestion.objects.create(main_question=self.question, type="select", title="Select", slug="select", description="d")
        url = reverse("question_detail", args=[self.question.pk]) + "?subtype=insert"
        for payload in ({"code": "SELECT 1;"}, {"code": "SELECT 1;", "subquestion": other.pk}):
            self.assertEqual(self.client.post(url, payload).status_code, 200)
        self.assertFalse(Submission.objects.exists())
        queue.assert_not_called()
