"""Rendered-template, workflow-API and JavaScript regressions."""
import json
import re
import shutil
import subprocess
from unittest.mock import patch

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import (
    AssignedQuestion,
    GeneratedHintSet,
    Module,
    ModuleQuestionAssignment,
    Question,
    StudentQuestionHint,
    Submission,
    SubQuestion,
    SubQuestionTestCase,
    TestCase as JudgeTest,
    User,
)


def _find_working_node():
    for name in ("node", "nodejs"):
        path = shutil.which(name)
        if not path:
            continue
        try:
            probe = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=5)
        except Exception:
            continue
        if probe.returncode == 0:
            return path
    return None


def javascript(path):
    """Syntax-check a JavaScript file with an available node binary."""
    node = _find_working_node()
    if not node:
        return None
    return subprocess.run([node, "--check", path], capture_output=True, text=True)


class FrontendStaticTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.client = Client()

    def test_shared_workflow_script_is_parseable_and_truthful(self):
        result = javascript("static/js/workflow.js")
        if result is None:
            self.skipTest("working node binary unavailable")
        self.assertEqual(result.returncode, 0, result.stderr)
        source = open("static/js/workflow.js", encoding="utf-8").read()
        self.assertIn('"done", "failed"', source)
        self.assertNotIn('"complete", "failed"', source)
        self.assertIn("pagehide", source)
        self.assertIn("X-CSRFToken", source)

    def test_base_includes_workflow_before_page_scripts(self):
        source = open("templates/base.html", encoding="utf-8").read()
        self.assertLess(source.index("js/workflow.js"), source.index("components/faculty_agent_widget.html"))

    def test_question_and_submission_templates_render_server_side(self):
        user = User.objects.create_user("frontend-author", password="pw", semester=5)
        module = Module.objects.create(name="Frontend module", category="c_programming", is_active=True)
        question = Question.objects.create(
            module=module, title="Add values", slug="add-values", description="Read two integers and print their sum.",
            language_id=50, starter_code="int main(void) { return 0; }", allow_multiple_languages=True,
        )
        JudgeTest.objects.create(question=question, stdin="1 2", expected_output="3", is_sample=True)
        assignment = ModuleQuestionAssignment.objects.create(student=user, module=module, difficulty="easy")
        AssignedQuestion.objects.create(assignment=assignment, question=question, order=1, unlocked_at=timezone.now())
        self.client.force_login(user)
        response = self.client.get(reverse("question_detail", args=[question.pk]))
        self.assertContains(response, "Add values")
        self.assertContains(response, "js/workflow.js")

        submission = Submission.objects.create(
            student=user, question=question, code="int main(void) { return 0; }", language_id=50,
            status=Submission.Status.PENDING, score=0, judge_output="[]",
        )
        response = self.client.get(reverse("submission_detail", args=[submission.pk]))
        self.assertContains(response, "Submission #")
        self.assertContains(response, "Saved submission")
        self.assertContains(response, "judging-resume-btn")
        self.assertContains(response, "Checking the status")

    def test_dbms_part_page_renders_part_title_public_fixture_and_draft_controls(self):
        user = User.objects.create_user("dbms-frontend-author", password="pw", semester=5)
        module = Module.objects.create(name="SQL frontend", category="dbms-sql", is_active=True)
        question = Question.objects.create(
            module=module, title="Marks tasks", slug="marks-tasks", description="Main task",
            language_id=50, starter_code="int main(void) { return 0; }",
        )
        part = SubQuestion.objects.create(
            main_question=question, type="insert", title="Insert marks", slug="insert-marks", description="Insert a row.",
            language_id=82, starter_code="-- insert starter", sample_input="PUBLIC SETUP", sample_output="PUBLIC RESULT",
            time_limit=1.5,
        )
        SubQuestionTestCase.objects.create(subquestion=part, stdin="PUBLIC SETUP", expected_output="PUBLIC RESULT", is_sample=True)
        SubQuestionTestCase.objects.create(subquestion=part, stdin="PRIVATE SETUP", expected_output="PRIVATE RESULT", is_sample=False)
        assignment = ModuleQuestionAssignment.objects.create(student=user, module=module, difficulty="all")
        AssignedQuestion.objects.create(assignment=assignment, question=question, order=1, unlocked_at=timezone.now())
        self.client.force_login(user)
        response = self.client.get(reverse("question_detail", args=[question.pk]) + "?subtype=insert")
        body = response.content.decode()
        self.assertContains(response, "Insert marks")
        self.assertContains(response, "PUBLIC SETUP")
        self.assertContains(response, "-- insert starter")
        self.assertNotIn("PRIVATE SETUP", body)
        self.assertNotIn("Main task", body)
        self.assertIn("codeByLanguage", body)
        self.assertIn("submission-tracker", body)
        self.assertIn("hint-resume-btn", body)

    def test_faculty_widget_uses_actual_report_fields_and_shared_polling(self):
        source = open("templates/components/faculty_agent_widget.html", encoding="utf-8").read()
        script = re.search(r"<script>\s*(.*?)\s*</script>", source, re.S).group(1)
        self.assertIn("workflow.poll", script)
        self.assertIn("workflow.jobTerminal", script)
        self.assertIn("generation-checkpoint-list", script)
        self.assertIn("validation-detail", script)
        self.assertIn("execution_check", script)
        self.assertIn("starter_check", script)
        self.assertIn("grounding_terms", script)
        self.assertIn("corrected", script)
        self.assertIn("correct", script)
        self.assertIn("failed", script)
        self.assertIn("resume", script)
        self.assertNotIn("passed all ${q.test_cases.length} tests", source)
        self.assertNotIn("setTimeout(() => pollJob", source)


class FrontendWorkflowApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.student = User.objects.create_user("workflow-author", password="pw", semester=5)
        self.module = Module.objects.create(name="Workflow module", category="dbms-sql", is_active=True)
        self.question = Question.objects.create(
            module=self.module, title="Marks tasks", slug="marks-tasks", description="Main task", language_id=50,
        )
        self.part = SubQuestion.objects.create(
            main_question=self.question, type="select", title="Highest mark", slug="highest-mark", description="Return the highest mark.",
            language_id=82, starter_code="-- starter", sample_input="PUBLIC SETUP", sample_output="PUBLIC RESULT", time_limit=1.5,
        )
        SubQuestionTestCase.objects.create(subquestion=self.part, stdin="PUBLIC SETUP", expected_output="PUBLIC RESULT", is_sample=True)
        SubQuestionTestCase.objects.create(subquestion=self.part, stdin="PRIVATE SETUP", expected_output="PRIVATE RESULT", is_sample=False)
        assignment = ModuleQuestionAssignment.objects.create(student=self.student, module=self.module, difficulty="all")
        AssignedQuestion.objects.create(assignment=assignment, question=self.question, order=1, unlocked_at=timezone.now())
        self.client.force_login(self.student)

    def test_hints_return_selected_part_context_and_preserve_existing_unlocks(self):
        for _ in range(3):
            response = self.client.post(
                reverse("unlock_question_hint_api", args=[self.question.pk]),
                data=json.dumps({"language_id": 50, "subquestion": self.part.pk}), content_type="application/json",
            )
            self.assertEqual(response.status_code, 200, response.content)
        data = self.client.get(
            reverse("question_hints_api", args=[self.question.pk]), {"language_id": 50, "subquestion": self.part.pk}
        ).json()
        self.assertEqual((data["question"], data["subquestion"], data["language"]), (self.question.pk, self.part.pk, "sql"))
        self.assertEqual((data["unlocked_count"], data["max_hints"]), (3, 3))
        self.assertIn("Highest mark", data["hints"][0]["hint_text"])
        self.assertNotIn("PRIVATE SETUP", json.dumps(data))
        self.assertNotIn("Main task", json.dumps(data))

    def test_hints_reject_invalid_part_types_and_do_not_create_rows(self):
        for value in (None, -1, True, 1.5, "bad", []):
            response = self.client.post(
                reverse("unlock_question_hint_api", args=[self.question.pk]),
                data=json.dumps({"language_id": 50, "subquestion": value}), content_type="application/json",
            )
            self.assertEqual(response.status_code, 400, value)
        self.assertFalse(StudentQuestionHint.objects.exists())

    def test_submission_id_roundtrip_is_exact_and_terminal_data_controls_result_ui(self):
        submission = Submission.objects.create(
            student=self.student, question=self.question, subquestion=self.part, language_id=82,
            code="SELECT 1;", status=Submission.Status.PENDING, score=0,
        )
        data = self.client.get(reverse("submission-detail", args=[submission.pk])).json()
        self.assertEqual((data["id"], data["question"], data["subquestion"]), (submission.pk, self.question.pk, self.part.pk))
        self.assertEqual((data["status"], data["status_display"]), ("pending", "Pending"))
        self.assertNotIn("PRIVATE SETUP", json.dumps(data))

    def test_latest_api_is_scoped_to_the_submission_part(self):
        main = Submission.objects.create(
            student=self.student, question=self.question, language_id=50, code="main", status=Submission.Status.ACCEPTED,
            score=100, judge_output="[]",
        )
        part = Submission.objects.create(
            student=self.student, question=self.question, subquestion=self.part, language_id=82, code="SELECT 1;",
            status=Submission.Status.PENDING, score=0,
        )
        data = self.client.get("/api/submission-latest/latest/", {"question_id": self.question.pk, "subquestion": self.part.pk}).json()
        self.assertEqual(data["submission"]["id"], part.pk)
        self.assertEqual(data["submission"]["subquestion"], self.part.pk)
        main.delete()
        data = self.client.get("/api/submission-latest/latest/", {"question_id": self.question.pk}).json()
        self.assertEqual(data["submission"]["id"], part.pk)

    def test_run_api_uses_public_part_fixtures_and_reports_truthful_terminal_status(self):
        with patch("core.views.sandbox_run_code", return_value={"status_id": 4, "stdout": "different", "status": "Wrong Answer"}) as runner:
            response = self.client.post(
                "/api/run/", data=json.dumps({
                    "question": self.question.pk, "subquestion": self.part.pk, "code": "SELECT 1;", "language_id": 50,
                    "custom_input": "CUSTOM SETUP",
                }), content_type="application/json",
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["tests"][0]["status"], "Wrong Answer")
        self.assertFalse(response.json()["tests"][0]["passed"])
        runner.assert_called_once()
        self.assertEqual(runner.call_args.kwargs["stdin"], "CUSTOM SETUP")
        self.assertEqual(runner.call_args.kwargs["expected_output"], "")
        self.assertNotIn("PRIVATE SETUP", response.content.decode())


