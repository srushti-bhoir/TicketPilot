"""Policy retrieval: chunk the documents, embed each chunk once, search by cosine similarity."""
import hashlib
import json
import math
from pathlib import Path

POLICY_DIR = Path(__file__).parent / "policies"
CACHE_FILE = Path(__file__).parent / "embeddings_cache.json"
EMBED_MODEL = "BAAI/bge-small-en-v1.5"  # free, runs on your own computer
_model = None
_index = None


def chunk_text(text, max_words=200):
    """Join paragraphs into chunks of at most max_words. Each rule stays whole."""
    chunks, current = [], []
    for paragraph in text.split("\n\n"):
        words = paragraph.split()
        if current and len(current) + len(words) > max_words:
            chunks.append(" ".join(current))
            current = []
        current += words
    if current:
        chunks.append(" ".join(current))
    return chunks


def embed(texts):
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(EMBED_MODEL)
    return [[float(x) for x in vector] for vector in _model.embed(texts)]


def build_index():
    global _index
    if _index is not None:
        return _index
    cache = json.loads(CACHE_FILE.read_text(encoding="utf-8")) if CACHE_FILE.exists() else {}
    chunks = []
    # small chunks (one or two rules) give focused results for short policies
    for path in sorted(POLICY_DIR.glob("*.txt")):
        for number, text in enumerate(chunk_text(path.read_text(encoding="utf-8"), 40), 1):
            key = hashlib.sha256((EMBED_MODEL + text).encode()).hexdigest()
            chunks.append({"id": f"{path.stem}#{number}", "text": text, "key": key})
    missing = [c for c in chunks if c["key"] not in cache]
    if missing:
        for chunk, vector in zip(missing, embed([c["text"] for c in missing])):
            cache[chunk["key"]] = vector
        CACHE_FILE.write_text(json.dumps(cache), encoding="utf-8")
    print(f"[cache] {len(chunks) - len(missing)} chunks loaded from cache, {len(missing)} newly embedded")
    _index = [{**c, "vector": cache[c["key"]]} for c in chunks]
    return _index


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)) or 1)


def search_policy_docs(query: str, top_k: int = 3) -> dict:
    index = build_index()
    vector = embed([query])[0]
    ranked = sorted(index, key=lambda c: cosine(vector, c["vector"]), reverse=True)[:top_k]
    return {"chunks": [{"id": c["id"], "score": round(cosine(vector, c["vector"]), 3), "text": c["text"]}
                       for c in ranked]}
