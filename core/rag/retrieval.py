"""
Embedding index and hybrid retrieval over RagChunk.

Embeddings come from Ollama (`nomic-embed-text`, 768-d) on CPU. Every chunk
stores the embedding model, dimension and EMBED_VERSION; search only uses
chunks embedded with the current model/version, and `manage.py rag_index`
re-embeds anything stale. Retrieval = cosine similarity blended with a
lexical score (helps exact terms like "palindrome" or "BST"), then
de-duplicated by content hash and near-identical embeddings.
"""
import hashlib
import math
import os
import re
from collections import Counter
from pathlib import Path

import requests
from django.conf import settings
from django.db import transaction
from django.db.models import Q

from ..models import RagChunk, RagDocument
from .chunking import chunk_markdown

EMBED_URL = os.environ.get("OLLAMA_EMBED_URL", os.environ.get("OLLAMA_URL", "http://elab-ollama:11434/api/chat").replace("/api/chat", "/api/embed"))
EMBED_MODEL = os.environ.get("EMBED_MODEL", "nomic-embed-text")
EMBED_VERSION = 1  # bump when chunking or embedding input format changes
EMBED_TIMEOUT = 60
CORPUS_DIR = Path(settings.BASE_DIR) / "data" / "DSA_Topics"
SEMANTIC_WEIGHT = 0.75
NEAR_DUPLICATE = 0.97


class RetrievalError(RuntimeError):
    pass


# ── Embeddings ────────────────────────────────────────────────────────────

def embed(texts, kind="document"):
    """Embed a list of strings. nomic-embed-text expects task prefixes."""
    prefix = "search_document: " if kind == "document" else "search_query: "
    payload = {"model": EMBED_MODEL, "input": [prefix + t[:6000] for t in texts]}
    if os.environ.get("OLLAMA_NUM_GPU") is not None:
        payload["options"] = {"num_gpu": int(os.environ["OLLAMA_NUM_GPU"])}
    try:
        resp = requests.post(EMBED_URL, json=payload, timeout=EMBED_TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        vectors = data.get("embeddings") if isinstance(data, dict) else None
    except (requests.RequestException, ValueError) as exc:
        raise RetrievalError(f"embedding service unavailable: {exc}") from exc
    if not isinstance(vectors, list) or len(vectors) != len(texts) or not vectors or not all(
        valid_vector(vec) and len(vec) == len(vectors[0]) for vec in vectors
    ):
        raise RetrievalError("embedding service returned an unexpected payload")
    return vectors


def valid_vector(vector):
    return isinstance(vector, list) and 0 < len(vector) <= 16384 and all(
        isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) for value in vector
    ) and any(vector) and math.isfinite(math.hypot(*vector))


def cosine(a, b):
    if not valid_vector(a) or not valid_vector(b) or len(a) != len(b):
        return 0.0
    na, nb = math.hypot(*a), math.hypot(*b)
    return sum((x / na) * (y / nb) for x, y in zip(a, b))


def _embed_input(chunk_heading, text):
    return f"{chunk_heading}\n{text}"


# ── Indexing ──────────────────────────────────────────────────────────────

def _topic_from_dir(name):
    return re.sub(r"^\d+_", "", name).replace("_", " ").lower()


def _title_from_markdown(text, fallback):
    m = re.search(r"^#\s+(?:\d+\.\s*)?(.*)", text, re.MULTILINE)
    return (m.group(1).strip() if m else fallback)[:255]


