from config.celery import app

import logging

from .services import evaluate_submission

logger = logging.getLogger(__name__)


@app.task
def evaluate_submission_task(submission_id):
    sub = evaluate_submission(submission_id)
    return sub.pk if sub else submission_id


@app.task(soft_time_limit=60, time_limit=70)
def run_code_task(language, source_code, stdin="", expected_output="", time_limit=2.0, memory_limit_kb=128000):
    """Execute code in the Docker sandbox on a worker (the web container has no Docker socket)."""
    from .sandbox import run_code

    return run_code(language, source_code=source_code, stdin=stdin, expected_output=expected_output,
                    time_limit=time_limit, memory_limit_kb=memory_limit_kb)


@app.task
def generate_submission_hint_task(submission_id):
    from .models import Submission
    from .hint_service import generate_hint_for_submission

    submission = Submission.objects.filter(pk=submission_id).first()
    if submission and submission.status != Submission.Status.ACCEPTED:
        hint = generate_hint_for_submission(submission)
        return hint.pk if hint else None
    return None


@app.task(soft_time_limit=300, time_limit=330)
def generate_hint_set_task(question_id, language, code_digest="-", student_id=None, generation_key=None, owner_token=None,
                           subquestion_id=None):
    """
    Generate, validate and store three LLM hints for (question, language).
    Falls back silently (students keep the deterministic hint) if the model is
    slow, down, or its output keeps failing the leak guard.
    """
    from . import llm_hints
    from .hint_service import (
        _INFLIGHT_KEY, get_hint_set, hint_context, mark_generation_finished, owns_generation, store_hint_set,
    )
    from .models import Question, Submission
    from django.core.cache import cache

    question = None
    failed = True
    finish = bool(generation_key and owns_generation(generation_key, owner_token))
    try:
        question = Question.objects.filter(pk=question_id, is_active=True).first()
        if question is None:
            return None
        part = None
        if subquestion_id is not None:
            part = question.subquestions.filter(pk=subquestion_id, is_active=True).first()
            if part is None:
                return None
        context = hint_context(question, part)
        key = llm_hints.cache_key(context, language, code_digest)
        if (generation_key and key != generation_key) or not owns_generation(key, owner_token):
            return None
        # Messages queued before this upgrade must not clear a newer job's lock.
        if owner_token is None and isinstance(cache.get(_INFLIGHT_KEY.format(key=key)), str):
            return None
        generation_key = generation_key or key
        finish = True
        existing = get_hint_set(question, language, code_digest, part)
        if existing:
            stored = store_hint_set(question, language, code_digest, existing, student_id, generation_key, owner_token,
                                    subquestion=part)
            if not stored:
                return None
            failed = False
            return existing
        student_code = None
        if code_digest != "-":
            from .hint_service import LANGUAGE_IDS
            latest = Submission.objects.filter(student_id=student_id, question=question,
                                               language_id=LANGUAGE_IDS[language], subquestion=part).order_by("-id").first()
            if not latest or llm_hints.code_hash(latest.code) != code_digest:
                return None  # never cache generic advice under a student's old code hash
            student_code = latest.code
        hints, info = llm_hints.generate_with_llm(context, language, student_code)
        if hints and store_hint_set(question, language, code_digest, hints, student_id, generation_key, owner_token,
                                    subquestion=part):
            failed = False
            return hints
        logger.info(f"LLM hints unavailable for Q{question_id} ({language}): {info}")
        return None
    except Exception as exc:
        logger.warning(f"LLM hint generation failed for Q{question_id} ({language}): {exc}", exc_info=True)
        return None
    finally:
        if finish:
            mark_generation_finished(question, language, code_digest, failed, generation_key, owner_token)


@app.task
def generate_llm_hint_task(question_id, tier=None):
    """Deprecated per-tier task kept so messages queued before upgrade still run."""
    from .hint_service import pregenerate_hints_for_question
    from .models import Question

    question = Question.objects.filter(pk=question_id, is_active=True).first()
    if question:
        return pregenerate_hints_for_question(question)
    return None


