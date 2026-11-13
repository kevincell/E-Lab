# Standard library
from difflib import SequenceMatcher
from io import BytesIO
from collections import Counter, defaultdict
import json
import random
import logging
# Third-party
import qrcode
# Django
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Count, Q
from django.template.loader import render_to_string
from django.utils import timezone
# Local imports
from .models import AssignedQuestion, Attendance, Certificate, CertificateRequest, Course, LabSession, Module, ModuleQuestionAssignment, Notification, Progress, Question, Submission, User
from .sandbox import run_code, language_for_id, inject_headers, starter_code_for_language
from .certificate_generator import generate_certificate_pdf

logger = logging.getLogger(__name__)


def normalize_output(value):
    return (value or "").replace("\r\n", "\n").strip()


def similarity(a, b):
    return SequenceMatcher(None, a or "", b or "").ratio()


def record_attendance(student, module):
    if not student.is_authenticated or student.role != student.Role.STUDENT:
        return None

    session, _ = LabSession.objects.get_or_create(date=timezone.localdate(), module=module)
    session.students_present.add(student)
    attendance = (
        Attendance.objects.filter(student=student, session=session, logout_time__isnull=True)
        .order_by("-login_time")
        .first()
    )
    if attendance:
        return attendance
    return Attendance.objects.create(student=student, session=session)


def close_open_attendance(student):
    if not student.is_authenticated:
        return

    now = timezone.now()
    rows = Attendance.objects.filter(student=student, logout_time__isnull=True)
    for row in rows:
        row.logout_time = now
        row.time_spent_minutes = max(1, round((now - row.login_time).total_seconds() / 60))
        row.save(update_fields=["logout_time", "time_spent_minutes"])


def student_performance_band(student):
    judged = Submission.objects.filter(student=student).exclude(status__in=[Submission.Status.PENDING, Submission.Status.RUNNING])
    total = judged.count()
    if not total:
        return "new"

    accepted = judged.filter(status=Submission.Status.ACCEPTED).count()
    avg_score = sum(judged.values_list("score", flat=True)) / total
    accept_rate = accepted / total
    if accept_rate >= 0.7 and avg_score >= 70:
        return "strong"
    if accept_rate >= 0.4 and avg_score >= 40:
        return "steady"
    return "support"


ALL_DIFFICULTIES = "all"
PLACEMENT_CATEGORIES = ("placement_training", "advanced_placement_training")
LEVEL_QUOTAS = {Question.Difficulty.EASY: 5, Question.Difficulty.MEDIUM: 4, Question.Difficulty.HARD: 3}


def is_flat_module(module):
    return module.category in PLACEMENT_CATEGORIES or "dbms" in (module.category or "").lower()


def module_question_quota(module, active_count=None, difficulty_counts=None):
    """One authoritative quota for assignments, cards, reports and certificates."""
    if difficulty_counts is None and (active_count is None or not is_flat_module(module)):
        difficulty_counts = Counter(module.questions.filter(is_active=True).values_list("difficulty", flat=True))
    if active_count is None:
        active_count = sum(difficulty_counts.values())
    if module.category in PLACEMENT_CATEGORIES:
        return min(7, active_count)
    if is_flat_module(module):
        return min(5, active_count)
    return sum(min(cap, difficulty_counts.get(level, 0)) for level, cap in LEVEL_QUOTAS.items())


def assignment_question_quota(module, difficulty):
    if is_flat_module(module):
        return module_question_quota(module)
    return min(LEVEL_QUOTAS[difficulty], module.questions.filter(is_active=True, difficulty=difficulty).count())


def completed_question_ids(student, questions):
    """A main question with active parts is solved only when every part passes."""
    from .models import SubQuestion

    ids = {q.pk for q in questions}
    required = defaultdict(set)
    for main_id, sub_id in SubQuestion.objects.filter(main_question_id__in=ids, is_active=True).values_list("main_question_id", "id"):
        required[main_id].add(sub_id)
    main_done, parts_done = set(), defaultdict(set)
    for qid, subid in Submission.objects.filter(student=student, question_id__in=ids, status=Submission.Status.ACCEPTED).values_list("question_id", "subquestion_id"):
        if subid is None:
            main_done.add(qid)
        else:
            parts_done[qid].add(subid)
    return {qid for qid in ids if (required[qid] <= parts_done[qid] if required[qid] else qid in main_done)}


