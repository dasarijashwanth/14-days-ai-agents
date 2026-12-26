"""Day 6 - StudyBuddy notes retrieval (RAG-lite).

Search your own .md/.txt notes before asking the model, so answers are
grounded in material you actually wrote - with citations.

No new dependencies and no API key for retrieval: chunks are ranked with
TF-IDF + cosine similarity from the standard library only. The optional
--ask step reuses studybuddy.llm.get_llm() from Day 2.

    python -m studybuddy.notes --demo
    python -m studybuddy.notes --self-test
    python -m studybuddy.notes notes/ --query "what is photosynthesis?"
    python -m studybuddy.notes notes/ --query "..." --ask   # needs a key
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "how", "in", "is", "it", "of", "on", "or", "that", "the",
    "this", "to", "was", "what", "when", "where", "which", "who",
    "why", "with",
}
TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass
class Chunk:
    source: str
    index: int
    text: str


@dataclass
class SearchResult:
    chunk: Chunk
    score: float


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS]


def chunk_text(text: str, source: str, max_chars: int = 600,
               overlap: int = 80) -> list[Chunk]:
    """Split on blank lines, packing paragraphs up to max_chars.

    A single paragraph longer than max_chars is hard-split with overlap
    so a fact straddling the boundary still appears whole in one chunk.
    """
    if max_chars <= 0 or not 0 <= overlap < max_chars:
        raise ValueError("need max_chars > overlap >= 0")
    pieces: list[str] = []
    for para in re.split(r"\n\s*\n", text.strip()):
        para = " ".join(para.split())
        if not para:
            continue
        while len(para) > max_chars:
            pieces.append(para[:max_chars])
            para = para[max_chars - overlap:]
        pieces.append(para)
    chunks, current = [], ""
    for piece in pieces:
        joined = f"{current} {piece}".strip()
        if current and len(joined) > max_chars:
            chunks.append(current)
            current = piece
        else:
            current = joined
    if current:
        chunks.append(current)
    return [Chunk(source, i, c) for i, c in enumerate(chunks)]


def load_notes(paths: list[str | Path]) -> list[Chunk]:
    """Load .md/.txt files; directories are searched recursively."""
    files: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files += sorted(p for p in path.rglob("*")
                            if p.suffix.lower() in {".md", ".txt"})
        elif path.is_file():
            files.append(path)
        else:
            raise FileNotFoundError(f"no such note or folder: {path}")
    chunks: list[Chunk] = []
    for path in files:
        chunks += chunk_text(path.read_text(encoding="utf-8"), str(path))
    return chunks


class NotesIndex:
    """TF-IDF index over note chunks; search() ranks by cosine score."""

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        counts = [Counter(tokenize(c.text)) for c in chunks]
        doc_freq: Counter[str] = Counter()
        for counter in counts:
            doc_freq.update(counter.keys())
        total = max(len(chunks), 1)
        self.idf = {term: math.log((total + 1) / (df + 1)) + 1.0
                    for term, df in doc_freq.items()}
        self.vectors = [self._vector(counter) for counter in counts]

    def _vector(self, counts: Counter[str]) -> dict[str, float]:
        vec = {term: (1.0 + math.log(n)) * self.idf.get(term, 0.0)
               for term, n in counts.items() if term in self.idf}
        norm = math.sqrt(sum(v * v for v in vec.values()))
        return {term: v / norm for term, v in vec.items()} if norm else {}

    def search(self, query: str, k: int = 3) -> list[SearchResult]:
        if k <= 0 or not self.chunks:
            return []
        query_vec = self._vector(Counter(tokenize(query)))
        if not query_vec:
            return []
        scored = [
            SearchResult(chunk, sum(w * vec.get(term, 0.0)
                                    for term, w in query_vec.items()))
            for chunk, vec in zip(self.chunks, self.vectors)
        ]
        ranked = sorted((r for r in scored if r.score > 0),
                        key=lambda r: r.score, reverse=True)
        return ranked[:k]

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(
            [asdict(c) for c in self.chunks], indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "NotesIndex":
        rows = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls([Chunk(**row) for row in rows])


def build_context(results: list[SearchResult]) -> str:
    """Numbered excerpts the model can cite as [1], [2], ..."""
    return "\n\n".join(
        f"[{i}] ({r.chunk.source}#{r.chunk.index}) {r.chunk.text}"
        for i, r in enumerate(results, start=1))


def grounded_prompt(question: str, results: list[SearchResult]) -> str:
    return (
        "Answer using ONLY the note excerpts below. Cite each claim with "
        "its bracket number, e.g. [1]. If the excerpts do not answer the "
        "question, say so plainly instead of guessing.\n\n"
        f"Excerpts:\n{build_context(results)}\n\nQuestion: {question}"
    )


def answer_question(question: str, index: NotesIndex, k: int = 3,
                    llm=None) -> str:
    results = index.search(question, k=k)
    if not results:
        return "No matching notes found - add notes or rephrase."
    if llm is None:
        from studybuddy.llm import get_llm  # lazy: search needs no key
        llm = get_llm()
    response = llm.invoke(grounded_prompt(question, results))
    return getattr(response, "content", str(response))


SAMPLE_NOTES = {
    "biology.md": "Photosynthesis converts sunlight, water and carbon "
                  "dioxide into glucose and oxygen inside chloroplasts.",
    "physics.md": "Newton's second law: force equals mass times "
                  "acceleration, written F = m * a.",
    "history.md": "The printing press spread books across Europe and "
                  "lowered the cost of copying texts by hand.",
}


def sample_index() -> NotesIndex:
    chunks: list[Chunk] = []
    for source, text in SAMPLE_NOTES.items():
        chunks += chunk_text(text, source)
    return NotesIndex(chunks)


def demo() -> None:
    index = sample_index()
    for query in ("How do plants make glucose from sunlight?",
                  "What does force equal in Newton's law?"):
        print(f"Q: {query}")
        for result in index.search(query, k=2):
            print(f"  {result.score:.3f}  {result.chunk.source}: "
                  f"{result.chunk.text}")


def self_test() -> None:
    index = sample_index()
    top = index.search("sunlight glucose oxygen chloroplasts")[0]
    assert top.chunk.source == "biology.md", top
    assert index.search("quantum chromodynamics lattice") == []
    assert index.search("") == [] and index.search("force", k=0) == []
    long_chunks = chunk_text("word " * 400, "long.md", max_chars=200)
    assert len(long_chunks) > 1
    assert all(len(c.text) <= 200 for c in long_chunks)
    context = build_context(index.search("force mass acceleration"))
    assert context.startswith("[1] (physics.md#0)"), context
    assert "ONLY the note excerpts" in grounded_prompt("q?", [])
    print("notes self-test: ok")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*", help=".md/.txt files or folders")
    parser.add_argument("--query", help="question to search your notes for")
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--ask", action="store_true",
                        help="send the excerpts to the LLM (needs API key)")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test()
        return 0
    if args.demo or not args.paths:
        demo()
        return 0
    if not args.query:
        parser.error("--query is required when note paths are given")
    index = NotesIndex(load_notes(args.paths))
    print(f"Indexed {len(index.chunks)} chunk(s).")
    if args.ask:
        print(answer_question(args.query, index, k=args.k))
        return 0
    results = index.search(args.query, k=args.k)
    print(build_context(results) if results else "No matching notes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