@app.task(soft_time_limit=3600, time_limit=3660)
def generate_questions_task(job_id):
    """Run an LLM question-generation job (T7) on the CPU 'llm' queue."""
    import time

    from django.utils import timezone

    from .models import GenerationJob
    from .rag import generate, retrieval

    started_at = timezone.now()
    claimed = GenerationJob.objects.filter(pk=job_id, status=GenerationJob.Status.QUEUED).update(
        status=GenerationJob.Status.RUNNING, started_at=started_at, error="", progress="Retrieving source material",
    )
    if not claimed:
        return None
    job = GenerationJob.objects.get(pk=job_id)
    owned = GenerationJob.objects.filter(pk=job_id, status=GenerationJob.Status.RUNNING, started_at=started_at)

    def progress(msg):
        if not owned.update(progress=msg[:200]):
            raise RuntimeError("Generation job is no longer active")

    def checkpoint(result):
        # A worker timeout/restart must not lose questions already validated.
        if not owned.update(result=result):
            raise RuntimeError("Generation job is no longer active")
        job.result = result

    p = job.params
    try:
        # Use the bundled DSA notes without anyone having to run `rag_index` first.
        if retrieval.ensure_corpus_indexed():
            progress("Loaded the bundled DSA notes")
        if retrieval.stale_chunks().exists():
            # Embedded after this job (the llm queue runs one task at a time); until then
            # retrieval ranks the notes by keywords.
            queue_index_embedding()
        result = generate.generate_questions(
            topic=p.get("topic", ""),
            difficulty=p.get("difficulty", "mixed"),
            language=p.get("language", "python"),
            count=int(p.get("count", 1)),
            custom_prompt=p.get("prompt", ""),
            document_ids=p.get("document_ids") or None,
            source_owner_id=job.created_by_id,
            progress=progress,
            deadline=time.monotonic() + generate.JOB_TIME_BUDGET,
            module_context=" / ".join(x for x in (p.get("course_name"), p.get("module_name")) if x),
            module_id=p.get("module_id"),
            checkpoint=checkpoint,
        )
        job.result = result
        job.status = GenerationJob.Status.DONE
        if not result["accepted"]:
            job.error = "No question passed validation; see the rejection reasons."
    except retrieval.RetrievalError as exc:
        job.status, job.error = GenerationJob.Status.FAILED, str(exc)
    except Exception as exc:  # never leave a job stuck in 'running'
        logger.exception("Question generation job %s failed", job_id)
        job.status, job.error = GenerationJob.Status.FAILED, f"Generation failed ({type(exc).__name__})."
    job.finished_at = timezone.now()
    job.progress = ""
    # Conditional finalisation: an expired job cannot be revived by an old worker.
    owned.update(status=job.status, result=job.result, error=job.error,
                 finished_at=job.finished_at, progress="")
    return job.status


@app.task(soft_time_limit=900, time_limit=960)
def embed_document_task(document_id):
    from .models import RagDocument
    from .rag import retrieval

    doc = RagDocument.objects.filter(pk=document_id).first()
    if doc:
        try:
            return retrieval.embed_pending(document=doc)
        except retrieval.RetrievalError as exc:
            logger.warning("Study material embedding skipped: %s", exc)
            return 0  # keyword retrieval still works


EMBED_INDEX_LOCK = "rag:embed-index-queued"


def queue_index_embedding():
    """Queue one background embedding pass over stale chunks (de-duplicated for an hour)."""
    from django.core.cache import cache

    import uuid

    token = uuid.uuid4().hex
    if not cache.add(EMBED_INDEX_LOCK, token, 3600):
        return False
    try:
        embed_index_task.delay(token)
    except Exception:
        if cache.get(EMBED_INDEX_LOCK) == token:
            cache.delete(EMBED_INDEX_LOCK)
        logger.exception("Could not queue RAG index embedding; keyword retrieval remains available")
        return False
    return True


@app.task(soft_time_limit=1800, time_limit=1860)
def embed_index_task(owner_token=None):
    """Embed every chunk that has no embedding for the current model (corpus and uploads)."""
    from django.core.cache import cache

    from .rag import retrieval

    if owner_token is None and isinstance(cache.get(EMBED_INDEX_LOCK), str):
        return 0  # a pre-upgrade message must not release a newer task's lock
    if owner_token is not None and cache.get(EMBED_INDEX_LOCK) != owner_token:
        return 0
    try:
        retrieval.ensure_corpus_indexed()
        return retrieval.embed_pending()
    except retrieval.RetrievalError as exc:
        logger.warning("RAG index embedding skipped: %s", exc)
        return 0
    finally:
        if owner_token is None or cache.get(EMBED_INDEX_LOCK) == owner_token:
            cache.delete(EMBED_INDEX_LOCK)