def progress_counts_for_modules(student_ids, modules):
    """Bulk completion calculation: no per-student/per-question report queries."""
    from .models import SubQuestion

    modules, student_ids = list(modules), list(student_ids)
    questions = list(Question.objects.filter(module__in=modules, is_active=True).values("id", "module_id", "difficulty"))
    by_module, required = defaultdict(list), defaultdict(set)
    for q in questions:
        by_module[q["module_id"]].append(q)
    qids = [q["id"] for q in questions]
    for main_id, sub_id in SubQuestion.objects.filter(main_question_id__in=qids, is_active=True).values_list("main_question_id", "id"):
        required[main_id].add(sub_id)
    attempted, main_done, parts_done = defaultdict(set), defaultdict(set), defaultdict(set)
    rows = Submission.objects.filter(student_id__in=student_ids, question_id__in=qids).order_by().values_list(
        "student_id", "question_id", "subquestion_id", "status").distinct()
    for sid, qid, subid, status in rows:
        attempted[sid].add(qid)
        if status == Submission.Status.ACCEPTED:
            if subid is None:
                main_done[sid].add(qid)
            else:
                parts_done[sid, qid].add(subid)
    result = {}
    for module in modules:
        pool = by_module[module.pk]
        counts = Counter(q["difficulty"] for q in pool)
        total = module_question_quota(module, len(pool), counts)
        for sid in student_ids:
            done = {q["id"] for q in pool if (required[q["id"]] <= parts_done[sid, q["id"]]
                    if required[q["id"]] else q["id"] in main_done[sid])}
            tried = {q["id"] for q in pool} & attempted[sid]
            if is_flat_module(module):
                completed, attempted_count = min(total, len(done)), min(total, len(tried))
            else:
                completed = sum(min(LEVEL_QUOTAS[level], sum(q["id"] in done for q in pool if q["difficulty"] == level))
                                for level in LEVEL_QUOTAS)
                attempted_count = sum(min(LEVEL_QUOTAS[level], sum(q["id"] in tried for q in pool if q["difficulty"] == level))
                                      for level in LEVEL_QUOTAS)
            result[sid, module.pk] = {"total": total, "completed": completed, "attempted": attempted_count,
                                      "completed_ids": done, "percentage": completed / total * 100 if total else 0}
    return result


def choose_adaptive_questions(student, module, difficulty, count=5):
    questions = module.questions.filter(is_active=True)
    if difficulty != ALL_DIFFICULTIES:
        questions = questions.filter(difficulty=difficulty)
    all_questions = list(questions.order_by("csv_level", "id"))
    rng = random.SystemRandom()

    mandatory_qs = [q for q in all_questions if q.is_mandatory]
    optional_qs = [q for q in all_questions if not q.is_mandatory]

    if len(all_questions) <= count:
        all_questions.sort(key=lambda q: (q.csv_level, q.id))
        return all_questions

    needed_optional = max(0, count - len(mandatory_qs))

    accepted_ids = completed_question_ids(student, all_questions)
    unsolved = [question for question in optional_qs if question.id not in accepted_ids]
    pool = unsolved if len(unsolved) >= needed_optional else unsolved + [question for question in optional_qs if question.id in accepted_ids]

    band = student_performance_band(student)
    if band == "support":
        pool.sort(key=lambda question: (question.csv_level, rng.random()))
    elif band == "strong":
        pool.sort(key=lambda question: (-question.csv_level, rng.random()))
    else:
        rng.shuffle(pool)

    selected = mandatory_qs + pool[:needed_optional]
    selected = selected[:count]
    selected.sort(key=lambda q: (q.csv_level, q.id))
    return selected


def sync_assignment_completion(assignment):
    now = timezone.now()
    eligible = assignment.assigned_questions.filter(question__is_active=True, question__module=assignment.module)
    if not is_flat_module(assignment.module):
        eligible = eligible.filter(question__difficulty=assignment.difficulty)
    slots = list(eligible.select_related("question").order_by("order"))
    accepted_ids = completed_question_ids(assignment.student, [slot.question for slot in slots])
    for slot in slots:
        fields = []
        if not slot.unlocked_at:
            slot.unlocked_at = now
            fields.append("unlocked_at")
        question_completed = slot.question_id in accepted_ids
        if question_completed and not slot.completed_at:
            slot.completed_at = now
            fields.append("completed_at")
        elif slot.completed_at and not question_completed:
            slot.completed_at = None
            fields.append("completed_at")
        if fields:
            slot.save(update_fields=fields)
    quota = assignment_question_quota(assignment.module, assignment.difficulty)
    complete = quota > 0 and len(accepted_ids) >= quota
    if bool(assignment.completed_at) != complete:
        assignment.completed_at = now if complete else None
        assignment.save(update_fields=["completed_at"])
    return slots