def upsert_document(source, path, title, topic, text, uploaded_by=None):
    """Create/refresh a document and its chunks (embeddings are filled by embed_pending)."""
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    doc = RagDocument.objects.filter(source=source, path=path).first()
    if doc and source == RagDocument.Source.UPLOAD and doc.uploaded_by_id != getattr(uploaded_by, "pk", None):
        raise RetrievalError("Study material belongs to another faculty member")
    if doc and doc.content_hash == digest:
        return doc, False
    chunks = chunk_markdown(text, title=title)
    if not chunks:
        raise RetrievalError(f"no usable text in {path}")
    with transaction.atomic():
        if doc is None:
            doc = RagDocument.objects.create(source=source, path=path, title=title, topic=topic,
                                             content_hash=digest, uploaded_by=uploaded_by)
        else:
            doc.title, doc.topic, doc.content_hash = title, topic, digest
            doc.save(update_fields=["title", "topic", "content_hash"])
            doc.chunks.all().delete()
        RagChunk.objects.bulk_create([
            RagChunk(document=doc, index=i, heading=c.heading, text=c.text, content_hash=c.content_hash)
            for i, c in enumerate(chunks)
        ])
    return doc, True


def index_corpus(corpus_dir=CORPUS_DIR):
    """Load the bundled DSA markdown corpus into RagDocument/RagChunk. Returns (seen, changed)."""
    seen = changed = 0
    for topic_dir in sorted(Path(corpus_dir).iterdir()):
        if not topic_dir.is_dir():
            continue
        topic = _topic_from_dir(topic_dir.name)
        for md in sorted(topic_dir.glob("*.md")):
            if md.name.lower() == "readme.md":
                continue
            text = md.read_text(encoding="utf-8", errors="ignore")
            rel = str(md.relative_to(corpus_dir))
            _, did_change = upsert_document(RagDocument.Source.CORPUS, rel, _title_from_markdown(text, md.stem), topic, text)
            seen += 1
            changed += int(did_change)
    return seen, changed


def ensure_corpus_indexed(corpus_dir=CORPUS_DIR):
    """
    Load the bundled DSA corpus into the index the first time it's needed (DB
    only, no embedding), so generation works without running `rag_index` by
    hand. Returns the number of documents loaded (0 if already present).
    """
    if RagDocument.objects.filter(source=RagDocument.Source.CORPUS).exists() or not Path(corpus_dir).is_dir():
        return 0
    seen, _ = index_corpus(corpus_dir)
    return seen


def stale_chunks():
    invalid = [c.pk for c in RagChunk.objects.filter(embed_model=EMBED_MODEL, embed_version=EMBED_VERSION)
               .only("pk", "embedding", "embed_dim")
               if not valid_vector(c.embedding) or c.embed_dim != len(c.embedding)]
    return RagChunk.objects.filter(
        ~Q(embed_model=EMBED_MODEL, embed_version=EMBED_VERSION)
        | Q(pk__in=invalid)
    )


def embed_pending(batch_size=32, document=None, progress=None):
    """Embed every chunk that has no embedding or was embedded with another model/version."""
    qs = stale_chunks()
    if document is not None:
        qs = qs.filter(document=document)
    pending = list(qs.order_by("id"))
    done = 0
    for start in range(0, len(pending), batch_size):
        batch = pending[start:start + batch_size]
        vectors = embed([_embed_input(c.heading, c.text) for c in batch])
        for chunk, vec in zip(batch, vectors):
            chunk.embedding = vec
            chunk.embed_model = EMBED_MODEL
            chunk.embed_dim = len(vec)
            chunk.embed_version = EMBED_VERSION
        RagChunk.objects.bulk_update(batch, ["embedding", "embed_model", "embed_dim", "embed_version"])
        done += len(batch)
        if progress:
            progress(done, len(pending))
    return done


# ── Search ────────────────────────────────────────────────────────────────

_WORD = re.compile(r"[a-z0-9]+")
_STOP = set("a an the of to in for and or with on by is are be from that this it as at your you".split())


def _tokens(text):
    aliases = {"bst": "binary search tree", "bfs": "breadth first graph search", "dfs": "depth first graph search",
               "dp": "dynamic programming", "oop": "object oriented programming"}
    words = _WORD.findall(text.lower())
    expanded = [part for word in words for part in aliases.get(word, word).split()]
    return [t.rstrip("s") if len(t) > 3 else t for t in expanded if t not in _STOP and len(t) > 1]


