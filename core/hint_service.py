"""Progressive tutor hints: immediate fallback, isolated caches and owned jobs.

Unlocks stay capped at three per student/question. Changing language or editing
a question refreshes those same tiers; it neither spends nor resets unlocks.
Hidden test data is never used in student-facing diagnostic text.
"""
import json
import logging
import os
import re
import uuid
from types import SimpleNamespace

from django.core.cache import cache
from django.db import transaction
from django.db.models import Q

from . import llm_hints
from .models import GeneratedHintSet, Question, StudentQuestionHint, Submission, User
from .sandbox import language_for_id

logger = logging.getLogger(__name__)

MAX_HINTS_PER_QUESTION = 3
UNLOCKS_PER_MINUTE = 10
HINTS_USE_STUDENT_CODE = os.environ.get("HINTS_USE_STUDENT_CODE", "false").lower() == "true"
PROGRAMMING_LANGUAGES = ("c", "cpp", "python", "java")
SUPPORTED_LANGUAGES = PROGRAMMING_LANGUAGES + ("sql",)
LANGUAGE_IDS = {"c": 50, "cpp": 54, "java": 62, "python": 71, "sql": 82}
QUEUE_EXPIRY = 600
_INFLIGHT_KEY = "hints:inflight:{key}"
_FAILED_KEY = "hints:failed:{key}"


def hint_context(question, subquestion=None):
    """Use the displayed part's content without changing the main-question cap.

    The durable cache still belongs to the main question; the fingerprint also
    contains the part identity, so even identical parts cannot share a context.
    Only the selected part's examples and hidden-test digest are used.
    """
    if subquestion is None:
        return question
    if subquestion.main_question_id != question.pk:
        raise ValueError("The selected part does not belong to this question")
    fields = ("title", "description", "difficulty", "sample_input", "sample_output", "starter_code",
              "starter_codes", "language_id", "allow_multiple_languages", "time_limit", "memory_limit_kb")
    return SimpleNamespace(
        **{field: getattr(subquestion, field) for field in fields},
        id=question.pk, module=question.module, module_id=question.module_id,
        subquestion_id=subquestion.pk, subquestion_type=subquestion.type, test_cases=subquestion.test_cases,
    )


def resolve_language(question, language_id=None):
    """A SQL question never resolves to a programming-language hint."""
    default = language_for_id(question.language_id)
    if default == "sql":
        return "sql"
    if language_id and question.allow_multiple_languages:
        try:
            chosen = language_for_id(int(language_id))
        except (TypeError, ValueError):
            chosen = default
        if chosen in PROGRAMMING_LANGUAGES:
            return chosen
    return default if default in SUPPORTED_LANGUAGES else llm_hints.DEFAULT_LANGUAGE


def _latest_submission(student, question, language, subquestion=None):
    return Submission.objects.filter(
        student=student, question=question, language_id=LANGUAGE_IDS[language], subquestion=subquestion,
    ).order_by("-id").first()


def _code_digest(student, question, language=None, subquestion=None):
    if not HINTS_USE_STUDENT_CODE or student is None:
        return "-", None
    latest = _latest_submission(student, question, language or resolve_language(hint_context(question, subquestion)), subquestion)
    code = latest.code if latest else None
    return llm_hints.code_hash(code), code


def student_code_digest(student, question, language=None, subquestion=None):
    return _code_digest(student, question, language, subquestion)[0]


def get_hint_set(question, language, code_digest="-", subquestion=None):
    """Both cache layers use the content fingerprint, prompt version and model."""
    language = llm_hints.language_key(language)
    context = hint_context(question, subquestion)
    key = llm_hints.cache_key(context, language, code_digest)
    hints = cache.get(key)
    if _valid_set(hints):
        return hints
    row = GeneratedHintSet.objects.filter(
        question=question, language=language, difficulty=context.difficulty, code_hash=code_digest,
        prompt_version=llm_hints.PROMPT_VERSION, model_name=llm_hints.HINT_MODEL,
        question_fingerprint=llm_hints.question_fingerprint(context),
    ).first()
    if row and _valid_set(row.hints):
        cache.set(key, row.hints, llm_hints.CACHE_TTL)
        return row.hints
    return None


