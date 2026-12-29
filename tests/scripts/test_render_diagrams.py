"""Tests for scripts/render_diagrams.py — the standalone PlantUML renderer.

Two levels: a pure encoding round-trip (always runs, no server) and one live
render of the committed exemplar (skipped when the PlantUML server is down).
"""

from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location(
    "render_diagrams", _REPO / "scripts" / "render_diagrams.py"
)
rd = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(rd)

_URLSAFE = set("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_=")


@pytest.mark.parametrize(
    "text",
    [
        "@startuml\nA -> B: hi\n@enduml\n",
        "@startuml tool_call_turn\nparticipant X\nX -> Y : émission — v7\n@enduml\n",  # non-ascii
        "@startuml\n" + "\n".join(f"n{i} -> n{i+1}" for i in range(200)) + "\n@enduml\n",  # large
    ],
)
def test_encode_decode_round_trip(text: str) -> None:
    """plantuml_encode is lossless: decode(encode(text)) == text, and the token
    stays within PlantUML's URL alphabet (base64 '=' padding included)."""
    token = rd.plantuml_encode(text)
    assert set(token) <= _URLSAFE
    assert rd.plantuml_decode(token) == text


def test_encode_is_deterministic() -> None:
    text = "@startuml\nA -> B\n@enduml\n"
    assert rd.plantuml_encode(text) == rd.plantuml_encode(text)


# A minimal PDF fragment carrying the two fields PlantUML varies per render. Used
# to test _normalize_pdf without touching the server.
_PDF_A = (
    b"%PDF-1.4\n1 0 obj\n<< /CreationDate (D:20260725112957Z) >>\nendobj\n"
    b"trailer\n<< /ID [<0612CF582C580B5E1CBF87B0295150BD> "
    b"<0612CF582C580B5E1CBF87B0295150BD>] >>\n%%EOF\n"
)
_PDF_B = (
    b"%PDF-1.4\n1 0 obj\n<< /CreationDate (D:20991231235959Z) >>\nendobj\n"
    b"trailer\n<< /ID [<5D4DF09DBF51131698CA638206E1A73C> "
    b"<7525EE9479EED93E3E7AD6C4F44CDBA7>] >>\n%%EOF\n"
)


def test_normalize_pdf_is_deterministic_and_length_preserving() -> None:
    """_normalize_pdf collapses the two per-render fields to fixed values, so two
    renders that differ only in date/ID normalise to identical bytes; the
    substitution is same-length (xref offsets survive) and idempotent."""
    na, nb = rd._normalize_pdf(_PDF_A), rd._normalize_pdf(_PDF_B)
    assert na == nb, "date/ID-only differences must normalise away"
    assert len(na) == len(_PDF_A) == len(_PDF_B), "normalisation must preserve length"
    assert rd._normalize_pdf(na) == na, "normalisation must be idempotent"
    assert b"D:20260725112957Z" not in na and b"0612CF58" not in na
    # untouched on bytes lacking the fields
    assert rd._normalize_pdf(b"no fields here") == b"no fields here"


def test_live_render_tool_call_turn(tmp_path) -> None:
    """Live fixture-check: render the committed exemplar and assert the server
    returns a non-empty SVG. Skipped when the PlantUML server is unreachable so a
    serverless checkout / CI does not fail. Renders into a tmp copy so the test
    never rewrites the committed docs/architecture/tool_call_turn.svg."""
    if not rd.server_reachable():
        pytest.skip(f"PlantUML server unreachable at {rd.PLANTUML_URL}")
    src = _REPO / "docs" / "architecture" / "tool_call_turn.puml"
    assert src.exists(), "committed exemplar tool_call_turn.puml is missing"
    tmp_puml = tmp_path / "tool_call_turn.puml"
    shutil.copyfile(src, tmp_puml)

    out = rd.render(tmp_puml)

    assert out == tmp_puml.with_suffix(".svg")
    data = out.read_bytes()
    assert data, "rendered SVG is empty"
    assert b"<svg" in data[:200], f"output is not SVG: {data[:80]!r}"


def test_live_render_pdf_is_nonempty_and_idempotent(tmp_path) -> None:
    """Live fixture-check: render the committed exemplar to PDF and assert a
    non-empty, well-formed PDF whose bytes are stable across two renders (the
    normalisation guarantee). Skipped when the server is unreachable, and renders
    into a tmp copy so the committed docs/architecture PDF is never rewritten."""
    if not rd.server_reachable():
        pytest.skip(f"PlantUML server unreachable at {rd.PLANTUML_URL}")
    src = _REPO / "docs" / "architecture" / "tool_call_turn.puml"
    assert src.exists(), "committed exemplar tool_call_turn.puml is missing"
    tmp_puml = tmp_path / "tool_call_turn.puml"
    shutil.copyfile(src, tmp_puml)

    out = rd.render_format(tmp_puml, "pdf")

    assert out == tmp_puml.with_suffix(".pdf")
    first = out.read_bytes()
    assert first, "rendered PDF is empty"
    assert first[:5] == b"%PDF-", f"output is not a PDF: {first[:16]!r}"

    # Re-render: the server stamps a fresh date/ID, but normalisation + skip-write
    # must leave the bytes identical — the idempotency acceptance criterion.
    again = rd.render_format(tmp_puml, "pdf").read_bytes()
    assert again == first, "PDF render is not idempotent across runs"