def get_or_create_module_assignment(student, module, difficulty=Question.Difficulty.EASY, count=None):
    if is_flat_module(module):
        difficulty = ALL_DIFFICULTIES
    elif difficulty not in LEVEL_QUOTAS:
        raise ValueError("Invalid assignment difficulty")
    quota = assignment_question_quota(module, difficulty)
    count = quota if count is None else max(0, min(count, quota))
    with transaction.atomic():
        User.objects.select_for_update().get(pk=student.pk)
        assignment, _ = ModuleQuestionAssignment.objects.get_or_create(student=student, module=module, difficulty=difficulty)
        if difficulty == ALL_DIFFICULTIES:
            # Merge old level-specific sets, keeping question identity and work.
            legacy = ModuleQuestionAssignment.objects.filter(student=student, module=module).exclude(pk=assignment.pk)
            existing = {slot.question_id: slot for slot in assignment.assigned_questions.all()}
            order = max((slot.order for slot in existing.values()), default=0)
            for slot in AssignedQuestion.objects.filter(assignment__in=legacy).order_by("assignment__created_at", "order", "pk"):
                if slot.question_id in existing:
                    kept = existing[slot.question_id]
                    for field in ("unlocked_at", "completed_at"):
                        dates = [date for date in (getattr(kept, field), getattr(slot, field)) if date]
                        setattr(kept, field, min(dates) if dates else None)
                    kept.save(update_fields=["unlocked_at", "completed_at"])
                else:
                    order += 1
                    slot.assignment, slot.order = assignment, order
                    slot.save(update_fields=["assignment", "order"])
                    existing[slot.question_id] = slot
            legacy.delete()  # derived assignment rows only, never questions or submissions
        slots = assignment.assigned_questions
        attempted = set(Submission.objects.filter(student=student, question_id__in=slots.values("question_id"))
                        .values_list("question_id", flat=True))
        stale = slots.filter(Q(question__is_active=False) | ~Q(question__module=module))
        if difficulty != ALL_DIFFICULTIES:
            stale = slots.filter(Q(question__is_active=False) | ~Q(question__module=module)
                                 | ~Q(question__difficulty=difficulty))
        stale.exclude(question_id__in=attempted).filter(completed_at__isnull=True).delete()
        eligible = slots.filter(question__is_active=True, question__module=module)
        if difficulty != ALL_DIFFICULTIES:
            eligible = eligible.filter(question__difficulty=difficulty)
        if eligible.count() > count:
            # Repair oversized legacy sets, but never withdraw a question on
            # which the student has already worked (even beyond today's quota).
            ordered = list(eligible.select_related("question").order_by("order"))
            preserved = [s for s in ordered if s.question_id in attempted or s.completed_at]
            remaining = [s for s in ordered if s not in preserved]
            remaining.sort(key=lambda s: (not s.question.is_mandatory, s.order))
            kept = preserved + remaining[:max(0, count - len(preserved))]
            eligible.exclude(pk__in=[s.pk for s in kept]).delete()
        existing = set(eligible.values_list("question_id", flat=True))
        if len(existing) < count:
            candidates = choose_adaptive_questions(student, module, difficulty, count=count + len(existing))
            order = max(slots.values_list("order", flat=True), default=0)
            for question in [q for q in candidates if q.pk not in existing][:count - len(existing)]:
                order += 1
                AssignedQuestion.objects.create(assignment=assignment, question=question, order=order, unlocked_at=timezone.now())
    sync_assignment_completion(assignment)
    return assignment


def current_unlocked_question(assignment):
    return next((slot for slot in sync_assignment_completion(assignment) if not slot.completed_at), None)