def _valid_set(hints):
    return isinstance(hints, list) and len(hints) == MAX_HINTS_PER_QUESTION and all(
        isinstance(text, str) and text.strip() for text in hints)


def generation_status(question, language, code_digest="-", subquestion=None):
    key = llm_hints.cache_key(hint_context(question, subquestion), language, code_digest)
    if get_hint_set(question, language, code_digest, subquestion):
        return "complete"
    if cache.get(_INFLIGHT_KEY.format(key=key)):
        return "generating"
    if cache.get(_FAILED_KEY.format(key=key)):
        return "unavailable"
    return "pending"


def owns_generation(key, owner_token):
    return owner_token is None or cache.get(_INFLIGHT_KEY.format(key=key)) == owner_token


def enqueue_hint_generation(question, language, code_digest="-", student_id=None, subquestion=None):
    """Deduplicate jobs; queue errors release ownership and allow safe fallback."""
    language = llm_hints.language_key(language)
    key = llm_hints.cache_key(hint_context(question, subquestion), language, code_digest)
    if get_hint_set(question, language, code_digest, subquestion) or cache.get(_FAILED_KEY.format(key=key)):
        return False
    token = uuid.uuid4().hex
    ttl = QUEUE_EXPIRY + llm_hints.HINT_TIMEOUT * llm_hints.HINT_ATTEMPTS + 60
    if not cache.add(_INFLIGHT_KEY.format(key=key), token, ttl):
        return False
    from .tasks import generate_hint_set_task

    try:
        kwargs = {"generation_key": key, "owner_token": token}
        if subquestion is not None:
            kwargs["subquestion_id"] = subquestion.pk
        generate_hint_set_task.apply_async(
            args=[question.id, language, code_digest, student_id],
            kwargs=kwargs, expires=QUEUE_EXPIRY,
        )
    except Exception:
        logger.exception("Could not queue hints for Q%s (%s)", question.pk, language)
        mark_generation_finished(question, language, code_digest, True, key, token)
        return False
    return True


def store_hint_set(question, language, code_digest, hints, student_id=None, generation_key=None, owner_token=None,
                   subquestion=None):
    """Do not let a stale job save or upgrade a newer question/code context."""
    if not _valid_set(hints):
        raise ValueError("Expected three non-empty hint strings")
    language = llm_hints.language_key(language)
    with transaction.atomic():
        current = Question.objects.select_for_update().filter(pk=question.pk, is_active=True).first()
        if current is None:
            return False
        part = None
        if subquestion is not None:
            part = current.subquestions.select_for_update().filter(pk=subquestion.pk, is_active=True).first()
            if part is None:
                return False
        context = hint_context(current, part)
        key = llm_hints.cache_key(context, language, code_digest)
        if (generation_key and key != generation_key) or not owns_generation(key, owner_token):
            return False
        if code_digest != "-":
            latest = Submission.objects.filter(
                student_id=student_id, question=current, language_id=LANGUAGE_IDS[language], subquestion=part,
            ).order_by("-id").first()
            if not latest or llm_hints.code_hash(latest.code) != code_digest:
                return False
        GeneratedHintSet.objects.update_or_create(
            question=current, language=language, difficulty=context.difficulty, code_hash=code_digest,
            prompt_version=llm_hints.PROMPT_VERSION, model_name=llm_hints.HINT_MODEL,
            question_fingerprint=llm_hints.question_fingerprint(context), defaults={"hints": hints},
        )
        compatible_contexts = Q(context_key=key)
        if part is None:
            compatible_contexts |= Q(context_key="")  # legacy main-question fallback rows
        rows = StudentQuestionHint.objects.filter(
            question=current, language=language, hint_type="diagnostic",
        ).filter(compatible_contexts)
        if code_digest != "-":
            rows = rows.filter(student_id=student_id) if student_id is not None else rows.none()
        for tier, text in enumerate(hints, 1):
            rows.filter(hint_number=tier).update(hint_text=text, hint_type="local_llm", context_key=key)
    cache.set(key, hints, llm_hints.CACHE_TTL)
    return True


def mark_generation_finished(question, language, code_digest, failed, generation_key=None, owner_token=None,
                             subquestion=None):
    key = generation_key or llm_hints.cache_key(hint_context(question, subquestion), language, code_digest)
    if not owns_generation(key, owner_token):
        return
    cache.delete(_INFLIGHT_KEY.format(key=key))
    if failed:
        cache.set(_FAILED_KEY.format(key=key), 1, llm_hints.FAILURE_BACKOFF)
    else:
        cache.delete(_FAILED_KEY.format(key=key))


