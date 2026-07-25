"""Tests for scripts/render_paper.py — the standalone pandoc/xelatex paper build.

Two levels: pure command-construction checks (always run, no Docker) that pin the
plan's binding options, and one live build of the committed source (skipped when
Docker is unreachable) that asserts a real PDF and a self-contained HTML.
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location(
    "render_paper", _REPO / "scripts" / "render_paper.py"
)
rp = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(rp)


def test_image_is_pinned_not_latest() -> None:
    """The base image must be version-pinned (the daemon-drift lesson)."""
    assert rp.IMAGE.startswith("pandoc/latex:")
    tag = rp.IMAGE.split(":", 1)[1]
    assert tag not in {"latest", ""} and "latest" not in tag


def test_docker_cmd_mounts_repo_posix_and_sets_workdir() -> None:
    cmd = rp._docker_cmd(["arc.md"])
    assert cmd[:3] == ["docker", "run", "--rm"]
    # volume source is the repo root in forward-slash form (Docker-on-Windows safe)
    vol = cmd[cmd.index("-v") + 1]
    assert vol == f"{_REPO.as_posix()}:/data"
    assert "\\" not in vol.split(":/data")[0]
    assert cmd[cmd.index("-w") + 1] == "/data/docs/arc"
    assert rp.IMAGE in cmd


def test_tex_args_stop_at_latex_so_we_own_the_engine() -> None:
    """Stage 4 ruling: pandoc renders to .tex, NOT straight to PDF — otherwise it
    compiles in a temp dir and discards the log the glyph gate reads."""
    args = rp._tex_args()
    assert args[args.index("-o") + 1] == "build/arc.tex"
    assert "--standalone" in args and "--toc" in args
    assert f"--lua-filter={rp.LUA_FILTER}" in args
    assert f"--metadata-file={rp.METADATA_FILE}" in args
    # sections are hand-numbered in the source — auto-numbering would double them
    assert "--number-sections" not in args
    # the engine is ours now, not pandoc's internal run
    assert not any(a.startswith("--pdf-engine") for a in args)


def test_xelatex_args_are_nonstop_and_keep_outputs_in_build() -> None:
    args = rp._xelatex_args()
    assert "-interaction=nonstopmode" in args
    assert "-output-directory=build" in args  # arc.pdf/arc.log/arc.aux land here
    assert args[-1] == "build/arc.tex"


def test_docker_cmd_entrypoint_override() -> None:
    """Default entrypoint is the image's (pandoc); xelatex passes override it."""
    assert "--entrypoint" not in rp._docker_cmd(["arc.md"])
    xe = rp._docker_cmd(rp._xelatex_args(), entrypoint="xelatex")
    assert xe[xe.index("--entrypoint") + 1] == "xelatex"


def test_glyph_gate_parser_reports_missing_lines_deduped() -> None:
    """The gate's log parser (pure, no Docker) picks out Missing character lines
    verbatim and deduplicates repeats of the same glyph."""
    log = (
        "This is XeTeX\n"
        "Missing character: There is no ✓ (U+2713) in font DejaVu Serif/OT:...\n"
        "Overfull \\hbox ...\n"
        "Missing character: There is no ✓ (U+2713) in font DejaVu Serif/OT:...\n"
        "Output written on arc.pdf\n"
    )
    missing = rp._parse_missing(log)
    assert len(missing) == 1  # deduped
    assert "U+2713" in missing[0] and "DejaVu Serif" in missing[0]
    assert rp._parse_missing("a clean log with no warnings\n") == []


def test_html_args_are_self_contained_and_carry_no_pdf_only_flags() -> None:
    args = rp._html_args()
    assert "--standalone" in args and "--embed-resources" in args
    assert f"--metadata-file={rp.METADATA_FILE}" in args
    # the svg->pdf rewrite and xelatex belong to the PDF path only
    assert not any(a.startswith("--lua-filter") for a in args)
    assert not any(a.startswith("--pdf-engine") for a in args)
    assert args[args.index("-o") + 1] == "build/arc.html"


