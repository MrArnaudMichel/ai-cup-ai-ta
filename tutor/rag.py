"""Markdown-aware chunking and TF-IDF retrieval over a project's documents."""

import re
from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
MAX_CHARS = 1200  # long sections are split into paragraph windows of about this size


@dataclass
class Chunk:
    id: str  # "<file stem>#<n>", e.g. "course_rules#3": the citation id
    source: str  # file name
    title: str  # heading path, e.g. "Submission format > Limits"
    text: str

    @property
    def section(self) -> str:
        """Innermost heading, for display (the full path is kept for retrieval)."""
        return self.title.split(" > ")[-1]


def _split_long(body: str, max_chars: int) -> list[str]:
    """Split a long section on blank lines, keeping the last paragraph of a window as overlap."""
    paras = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
    windows, cur = [], []
    for p in paras:
        if cur and sum(len(x) for x in cur) + len(p) > max_chars:
            windows.append("\n\n".join(cur))
            cur = cur[-1:] if len(cur[-1]) < max_chars // 2 else []
        cur.append(p)
    if cur:
        windows.append("\n\n".join(cur))
    return windows


def chunk_markdown(text: str, source: str, max_chars: int = MAX_CHARS) -> list[Chunk]:
    """One chunk per heading section; fenced code is never split by a '#' comment line."""
    sections, path, body, in_code = [], [], [], False

    def flush():
        content = "\n".join(body).strip()
        if content:
            sections.append((" > ".join(t for _, t in path), content))

    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        m = None if in_code else HEADING_RE.match(line)
        if m:
            flush()
            body = []
            level = len(m.group(1))
            path = [(lv, t) for lv, t in path if lv < level] + [(level, m.group(2).strip())]
        else:
            body.append(line)
    flush()

    stem = Path(source).stem
    chunks = []
    for title, content in sections:
        for part in _split_long(content, max_chars):
            chunks.append(Chunk(f"{stem}#{len(chunks) + 1}", source, title, part))
    return chunks


class KnowledgeIndex:
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        # Character n-grams inside word boundaries work for both Chinese (no spaces) and English.
        self.vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)
        # The heading is indexed with the text: headings carry most of the topic words.
        self.matrix = self.vectorizer.fit_transform(f"{c.title}\n{c.text}" for c in chunks)

    @classmethod
    def from_folder(cls, folder: Path) -> KnowledgeIndex | None:
        """Index every .md/.txt file of a folder; None when there is nothing to index (RAG is then off)."""
        chunks = []
        for f in sorted(folder.glob("*.md")) + sorted(folder.glob("*.txt")):
            chunks += chunk_markdown(f.read_text(encoding="utf-8"), f.name)
        return cls(chunks) if chunks else None

    def search(self, query: str, k: int = 4, min_score: float = 0.05) -> list[tuple[Chunk, float]]:
        if not query.strip():
            return []
        scores = cosine_similarity(self.vectorizer.transform([query]), self.matrix).ravel()
        order = scores.argsort()[::-1][:k]
        return [(self.chunks[i], float(scores[i])) for i in order if scores[i] >= min_score]


def format_context(hits: list[tuple[Chunk, float]]) -> str:
    return "\n\n".join(f"[{c.id}] ({c.section})\n{c.text}" for c, _ in hits)