def evaluate_submission(submission_id):
    """
    Evaluate a submission against all hidden test cases.
    Uses a thread pool sized for production load (400 concurrent users).
    """
    claimed = Submission.objects.filter(pk=submission_id, status=Submission.Status.PENDING, manually_graded=False).update(
        status=Submission.Status.RUNNING, error_output="", judge_output="", score=0)
    if not claimed:
        return Submission.objects.filter(pk=submission_id).first()
    submission = Submission.objects.select_related("question", "student", "subquestion").get(pk=submission_id)
    
    # Determine if this is for a sub-question
    if submission.subquestion:
        question = submission.subquestion
        # For sub-questions, we still need the main question for module/category access
        main_question = submission.question
    else:
        question = submission.question
        main_question = question
        
    tests = list(question.test_cases.filter(is_sample=False))
    if not tests:
        tests = list(question.test_cases.all())

    passed = 0
    test_results = []
    worst_status = Submission.Status.ACCEPTED
    max_time = 0.0
    max_memory = 0

    # Resolve the language once from the submission (fallback to the question),
    # then inject only the headers that language can actually parse.
    submission_language_id = submission.language_id or question.language_id
    language = language_for_id(submission_language_id)
    starter_code = starter_code_for_language(
        question.starter_code, question.starter_codes, submission_language_id
    )
    evaluated_code = inject_headers(submission.code, starter_code, language=language)

    def evaluate_single_test(test):
        result = run_code(
            language,
            source_code=evaluated_code,
            stdin=test.stdin,
            expected_output=test.expected_output,
            time_limit=question.time_limit,
            memory_limit_kb=question.memory_limit_kb,
        )
        return test, result

    try:
        if tests:
            # Run first test synchronously to detect compile errors early
            first_test, first_result = evaluate_single_test(tests[0])
            results = [(first_test, first_result)]

            # If the first test fails to compile, don't run the rest
            if first_result.get("status_id") != 6 and len(tests) > 1:
                # Use a larger thread pool for high concurrency (400 users)
                from concurrent.futures import ThreadPoolExecutor
                with ThreadPoolExecutor(max_workers=8) as executor:
                    rest_results = list(executor.map(evaluate_single_test, tests[1:]))
                    results.extend(rest_results)
        else:
            results = []

        for test, result in results:
            status_id = result.get("status_id")
            status_mapping = {
                3: Submission.Status.ACCEPTED,
                4: Submission.Status.WRONG_ANSWER,
                5: Submission.Status.TLE,
                6: Submission.Status.COMPILE_ERROR,
                11: Submission.Status.RUNTIME_ERROR,
            }
            status = status_mapping.get(status_id, Submission.Status.INTERNAL_ERROR)
            actual_output = normalize_output(result.get("stdout"))

            # Surface the real compiler/runtime message per test for the UI.
            error_message = (
                result.get("compile_output")
                or result.get("stderr")
                or ""
            )

            test_results.append({
                "test_case_id": test.pk,
                "is_sample": test.is_sample,
                "stdin": test.stdin or "",
                "expected": test.expected_output or "",
                "actual": actual_output or "",
                "passed": status == Submission.Status.ACCEPTED,
                "status": status,
                "error": error_message,
            })

            max_time = max(max_time, float(result.get("time") or 0))
            max_memory = max(max_memory, int(result.get("memory") or 0))

            if status == Submission.Status.ACCEPTED:
                passed += 1
            elif worst_status == Submission.Status.ACCEPTED:
                worst_status = status

            if error_message:
                submission.error_output = error_message

            # A compile error is identical for every test case — stop early so
            # the student isn't kept waiting for the same failure N times.
            if status == Submission.Status.COMPILE_ERROR:
                worst_status = status
                break

        total = len(tests)
        if total == 0:
            # A question without test cases cannot be fairly accepted — flag it
            # instead of silently auto-accepting every submission with score 0.
            submission.status = Submission.Status.INTERNAL_ERROR
            submission.error_output = "No test cases configured for this question."
            submission.score = 0
            submission.judge_output = "[]"
        else:
            submission.score = round((passed / total) * 100)
            submission.status = Submission.Status.ACCEPTED if passed == total else worst_status
        submission.execution_time = max_time
        submission.memory_used = max_memory
        submission.judge_output = json.dumps(test_results)
    except Exception as exc:
        logger.error(f"Evaluation error for submission {submission_id}: {exc}", exc_info=True)
        submission.status = Submission.Status.INTERNAL_ERROR
        submission.error_output = "Evaluation could not finish. Please try again later."
    submission.judged_at = timezone.now()
    final_fields = ("status", "score", "execution_time", "memory_used", "judge_output", "error_output", "judged_at")
    with transaction.atomic():
        # Expiry and manual grading are terminal. A late worker must not revive
        # them, overwrite faculty decisions, or award points from stale results.
        current = Submission.objects.select_for_update().filter(pk=submission_id, status=Submission.Status.RUNNING, manually_graded=False).first()
        if current is None:
            return Submission.objects.filter(pk=submission_id).first()
        Submission.objects.filter(pk=current.pk).update(**{field: getattr(submission, field) for field in final_fields})
        try:
            from .points import award_points
            award_points(submission)
        except Exception as e:
            logger.error(f"Points award error for submission {submission_id}: {e}", exc_info=True)
    try:
        for assignment in ModuleQuestionAssignment.objects.filter(student=submission.student, module=submission.question.module):
            sync_assignment_completion(assignment)
        update_progress(submission.student, submission.question.module)
    except Exception as e:
        logger.error(f"Progress update error for submission {submission_id}: {e}")
    return submission