def test_metadata_yaml_holds_the_front_matter() -> None:
    """The relocated front matter (Stage 3 ruling) lives in metadata.yaml,
    single-sourced: title, subtitle, author+ORCID, date, abstract, keywords, the
    mainfont glyph pin, and the repo URL."""
    import yaml

    meta = yaml.safe_load((rp.ARC_DIR / rp.METADATA_FILE).read_text(encoding="utf-8"))
    for key in ("title", "subtitle", "author", "date", "abstract", "keywords", "mainfont", "repo"):
        assert meta.get(key), f"metadata.yaml is missing {key!r}"
    assert "0009-0008-8447-6159" in meta["author"], "author must carry the ORCID"
    assert meta["mainfont"] == "DejaVu Serif"
    assert meta["repo"].startswith("https://github.com/")


def test_arc_front_matter_was_relocated_out_of_the_body() -> None:
    """arc.md must NOT duplicate what metadata.yaml now owns: no H1 title, no
    ``## Abstract`` heading. The standfirst claim stays exactly once, and the
    blank line before ``---`` is preserved so it renders as a rule, not a setext
    heading."""
    text = (rp.ARC_DIR / "arc.md").read_text(encoding="utf-8")
    assert "# Measuring Without Fooling Yourself" not in text
    assert "## Abstract" not in text
    assert text.count("Companion record: this repository") == 1
    # standfirst paragraph, blank line, then the rule (not "<standfirst>\n---")
    assert "in commit order.*\n\n---\n" in text


def test_lua_filter_exists() -> None:
    assert (rp.ARC_DIR / rp.LUA_FILTER).exists(), "svg-to-pdf.lua is missing"


@pytest.mark.slow
@pytest.mark.skipif(
    os.getenv("AGORA_E2E") != "1",
    reason="AGORA_E2E=1 gates the live pandoc/xelatex build (needs Docker + the image)",
)
def test_live_build_produces_pdf_and_self_contained_html() -> None:
    """Live check: build the committed arc.md and assert a real PDF plus a
    self-contained HTML with the figures inlined. Skipped when Docker is down."""
    if not rp.docker_available():
        pytest.skip("Docker daemon unreachable")
    rp.build(verbose=False)

    pdf = rp.BUILD_DIR / "arc.pdf"
    html = rp.BUILD_DIR / "arc.html"
    log = rp.BUILD_DIR / "arc.log"
    assert pdf.exists() and html.exists()
    # engine is ours: the xelatex log is retained in build/ for the glyph gate
    assert log.exists(), "build/arc.log was not retained (engine ownership regressed)"

    pdf_bytes = pdf.read_bytes()
    assert pdf_bytes[:5] == b"%PDF-", "PDF output is not a PDF"

    html_text = html.read_text(encoding="utf-8", errors="replace")
    # --embed-resources inlines the SVG figures as data: URIs, so no build-time
    # relative path to ../architecture survives into the served file.
    assert "data:image" in html_text, "figures were not embedded into the HTML"
    assert "../architecture/" not in html_text, "HTML still references external figure paths"


@pytest.mark.slow
@pytest.mark.skipif(
    os.getenv("AGORA_E2E") != "1",
    reason="AGORA_E2E=1 gates the live glyph gate (needs Docker + the image)",
)
def test_glyph_gate_green_on_the_real_build() -> None:
    """Stage 4 acceptance: the committed document's real xelatex log carries zero
    Missing character lines — every glyph it uses is set in the font it is
    typeset in. (The RED direction is red-teamed manually per the phase-0 rule;
    the parser is unit-tested in test_glyph_gate_parser_reports_missing_lines.)"""
    if not rp.docker_available():
        pytest.skip("Docker daemon unreachable")
    rp.build(verbose=False)
    missing = rp.glyph_gate()
    assert missing == [], "xelatex could not set some glyphs:\n" + "\n".join(missing)
