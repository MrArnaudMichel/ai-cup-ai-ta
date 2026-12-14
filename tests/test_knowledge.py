import pytest

from tutor import knowledge
from tutor.rag import KnowledgeIndex


def tiny_pdf(text: str) -> bytes:
    """A valid one-page PDF showing `text` (built by hand so the test needs no PDF writer)."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> "
        b"/Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)


def test_safe_stem_makes_citable_names():
    assert knowledge.safe_stem("Course rules (v2).pdf") == "Course_rules_v2"
    assert knowledge.safe_stem("課程規定.md") == "課程規定"


def test_pdf_is_converted_and_searchable(tmp_path):
    path = knowledge.add_file(tmp_path, "Course rules.pdf", tiny_pdf("Reports must be submitted as PDF files"))
    assert path.name == "Course_rules.md" and "## Page 1" in path.read_text(encoding="utf-8")
    index = KnowledgeIndex.from_folder(tmp_path)
    assert index is not None
    [(chunk, _)] = index.search("submit report PDF", k=1)
    assert chunk.id == "Course_rules#1"


def test_names_never_collide_and_files_can_be_removed(tmp_path):
    first = knowledge.add_file(tmp_path, "notes.md", b"# A")
    second = knowledge.add_file(tmp_path, "notes.md", b"# B")
    assert (first.name, second.name) == ("notes.md", "notes-2.md")
    knowledge.remove_file(tmp_path, "notes.md")
    assert [p.name for p in knowledge.list_files(tmp_path)] == ["notes-2.md"]


def test_rejected_inputs(tmp_path):
    with pytest.raises(ValueError, match="Unsupported"):
        knowledge.add_file(tmp_path, "slides.pptx", b"x")
    with pytest.raises(ValueError, match="Invalid"):
        knowledge.remove_file(tmp_path, "../outside.md")