def update_progress(student, module):
    counts = progress_counts_for_modules([student.pk], [module])[student.pk, module.pk]
    progress, _ = Progress.objects.update_or_create(
        student=student,
        module=module,
        defaults={key: counts[key] for key in ("attempted", "completed", "percentage")},
    )
    return progress


def submission_feedback(submission, faculty=False):
    """Student feedback never serialises hidden input, output, stderr or legacy blobs."""
    if faculty:
        return submission.judge_output, submission.error_output
    try:
        tests = json.loads(submission.judge_output or "[]")
    except (TypeError, ValueError):
        tests = []
    public = []
    for test in tests if isinstance(tests, list) else []:
        if not isinstance(test, dict):
            continue
        status = test.get("status", "")
        item = {"passed": test.get("passed") is True, "status": status if status in Submission.Status.values else "",
                "is_sample": test.get("is_sample") is True}
        if item["is_sample"]:
            item.update({field: str(test.get(field, "")) for field in ("stdin", "expected", "actual", "error")})
        elif submission.status == Submission.Status.COMPILE_ERROR:
            item["error"] = str(test.get("error", ""))  # compilation does not consume test input
        public.append(item)
    error = ""
    if submission.error_output:
        if submission.status == Submission.Status.COMPILE_ERROR:
            error = submission.error_output
        elif submission.status == Submission.Status.INTERNAL_ERROR:
            safe = ("No test cases configured for this question.", "Timed out while waiting for evaluation. Please resubmit.",
                    "The evaluation worker is unavailable. Your code is saved; please retry later.",
                    "Evaluation could not finish. Please try again later.")
            error = submission.error_output if submission.error_output in safe else "Evaluation could not finish. Please try again later."
        else:
            error = "Your program failed a test. Hidden test data and runtime output are private; use a public example to debug."
    return json.dumps(public), error


def student_progress(student):
    modules = Module.objects.filter(is_active=True)
    if not getattr(student, "is_faculty_like", False) and student.role != "hod":
        current_semester = getattr(student, "semester", 1) or 1
        modules = modules.filter(
            Q(course__available_from_semester__lte=current_semester) | Q(course__isnull=True)
        )
    modules = list(modules)
    counts = progress_counts_for_modules([student.pk], modules)
    rows = []
    for module in modules:
        row, _ = Progress.objects.update_or_create(student=student, module=module, defaults={
            key: counts[student.pk, module.pk][key] for key in ("attempted", "completed", "percentage")})
        rows.append(row)
    return rows


def _student_primary_category(student):
    if hasattr(student, "semester"):
        sem = student.semester
        if sem in (5, 6):
            return "advanced_placement_training"
        elif sem in (3, 4):
            return "placement_training"
        elif sem == 2:
            return "python_programming"
    return "c_programming"


def solved_in_module(student, module):
    return progress_counts_for_modules([student.pk], [module])[student.pk, module.pk]["completed"]


def overall_percentage(student, course=None):
    """Completion over a course's modules: solved questions (capped per module) / module quotas."""
    if course:
        target_modules = Module.objects.filter(course=course, is_active=True)
    else:
        category = _student_primary_category(student)
        target_modules = Module.objects.filter(is_active=True, category=category)

    total = completed = 0
    for counts in progress_counts_for_modules([student.pk], target_modules).values():
        total += counts["total"]
        completed += counts["completed"]
    return (completed / total * 100) if total else 0


