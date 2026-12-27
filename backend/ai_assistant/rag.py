import math
import re
import zlib

from .llm import HashingEmbedder, ProviderFactory
from .models import KnowledgeChunk, KnowledgeDocument


def extract_text_from_file(uploaded_file):
    """Extracts plain text from uploaded .txt, .md, .csv, .json, or .pdf files."""
    name = (getattr(uploaded_file, "name", "") or "").lower()
    raw = uploaded_file.read()
    if name.endswith(".pdf"):
        return _extract_pdf_text(raw)
    for enc in ("utf-8", "utf-16", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def _extract_pdf_text(raw_bytes):
    """Lightweight PDF text extractor supporting uncompressed & FlateDecode text streams."""
    try:
        from pypdf import PdfReader
        import io
        reader = PdfReader(io.BytesIO(raw_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except ImportError:
        pass

    chunks = []
    for match in re.finditer(rb"stream[\r\n]+(.*?)[\r\n]+endstream", raw_bytes, re.DOTALL):
        stream_data = match.group(1)
        try:
            decoded = zlib.decompress(stream_data).decode("latin-1", errors="ignore")
        except Exception:
            decoded = stream_data.decode("latin-1", errors="ignore")
        for text_match in re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", decoded):
            cleaned = text_match.replace(r"\(", "(").replace(r"\)", ")").replace(r"\\", "\\")
            if cleaned.strip():
                chunks.append(cleaned)
        for arr_match in re.findall(r"\[(.*?)\]\s*TJ", decoded, re.DOTALL):
            parts = re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", arr_match)
            joined = "".join(p.replace(r"\(", "(").replace(r"\)", ")") for p in parts)
            if joined.strip():
                chunks.append(joined)
    extracted = " ".join(chunks).strip()
    if not extracted:
        # Fallback: extract readable ASCII runs if PDF uses custom encoding
        ascii_runs = re.findall(rb"[A-Za-z0-9 ,.;:()/%-]{6,}", raw_bytes)
        extracted = " ".join(r.decode("ascii", errors="ignore") for r in ascii_runs[:200])
    return extracted


class KnowledgeService:
    CHUNK = 900
    OVERLAP = 120

    @classmethod
    def chunk(cls, text):
        text = " ".join(text.split())
        out, i = [], 0
        while i < len(text):
            out.append(text[i:i + cls.CHUNK])
            i += cls.CHUNK - cls.OVERLAP
        return out

    @staticmethod
    def embed(texts):
        """Embeds with the configured provider; falls back to the offline embedder if the remote call fails."""
        provider = ProviderFactory.get()
        try:
            return provider.embed(texts), provider.embedding_model
        except Exception:
            return [HashingEmbedder.embed_one(t) for t in texts], HashingEmbedder.model_name

    @classmethod
    def index(cls, doc):
        doc.chunks.all().delete()
        if not doc.is_active:
            return 0
        pieces = cls.chunk(doc.content)
        if not pieces:
            return 0
        vectors, model = cls.embed(pieces)
        KnowledgeChunk.objects.bulk_create([
            KnowledgeChunk(document=doc, chunk_index=i, content=p, embedding=v, embedding_model=model)
            for i, (p, v) in enumerate(zip(pieces, vectors))])
        return len(pieces)

    @classmethod
    def reindex_all(cls):
        return sum(cls.index(d) for d in KnowledgeDocument.objects.all())

    @staticmethod
    def cosine(a, b):
        if not a or not b or len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
        return dot / (na * nb) if na and nb else 0.0

    @classmethod
    def search(cls, query, k=3, min_score=0.05):
        vectors, model = cls.embed([query])
        qv = vectors[0]
        scored = []
        for ch in KnowledgeChunk.objects.filter(embedding_model=model, document__is_active=True).select_related("document"):
            scored.append((cls.cosine(qv, ch.embedding), ch))
        scored.sort(key=lambda t: t[0], reverse=True)
        return [{"title": ch.document.title, "category": ch.document.category, "excerpt": ch.content, "score": round(s, 3)}
                for s, ch in scored[:k] if s >= min_score]