def get_student_hints_for_question(student, question, language=None, subquestion=None):
    context = hint_context(question, subquestion)
    language = language or resolve_language(context)
    if not student or not student.is_authenticated:
        return {"hints": [], "unlocked_count": 0, "max_hints": MAX_HINTS_PER_QUESTION,
                "can_unlock_more": False, "next_hint_number": None}
    hints = list(StudentQuestionHint.objects.filter(student=student, question=question).order_by("hint_number"))
    if hints:
        digest, _ = _code_digest(student, question, language, subquestion)
        key = llm_hints.cache_key(context, language, digest)
        ready = get_hint_set(question, language, digest, subquestion)
        texts = ready or llm_hints.fallback_hints(context, language)
        for hint in hints:
            if hint.context_key != key or hint.language != language or (ready and hint.hint_type == "diagnostic"):
                hint.hint_text = texts[hint.hint_number - 1]
                hint.hint_type = "local_llm" if ready else "diagnostic"
                hint.language, hint.context_key = language, key
                hint.save(update_fields=["hint_text", "hint_type", "language", "context_key"])
        if not ready and question.is_active and (subquestion is None or subquestion.is_active):
            enqueue_hint_generation(question, language, digest, student.pk if HINTS_USE_STUDENT_CODE else None,
                                    subquestion=subquestion)
    count = len(hints)
    return {"hints": hints, "unlocked_count": count, "max_hints": MAX_HINTS_PER_QUESTION,
            "can_unlock_more": count < MAX_HINTS_PER_QUESTION,
            "next_hint_number": count + 1 if count < MAX_HINTS_PER_QUESTION else None}


def can_unlock_now(student):
    key = f"hint-unlock:{student.id}"
    cache.add(key, 0, 60)
    try:
        return cache.incr(key) <= UNLOCKS_PER_MINUTE
    except ValueError:
        return True


def unlock_hint_for_question(student, question, language=None, subquestion=None):
    if not student or not student.is_authenticated:
        return None
    context = hint_context(question, subquestion)
    language = language or resolve_language(context)
    digest, _ = _code_digest(student, question, language, subquestion)
    key = llm_hints.cache_key(context, language, digest)
    ready = get_hint_set(question, language, digest, subquestion)
    texts = ready or llm_hints.fallback_hints(context, language)
    with transaction.atomic():
        # Serialise concurrent clicks, including the case with no hint rows yet.
        User.objects.select_for_update().get(pk=student.pk)
        count = StudentQuestionHint.objects.filter(student=student, question=question).count()
        if count >= MAX_HINTS_PER_QUESTION:
            return None
        latest = _latest_submission(student, question, language, subquestion)
        hint = StudentQuestionHint.objects.create(
            student=student, question=question, submission=latest, hint_number=count + 1,
            hint_text=texts[count], hint_type="local_llm" if ready else "diagnostic",
            language=language, context_key=key,
        )
    llm_hints.bump("cache_hit" if ready else "cache_miss")
    if not ready:
        llm_hints.bump("fallback_used")
        enqueue_hint_generation(question, language, digest, student.pk if HINTS_USE_STUDENT_CODE else None,
                                subquestion=subquestion)
        hint.refresh_from_db()  # eager test workers may already have upgraded it
    return hint


def pregenerate_hints_for_question(question, force=False, languages=None, subquestion=None):
    if subquestion is None:
        parts = list(question.subquestions.filter(is_active=True))
        if parts:
            return {f"{part.type}:{language}": state for part in parts
                    for language, state in pregenerate_hints_for_question(question, force, languages, part).items()}
    context = hint_context(question, subquestion)
    if languages is None:
        languages = PROGRAMMING_LANGUAGES if context.allow_multiple_languages and resolve_language(context) != "sql" else (resolve_language(context),)
    results = {}
    for language in languages:
        key = llm_hints.cache_key(context, language)
        if force:
            cache.delete_many([key, _FAILED_KEY.format(key=key), _INFLIGHT_KEY.format(key=key)])
            GeneratedHintSet.objects.filter(question=question, language=language, code_hash="-",
                                            question_fingerprint=llm_hints.question_fingerprint(context)).delete()
            StudentQuestionHint.objects.filter(question=question, language=language, context_key=key).update(hint_type="diagnostic")
        enqueue_hint_generation(question, language, subquestion=subquestion)
        results[language] = generation_status(question, language, subquestion=subquestion)
    return results