def certificate_eligible(student, course=None):
    if course:
        target_modules = Module.objects.filter(course=course, is_active=True)
        if target_modules.exists() and target_modules.first().category in ["placement_training", "advanced_placement_training"]:
            return False, 0
    else:
        category = _student_primary_category(student)
        target_modules = Module.objects.filter(is_active=True, category=category)
        if category in ["placement_training", "advanced_placement_training"]:
            return False, 0

    pct = overall_percentage(student, course)

    mandatory_questions = Question.objects.filter(module__in=target_modules, is_active=True, is_mandatory=True)
    mandatory_total = mandatory_questions.count()
    mandatory_done = len(completed_question_ids(student, mandatory_questions))
    return pct >= settings.CERTIFICATE_THRESHOLD and mandatory_done == mandatory_total, pct


def get_faculty_coordinator_for_student(student):
    """
    Determine the faculty coordinator for a student based on their completed modules/courses.
    Returns the faculty member who manages the course the student completed most questions in.
    """
    # Get modules where student has accepted submissions
    completed_modules = Module.objects.filter(
        questions__submissions__student=student,
        questions__submissions__status=Submission.Status.ACCEPTED,
        is_active=True
    ).distinct()

    if not completed_modules.exists():
        return None

    # Find the course associated with the module where student has most completions
    from django.db.models import Count
    course_completions = Course.objects.filter(
        modules__in=completed_modules
    ).annotate(
        completion_count=Count(
            'modules__questions__submissions',
            filter=Q(modules__questions__submissions__student=student,
                     modules__questions__submissions__status=Submission.Status.ACCEPTED),
            distinct=True
        )
    ).order_by('-completion_count')

    top_course = course_completions.first()
    if top_course:
        # Get faculty managing this course
        faculty = top_course.managing_faculty.first()
        if faculty:
            return faculty

    # Fallback: any faculty managing any of the student's completed modules' courses
    for course in course_completions:
        faculty = course.managing_faculty.first()
        if faculty:
            return faculty

    return None


def certificate_course_for_student(student):
    """The course a student's certificate is for when none is chosen: their semester's primary course."""
    module = (
        Module.objects.filter(category=_student_primary_category(student), course__isnull=False)
        .select_related("course")
        .order_by("order", "id")
        .first()
    )
    return module.course if module else None


def issue_certificate(student, course, percentage, faculty=None):
    """
    Create the student's certificate for `course` (one per student and course)
    and make sure its QR code and PDF exist. Called once the HoD has approved,
    so eligibility is not re-checked here. Returns the certificate.
    """
    cert = Certificate.objects.filter(student=student, course=course).order_by("issued_at").first()
    created = cert is None
    if created:
        cert = Certificate.objects.create(
            student=student,
            course=course,
            completion_percentage=percentage,
            verification_hash=Certificate.make_hash(student, course, percentage),
        )
    if cert.qr_code and cert.pdf:
        return cert

    verify_url = f"{settings.SITE_BASE_URL.rstrip('/')}/verify/{cert.verification_hash}/"
    update_fields = []
    if not cert.qr_code:
        qr_buffer = BytesIO()
        qrcode.make(verify_url).save(qr_buffer, "PNG")
        cert.qr_code.save(f"{cert.verification_hash}.png", ContentFile(qr_buffer.getvalue()), save=False)
        update_fields.append("qr_code")
    if not cert.pdf:
        issued_date = timezone.localtime(cert.issued_at).strftime("%d/%m/%Y")
        try:
            pdf_bytes = generate_certificate_pdf(
                student=student, course=course, issued_date=issued_date, verify_url=verify_url, faculty=faculty,
            )
            # Named by the unguessable hash: /media/ is served without authentication.
            cert.pdf.save(f"{cert.verification_hash}.pdf", ContentFile(pdf_bytes), save=False)
            update_fields.append("pdf")
        except Exception as e:
            logger.error(f"PDF generation failed for {student.username}: {e}", exc_info=True)
    if update_fields:
        cert.save(update_fields=update_fields)
    if created:
        notify_certificate(student, cert)
    return cert


def generate_certificate(student, course=None):
    """Issue a certificate for `course` if the student is currently eligible, else None."""
    if not course:
        return None
    eligible, pct = certificate_eligible(student, course)
    if not eligible:
        return None
    return issue_certificate(student, course, pct)