def _lexical_scores(query, chunks):
    q = Counter(_tokens(query))
    if not q:
        return [0.0] * len(chunks)
    docs = [Counter(_tokens(f"{c.document.topic} {c.heading} {c.text}")) for c in chunks]
    n = len(docs)
    df = Counter(t for d in docs for t in set(d) if t in q)
    scores = []
    for d in docs:
        length = sum(d.values()) or 1
        s = 0.0
        for t in q:
            if d[t]:
                idf = math.log(1 + n / (1 + df[t]))
                s += idf * (d[t] * 2.2) / (d[t] + 1.2 * (0.25 + 0.75 * length / 120))
        scores.append(s)
    top = max(scores) or 1.0
    return [s / top for s in scores]


def search(query, k=4, document_ids=None, topic=None, mode="hybrid", source_owner_id=None):
    """
    Return up to k distinct chunks for `query`. Uses hybrid semantic + keyword
    ranking over chunks embedded with the current model; while the index isn't
    embedded yet (or the embedding service is down) it ranks every chunk by
    keywords alone, so the source material is still used. Raises
    RetrievalError only if there is no source material or nothing matches.
    """
    if mode not in ("hybrid", "semantic", "lexical") or not isinstance(k, int) or k < 1:
        raise ValueError("Invalid retrieval mode or result count")
    qs = RagChunk.objects.select_related("document")
    # Default means bundled notes, never another faculty member's private upload.
    if document_ids is not None:
        allowed = Q(document__source=RagDocument.Source.CORPUS)
        if source_owner_id is not None:
            allowed |= Q(document__source=RagDocument.Source.UPLOAD, document__uploaded_by_id=source_owner_id)
        qs = qs.filter(allowed, document_id__in=document_ids)
    else:
        qs = qs.filter(document__source=RagDocument.Source.CORPUS)
    if topic:
        topic_qs = qs.filter(document__topic__icontains=topic.lower())
        if topic_qs.exists():
            qs = topic_qs
    chunks = list(qs)
    if not chunks:
        raise RetrievalError(
            "No accessible source material is indexed yet. Run: python manage.py rag_index (or upload study notes)."
        )
    current = {c.pk for c in chunks if c.embed_model == EMBED_MODEL and c.embed_version == EMBED_VERSION
               and valid_vector(c.embedding) and c.embed_dim == len(c.embedding)}
    if not current:
        mode = "lexical"
    qvec = None
    if mode in ("hybrid", "semantic"):
        try:
            qvec = embed([query], kind="query")[0]
        except RetrievalError:
            mode = "lexical"  # embedding service down: keyword ranking still finds the right notes
    # Lexical candidates stay in the pool during a partial embedding pass.
    lexical = _lexical_scores(query, chunks)
    semantic = [cosine(qvec, c.embedding) if c.pk in current else 0.0 for c in chunks] if qvec is not None else [0.0] * len(chunks)
    if mode == "hybrid":
        scores = [SEMANTIC_WEIGHT * s + (1 - SEMANTIC_WEIGHT) * l if c.pk in current and len(c.embedding) == len(qvec)
                  else l for c, s, l in zip(chunks, semantic, lexical)]
    else:
        scores = semantic if mode == "semantic" else lexical
    ranked = sorted(zip(scores, chunks), key=lambda x: x[0], reverse=True)

    picked, hashes = [], set()
    for score, chunk in ranked:
        if score <= 0:
            break
        if chunk.content_hash in hashes:
            continue
        if mode != "lexical" and chunk.pk in current and any(
            p.pk in current and cosine(chunk.embedding, p.embedding) >= NEAR_DUPLICATE for _, p in picked
        ):
            continue
        picked.append((score, chunk))
        hashes.add(chunk.content_hash)
        if len(picked) == k:
            break
    if not picked:
        raise RetrievalError(f"No source material matched '{query}'. Try a broader topic or upload notes on it.")
    return [c for _, c in picked]
