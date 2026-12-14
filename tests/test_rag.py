import pytest
from conftest import AICUP_KNOWLEDGE

from tutor.rag import KnowledgeIndex, chunk_markdown


def test_chunking_keeps_heading_path_and_ignores_code_comments():
    chunks = chunk_markdown("# Top\nintro\n## Sub\n```python\n# not a heading\nx = 1\n```\n", "doc.md")
    assert [c.title for c in chunks] == ["Top", "Top > Sub"]
    assert [c.id for c in chunks] == ["doc#1", "doc#2"]
    assert chunks[1].section == "Sub" and "# not a heading" in chunks[1].text


def test_long_section_is_split():
    md = "# Big\n" + "\n\n".join("word " * 100 for _ in range(10))
    assert len(chunk_markdown(md, "doc.md", max_chars=1200)) > 1


def test_empty_folder_gives_no_index(tmp_path):
    assert KnowledgeIndex.from_folder(tmp_path) is None


@pytest.mark.parametrize(
    ("query", "expected_section"),
    [
        ("What is the file size limit of the submission and what gets it rejected?", "rejection"),
        ("How is the root cause reason text scored with BERTScore?", "F1_TEXT"),
        ("How should I split train and validation with train_groups.csv?", "Validation split"),
        ("hotspot 只會出現在哪一種影像？", "類別"),
    ],
)
def test_aicup_retrieval_finds_the_right_section(query, expected_section):
    index = KnowledgeIndex.from_folder(AICUP_KNOWLEDGE)
    assert index is not None
    titles = [c.title for c, _ in index.search(query, k=4)]
    assert any(expected_section.lower() in t.lower() for t in titles), titles