def notify_certificate(student, certificate):
    """Send an email notification when a certificate is issued."""
    if student.email:
        send_mail(
            subject=f"{settings.SITE_NAME} - Certificate Generated",
            message=f"Congratulations! Your certificate for {certificate.course.name} is ready.",
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
            recipient_list=[student.email],
            fail_silently=True,
        )


def _course_faculty(course):
    """Faculty who manage `course`, or every faculty member when nobody has opted into it."""
    faculty = User.objects.filter(role=User.Role.FACULTY)
    if course:
        managers = faculty.filter(managed_courses=course).distinct()
        if managers.exists():
            return managers
    return faculty


def _course_label(course):
    return f" for {course.name}" if course else ""


def notify_faculty_of_eligible_student(student, course=None, is_reapplication=False):
    """Notify the course's faculty when a student applies for certificate verification."""
    eligible, pct = certificate_eligible(student, course)
    if not eligible:
        return

    who = f"{student.display_name} ({student.usn or student.username})"
    for faculty in _course_faculty(course):
        if is_reapplication:
            Notification.objects.create(
                recipient=faculty,
                notification_type=Notification.Type.CERT_ELIGIBLE,
                title=f"Certificate Re-application: {student.display_name}",
                message=f"{who} has addressed the review remarks, completed additional work ({pct:.1f}%) and re-applied for certificate verification{_course_label(course)}.",
                related_student=student,
            )
        elif not Notification.objects.filter(
            recipient=faculty,
            notification_type=Notification.Type.CERT_ELIGIBLE,
            related_student=student,
            is_read=False,
        ).exists():
            Notification.objects.create(
                recipient=faculty,
                notification_type=Notification.Type.CERT_ELIGIBLE,
                title=f"Certificate Approval Requested: {student.display_name}",
                message=f"{who} has completed {pct:.1f}% of the lab requirements and requested certificate verification{_course_label(course)}.",
                related_student=student,
            )


def notify_hod_of_cert_request(cert_request):
    """Create a notification for all HoD users when a faculty sends a cert approval request."""
    hod_users = User.objects.filter(role=User.Role.HOD)
    past_rejections = CertificateRequest.objects.filter(student=cert_request.student, status=CertificateRequest.Status.REJECTED).exists()
    title_prefix = "Certificate Re-application Forwarded" if past_rejections else "Certificate request"
    for hod in hod_users:
        Notification.objects.create(
            recipient=hod,
            notification_type=Notification.Type.CERT_FACULTY_REQUEST,
            title=f"{title_prefix}: {cert_request.student.display_name}",
            message=f"Faculty {cert_request.requested_by_faculty.display_name if cert_request.requested_by_faculty else ''} has verified and forwarded a certificate approval request{_course_label(cert_request.course)} for {cert_request.student.display_name} ({cert_request.completion_percentage:.1f}% complete).",
            related_student=cert_request.student,
        )


def notify_student_of_cert_decision(cert_request):
    """Notify the student and faculty when the HoD approves or rejects their certificate."""
    if cert_request.status == CertificateRequest.Status.APPROVED:
        ntype = Notification.Type.CERT_HOD_APPROVED
        title = "Certificate Approved!"
        message = f"Congratulations! Your certificate{_course_label(cert_request.course)} has been approved by the HoD. You can now view and download it."
        fac_title = f"Certificate Approved by HoD: {cert_request.student.display_name}"
        fac_msg = f"The Head of Department has approved and issued the official certificate for {cert_request.student.display_name} ({cert_request.student.usn or cert_request.student.username})."
    else:
        ntype = Notification.Type.CERT_HOD_REJECTED
        title = "Certificate Request Declined"
        message = f"Your certificate request{_course_label(cert_request.course)} has been declined. Notes: {cert_request.hod_notes or 'No additional notes.'}"
        fac_title = f"Certificate Declined by HoD: {cert_request.student.display_name}"
        fac_msg = f"The Head of Department declined the certificate request for {cert_request.student.display_name}. Remarks: {cert_request.hod_notes or 'No remarks provided.'}"

    Notification.objects.create(
        recipient=cert_request.student,
        notification_type=ntype,
        title=title,
        message=message,
        related_student=cert_request.student,
    )

    fac_recipients = [cert_request.requested_by_faculty] if cert_request.requested_by_faculty else _course_faculty(cert_request.course)
    for fac in fac_recipients:
        if fac:
            Notification.objects.create(
                recipient=fac,
                notification_type=ntype,
                title=fac_title,
                message=fac_msg,
                related_student=cert_request.student,
            )