def generate_hint_for_submission(submission):
    if not submission or submission.status == Submission.Status.ACCEPTED:
        return None
    return unlock_hint_for_question(submission.student, submission.question,
                                    resolve_language(submission.subquestion or submission.question, submission.language_id),
                                    subquestion=submission.subquestion)


def _extract_failed_test_info(judge_output):
    """Only explicitly public examples can be quoted; legacy rows are private."""
    try:
        tests = json.loads(judge_output) if isinstance(judge_output, str) else judge_output
        if isinstance(tests, list):
            for test in tests:
                if isinstance(test, dict) and not test.get("passed") and test.get("is_sample") is True:
                    return (f"Public example input {str(test.get('stdin', ''))[:100]!r}: "
                            f"expected {str(test.get('expected', ''))[:100]!r}, "
                            f"your output {str(test.get('actual', ''))[:100]!r}")
    except (TypeError, ValueError):
        pass
    return "A hidden test did not pass; its input and expected output are private."


_TOPIC_KEYWORDS = [
    ("linked_list", ["linked list", "node", "nodes", "next pointer", "doubly linked"]),
    ("stack_queue", ["stack", "stacks", "queue", "queues", "push", "pop", "enqueue", "dequeue", "parentheses",
                     "infix", "postfix", "prefix expression", "fifo", "lifo"]),
    ("matrix", ["matrix", "matrices", "2d array", "grid", "transpose"]),
    ("recursion", ["recursion", "recursive", "backtrack", "backtracking", "tower of hanoi", "permutation",
                   "permutations", "combination", "combinations"]),
    ("dp", ["dynamic programming", "dp", "fibonacci", "knapsack", "subsequence", "memoization"]),
    ("sorting_searching", ["binary search", "search", "searching", "sort", "sorted", "sorting"]),
    ("string", ["palindrome", "anagram", "substring", "string", "strings", "character", "characters", "vowel", "vowels"]),
    ("pointers", ["pointer", "pointers", "malloc", "calloc", "dynamic memory", "dereference"]),
    ("structures", ["structure", "structures", "struct", "union"]),
    ("math_number", ["prime", "gcd", "lcm", "modulo", "factorial", "digit", "digits", "binary", "hexadecimal"]),
]


def _detect_question_topic(question):
    # A broad module name must not turn every exercise into that module's
    # hardest topic (e.g. transpose into matrix multiplication).
    text = f"{question.title} {question.description}".lower()
    for topic, keywords in _TOPIC_KEYWORDS:
        if any(re.search(rf"\b{re.escape(word)}\b", text) for word in keywords):
            return topic
    return "general_array_loop"


def _generate_diagnostic_hint(submission, hint_number):
    return _generate_diagnostic_hint_for_question((submission.subquestion or submission.question) if submission else None,
                                                  hint_number, submission)


def _generate_diagnostic_hint_for_question(question, hint_number, submission=None):
    """Legacy callers get the same practical, grounded fallback as the UI."""
    if not question:
        return "Restate the required result and trace a public example before changing your solution."
    language = resolve_language(question, submission.language_id if submission else None)
    text = llm_hints.fallback_hints(question, language)[max(0, min(2, hint_number - 1))]
    if submission:
        diagnostics = {
            Submission.Status.COMPILE_ERROR: "Start with the first compiler error; later messages may be consequences of it.",
            Submission.Status.RUNTIME_ERROR: "Check the failing operation for invalid indices, missing values or division by zero.",
            Submission.Status.TLE: "Check that execution makes progress and avoid repeating the same work for each input item.",
            Submission.Status.INTERNAL_ERROR: "Evaluation was unavailable; this does not establish that your solution is wrong.",
        }
        if submission.status == Submission.Status.WRONG_ANSWER:
            text += " " + _extract_failed_test_info(submission.judge_output)
        elif submission.status in diagnostics:
            text += " " + diagnostics[submission.status]
    return text
