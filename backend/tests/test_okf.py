"""Parsing rules that real PDFs need. No model download, no network."""

from app.okf import REF, _section, _slug, SECTION_NUMBER, Note
from app.pdf_reader import _find_title


def cited(text: str) -> list[dict]:
    return [{k: v for k, v in m.groupdict().items() if v} for m in REF.finditer(text)]


def test_references():
    assert cited("look it up in Section 6.") == [{"sections": "6"}]
    assert cited("as described in Section 5.2.2 .") == [{"sections": "5.2.2"}]
    assert cited("in Sections 4.1.3 , 4.2.3 , and 4.3.3 (") == [{"sections": "4.1.3 , 4.2.3 , and 4.3.3"}]
    assert cited("on page 12, or Appendix A") == [{"page": "12"}, {"appendix": "A"}]


def test_references_to_other_documents_are_ignored():
    assert cited("defined in Section 12.1 of Unicode Standard Annex 15") == []
    assert len(cited("see Section 3 of this document")) == 1


def test_section_numbers():
    numbers = {t: SECTION_NUMBER.match(t) for t in ("6. Error Codes", "5.1.1 Memorized Secrets", "Appendix A— Strength")}
    assert [m.group(1) or m.group(2) for m in numbers.values()] == ["6", "5.1.1", "A"]
    assert _slug("5.1.1 Memorized Secrets") == "memorized-secrets"
    assert _slug("Appendix A— Strength") == "strength"


def test_missing_section_falls_back_to_its_parent():
    note = Note(id="n", title="5.1 Types", pages=[1], text="", number="5.1")
    assert _section({"5.1": note}, "5.1.4.2") is note
    assert _section({"5.1": note}, "6.1") is None


def test_outline_titles_are_found_when_wrapped_or_unnumbered():
    lines = ["body text", "Single-Factor Cryptographic", "Device Verifiers", "Privacy Requirements", "more"]
    assert _find_title(lines, "5.1.7.2 Single-Factor Cryptographic Device Verifiers", 0) == (1, 3)
    assert _find_title(lines, "4.4 Privacy Requirements", 0) == (3, 4)
    assert _find_title(lines, "9 Not There", 0) is None