@override_settings(SESSION_COOKIE_SECURE=False, CSRF_COOKIE_SECURE=False, DEBUG=False)
class BrowserWorkflowTests(StaticLiveServerTestCase):
    """Optional Chromium smoke tests for the editor and polling controls."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        import os
        os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
        cls.pw = None
        cls.browser = None
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            return
        # Prefer Playwright's managed build, then a system browser. An optional
        # smoke suite must skip, not fail, when no browser is installed.
        candidates = [None]
        for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
            candidate = shutil.which(name)
            if candidate and candidate not in candidates:
                candidates.append(candidate)
        playwright = sync_playwright().start()
        for candidate in candidates:
            options = {"executable_path": candidate} if candidate else {}
            try:
                cls.browser = playwright.chromium.launch(headless=True, **options)
                cls.pw = playwright
                break
            except Exception:
                continue
        if cls.browser is None:
            playwright.stop()

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "browser", None):
            cls.browser.close()
        if getattr(cls, "pw", None):
            cls.pw.stop()
        super().tearDownClass()

    def setUp(self):
        cache.clear()
        self.student = User.objects.create_user("browser-author", password="pw", semester=5)
        self.module = Module.objects.create(name="Browser module", category="dbms-sql", is_active=True)
        self.question = Question.objects.create(
            module=self.module, title="Marks tasks", slug="marks-tasks", description="Main task", language_id=50,
            allow_multiple_languages=True, proctoring_enabled=False,
        )
        self.select = SubQuestion.objects.create(
            main_question=self.question, type="select", title="Highest mark", slug="highest-mark", description="Return the highest mark.",
            language_id=82, starter_code="-- starter", sample_input="PUBLIC SETUP", sample_output="PUBLIC RESULT", time_limit=1.5,
            proctoring_enabled=False,
        )
        self.insert = SubQuestion.objects.create(
            main_question=self.question, type="insert", title="Insert mark", slug="insert-mark", description="Insert a row.",
            language_id=82, starter_code="-- insert starter", sample_input="INSERT SETUP", sample_output="INSERT RESULT", time_limit=1.5,
            proctoring_enabled=False,
        )
        SubQuestionTestCase.objects.create(subquestion=self.select, stdin="PUBLIC SETUP", expected_output="PUBLIC RESULT", is_sample=True)
        SubQuestionTestCase.objects.create(subquestion=self.insert, stdin="INSERT SETUP", expected_output="INSERT RESULT", is_sample=True)
        assignment = ModuleQuestionAssignment.objects.create(student=self.student, module=self.module, difficulty="all")
        AssignedQuestion.objects.create(assignment=assignment, question=self.question, order=1, unlocked_at=timezone.now())
        self.client.force_login(self.student)

    def page(self):
        context = self.browser.new_context(viewport={"width": 1280, "height": 900})
        context.add_cookies([{
            "name": "sessionid", "value": self.client.cookies["sessionid"].value, "url": self.live_server_url,
        }])
        return context, context.new_page()

    SET_CODE = "value => { if (typeof editor !== 'undefined' && editor) editor.setValue(value); else document.getElementById('id_code').value = value; }"
    GET_CODE = "() => (typeof editor !== 'undefined' && editor) ? editor.getValue() : document.getElementById('id_code').value"

    def set_code(self, page, value):
        page.evaluate(f"({self.SET_CODE})({json.dumps(value)})")

    def get_code(self, page):
        return page.evaluate(f"({self.GET_CODE})()")

    def test_selected_part_page_shows_a_fixed_sql_language(self):
        if self.browser is None:
            self.skipTest("Playwright browser unavailable")
        context, page = self.page()
        try:
            page.goto(f"{self.live_server_url}/questions/{self.question.pk}/?subtype=insert")
            page.wait_for_function("() => typeof editor !== 'undefined' && !!editor", timeout=20000)
            # A DBMS part is SQL-only, so the page shows a fixed badge instead
            # of a selector that could submit C against SQL fixtures.
            self.assertEqual(page.locator("#language-select").count(), 0)
            self.assertEqual(page.inner_text(".field-label + span").strip(), "SQL")
            self.assertIn("Insert mark", page.inner_text("#problem-statement"))
            self.assertIn("INSERT SETUP", page.inner_text("body"))
            self.assertNotIn("PRIVATE", page.inner_text("body"))
            self.assertNotIn("Highest mark", page.inner_text("#problem-statement"))
        finally:
            context.close()

    def test_language_drafts_survive_switching_on_a_multilingual_question(self):
        if self.browser is None:
            self.skipTest("Playwright browser unavailable")
        module = Module.objects.create(name="Browser python module", category="python_programming", is_active=True)
        question = Question.objects.create(
            module=module, title="Plus one", slug="plus-one", description="Add one.",
            language_id=50, allow_multiple_languages=True, proctoring_enabled=False,
            starter_code="#include <stdio.h>\nint main(void) { return 0; }",
            starter_codes={"71": "def solve():\n    pass\n"},
        )
        assignment = ModuleQuestionAssignment.objects.create(student=self.student, module=module, difficulty="all")
        AssignedQuestion.objects.create(assignment=assignment, question=question, order=1, unlocked_at=timezone.now())
        context, page = self.page()
        try:
            page.goto(f"{self.live_server_url}/questions/{question.pk}/")
            page.wait_for_function("() => typeof editor !== 'undefined' && !!editor", timeout=20000)
            page.select_option("#language-select", "50")
            self.set_code(page, "int answer = 41 + 1;")
            page.select_option("#language-select", "71")
            page.wait_for_timeout(200)
            self.assertIn("def solve", self.get_code(page))
            self.assertEqual(page.input_value("#submitted-language-id"), "71")
            page.select_option("#language-select", "50")
            page.wait_for_timeout(200)
            self.assertEqual(self.get_code(page), "int answer = 41 + 1;")
            self.assertEqual(page.input_value("#submitted-language-id"), "50")
        finally:
            context.close()

    def test_run_failure_stays_in_editor_with_public_feedback(self):
        if self.browser is None:
            self.skipTest("Playwright browser unavailable")
        context, page = self.page()
        try:
            page.route("**/api/run/", lambda route: route.fulfill(
                status=200, content_type="application/json",
                body=json.dumps({"tests": [{
                    "stdin": "PUBLIC SETUP", "expected": "PUBLIC RESULT", "actual": "wrong output",
                    "status": "Wrong Answer", "passed": False,
                }]}),
            ))
            page.goto(f"{self.live_server_url}/questions/{self.question.pk}/?subtype=select")
            page.wait_for_function("() => typeof editor !== 'undefined' && !!editor", timeout=20000)
            self.set_code(page, "SELECT 'wrong';")
            with page.expect_response(lambda response: "/api/run/" in response.url) as response_info:
                page.click("[data-run-button]")
            self.assertEqual(response_info.value.status, 200)
            page.wait_for_function(
                "() => document.querySelector('#results-status').textContent.includes('Failed')", timeout=20000)
            self.assertIn("Some Sample Tests Failed", page.inner_text("#results-status"))
            self.assertEqual(self.get_code(page), "SELECT 'wrong';")
            self.assertNotIn("PRIVATE SETUP", page.content())
        finally:
            context.close()

    def test_submission_polling_uses_the_confirmed_id_and_terminal_result(self):
        if self.browser is None:
            self.skipTest("Playwright browser unavailable")
        submission = Submission.objects.create(
            student=self.student, question=self.question, subquestion=self.select, language_id=82,
            code="SELECT 1;", status=Submission.Status.PENDING, score=0,
        )
        context, page = self.page()
        requests = []
        page.on("request", lambda request: requests.append(request.url) if "/api/submissions/" in request.url else None)
        try:
            page.goto(f"{self.live_server_url}/submissions/{submission.pk}/")
            page.wait_for_selector("#judging-message", timeout=20000)
            # The initial status text is transient (the first response rewrites
            # it), so assert the request identity rather than racing the text.
            page.wait_for_function("() => document.querySelector('#judging-panel').getAttribute('aria-busy') === 'true'", timeout=20000)
            self.assertTrue(requests, "the saved submission must be checked on load")
            self.assertTrue(requests[0].endswith(f"/api/submissions/{submission.pk}/"), requests[0])
            self.assertNotIn("/api/submissions/latest/", requests[0])
            submission.status = Submission.Status.ACCEPTED
            submission.score = 100
            submission.judge_output = "[]"
            submission.save(update_fields=["status", "score", "judge_output"])
            # The poll notices the terminal state and reloads the page exactly
            # once; the reloaded server render is the authoritative result.
            page.wait_for_function(
                "() => !document.querySelector('#judging-panel') || document.querySelector('#judging-panel').getAttribute('aria-busy') === 'false'",
                timeout=20000)
            page.wait_for_function(
                "() => document.querySelector('#submission-live-status') && document.querySelector('#submission-live-status').textContent === 'Accepted'",
                timeout=20000)
            self.assertIn("Accepted", page.inner_text("#submission-live-status"))
            self.assertEqual(page.locator("#judging-panel").count(), 0)
        finally:
            context.close()

    def test_hint_status_refresh_keeps_existing_tiers_and_never_spends_another(self):
        if self.browser is None:
            self.skipTest("Playwright browser unavailable")
        for tier in range(1, 4):
            response = self.client.post(
                reverse("unlock_question_hint_api", args=[self.question.pk]),
                data=json.dumps({"language_id": 50, "subquestion": self.select.pk}), content_type="application/json",
            )
            self.assertEqual(response.status_code, 200)
        rows = list(StudentQuestionHint.objects.order_by("hint_number").values_list("id", "hint_text"))
        context, page = self.page()
        try:
            page.goto(f"{self.live_server_url}/questions/{self.question.pk}/?subtype=select")
            page.wait_for_selector(".monaco-editor", timeout=20000)
            page.wait_for_timeout(500)
            self.assertIn("of 3 Unlocked", page.inner_text("#hints-unlocked-badge"))
            self.assertIn("Highest mark", page.inner_text("#hints-dynamic-list"))
            self.assertIn("All hints unlocked", page.inner_text("#hints-dynamic-list"))
            self.assertEqual(list(StudentQuestionHint.objects.order_by("hint_number").values_list("id", "hint_text")), rows)
        finally:
            context.close()

    def test_faculty_drawer_reports_failure_and_validation_without_indefinite_retry(self):
        if self.browser is None:
            self.skipTest("Playwright browser unavailable")
        from .models import Course, GenerationJob
        course = Course.objects.create(name="Browser course", slug="browser-course")
        module = Module.objects.create(name="Browser faculty module", category="python_programming", course=course, is_active=True)
        faculty = User.objects.create_user("browser-faculty", password="pw", role=User.Role.FACULTY)
        faculty.managed_courses.add(course)
        GenerationJob.objects.create(
            created_by=faculty, status=GenerationJob.Status.FAILED, progress="Validating a checkpoint",
            error="Generation did not finish.", result={
                "accepted": [], "rejected": [{"stage": "execution", "detail": "reference mismatch"}],
                "sources": [], "checkpoints": [{
                    "index": 0, "title": "Partial task", "language": "python", "difficulty": "easy",
                    "validation": {
                        "generation_s": 12.3, "execution_check": "reference/test consistency; independent faculty review required",
                        "starter_check": "runs on every test and does not pass the complete suite",
                        "difficulty_check": {"consistent": True, "estimate": "medium"},
                        "grounding_terms": ["stack", "mismatch"], "hidden_outputs_corrected": False,
                        "citation_check": "all citations grounded", "language_check": "python",
                    },
                }],
            }, params={"module_id": module.pk, "module_name": module.name, "language": "python"},
        )
        self.client.force_login(faculty)
        context, page = self.page()
        try:
            page.goto(f"{self.live_server_url}/")
            page.click("#faculty-agent-trigger")
            page.wait_for_selector("#faculty-agent-modal", state="visible", timeout=20000)
            job = GenerationJob.objects.filter(created_by=faculty).latest("id")
            page.evaluate(f"sessionStorage.setItem('elab:faculty-job:module', '{job.pk}')")
            page.reload()
            page.click("#faculty-agent-trigger")
            page.wait_for_selector("#agent-error-state:not([hidden])", timeout=20000)
            self.assertIn("failed", page.inner_text("#agent-job-state"))
            self.assertIn("Generation did not finish.", page.inner_text("#agent-error-state"))
            self.assertIn("reference mismatch", page.inner_text("#res-rejected"))
            self.assertIn("Partial task", page.inner_text("#generation-checkpoint-list"))
            self.assertIn("independent faculty review required", page.inner_text("#generation-checkpoint-list"))
            self.assertNotIn("passed all", page.inner_text("#generation-checkpoint-list"))
            self.assertNotIn("starter code compiles", page.inner_text("#generation-checkpoint-list"))
            page.wait_for_timeout(500)
            self.assertEqual(len(page.query_selector_all("#agent-result-card:not(.hidden)")), 0)
        finally:
            context.close()
