#!/usr/bin/env python
"""Render ``docs/arc/arc.md`` to a publication PDF and a self-contained HTML
preview, entirely locally, via the pinned ``pandoc/latex`` docker image.

Standalone by design: stdlib only, no project imports, mirroring
``scripts/render_diagrams.py`` — it runs in a bare checkout, shells out to
Docker, and fails LOUDLY (named error, non-zero exit, the exact ``docker run``
line printed) rather than a silent no-op or a hang when Docker is down. That is
the ``agora doctor`` Conduit lesson applied to the paper build.

Three modes:

* default        — build ``arc.pdf`` and ``arc.html`` into ``docs/arc/build/``.
* ``--watch``    — poll the mtimes of ``arc.md``, ``metadata.yaml``, the bib, and
                   ``docs/architecture/*``; rebuild on any change, printing each
                   result. A failed rebuild is reported but does NOT stop the
                   watch (unlike a one-shot build, which exits non-zero).
* ``--serve``    — serve ``docs/arc/build/`` at ``http://localhost:8090``.
                   Combinable with ``--watch`` (server in a daemon thread, watch
                   loop in the foreground).
* ``--check-glyphs`` — build, then exit non-zero if xelatex reported any
                   ``Missing character`` (the Stage 4 glyph gate).

PDF path — two steps WE own, not pandoc's internal engine (Stage 4 ruling):
pandoc renders ``arc.md`` to ``build/arc.tex``, then ``xelatex`` compiles it
twice (the TOC needs the second pass). pandoc's own ``--pdf-engine`` run happens
in a temp dir and discards the log on success; owning the engine keeps
``build/arc.log`` so the glyph gate can read it. xelatex is required (the
document uses ``‴ § × → ↔ — ′`` etc.; pdflatex cannot set them).

Glyph gate: a missing glyph is a xelatex WARNING (``Missing character: There is
no <glyph> in font <font>``) that still exits 0 — a silent blank box in the PDF.
:func:`glyph_gate` parses the real build's log for those lines; every build
surfaces them as a warning, and ``--check-glyphs`` makes them fatal.

Figures are committed as both ``.svg`` (HTML) and ``.pdf`` (LaTeX);
``svg-to-pdf.lua`` swaps the extension for the PDF build only, so xelatex embeds
the vector ``.pdf`` while the HTML build keeps the inline SVG. Sections are
hand-numbered in the source, so NO ``--number-sections``.

Citations: ``--citeproc`` resolves the ``[@key]`` references against
``references.bib`` (verified entries only) with the numeric ``numeric.csl``
style, in both the .tex and HTML builds.

Watch-mode caveat: mtime polling can miss changes on a network/OneDrive-backed
path. The repo path here is local (``D:\\Projekte\\agora``), so this is fine;
noted for anyone who relocates the checkout.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import subprocess
import sys
import time
from pathlib import Path

#: Pinned image — never ``latest`` (the daemon-drift lesson applied to base
#: images). ubuntu variant: ships xelatex (TeX Live 2026), fontconfig, and
#: DejaVu Serif, which covers every glyph the document uses (the Stage 4 gate).
IMAGE = "pandoc/latex:3.10.0.0-ubuntu"

REPO_ROOT = Path(__file__).resolve().parents[1]
ARC_DIR = REPO_ROOT / "docs" / "arc"
BUILD_DIR = ARC_DIR / "build"
LUA_FILTER = "svg-to-pdf.lua"

#: Front matter (title, subtitle, author, date, abstract, keywords, and the
#: ``mainfont`` glyph pin) — single-sourced here so nothing drifts against the
#: body. pandoc reads it via ``--metadata-file``.
METADATA_FILE = "metadata.yaml"

#: Bibliography (verified citations only) + a numeric CSL. citeproc resolves the
#: ``[@key]`` citations against the .bib; the numeric style keeps in-text markers
#: clean where arXiv preprints carry no author. See ``references.bib``.
BIB_FILE = "references.bib"
CSL_FILE = "numeric.csl"

SERVE_HOST = "localhost"
SERVE_PORT = 8090

#: Preflight and per-build timeouts (seconds). Bounded so Docker being down or a
#: hung daemon surfaces as a named error, never an indefinite hang.
_PREFLIGHT_TIMEOUT = 15.0
_BUILD_TIMEOUT = 300.0

#: Files whose changes should trigger a watch rebuild.
def _watch_paths() -> list[Path]:
    paths = [
        ARC_DIR / "arc.md",
        ARC_DIR / METADATA_FILE,
        ARC_DIR / BIB_FILE,
        ARC_DIR / CSL_FILE,
        ARC_DIR / LUA_FILTER,
    ]
    paths += sorted((REPO_ROOT / "docs" / "architecture").glob("*"))
    return paths


def _volume() -> str:
    """Repo root as a Docker ``-v`` source. Docker on Windows accepts the
    forward-slash drive form (``D:/Projekte/agora``), which is what
    :meth:`Path.as_posix` yields; on POSIX it is already correct."""
    return REPO_ROOT.as_posix()


def _docker_cmd(args: list[str], *, entrypoint: str | None = None) -> list[str]:
    """A full ``docker run`` argv with the repo mounted at ``/data`` and the
    working dir at ``docs/arc``. Default entrypoint is the image's (pandoc); pass
    ``entrypoint="xelatex"`` to drive the engine ourselves (Stage 4)."""
    cmd = ["docker", "run", "--rm"]
    if entrypoint is not None:
        cmd += ["--entrypoint", entrypoint]
    cmd += ["-v", f"{_volume()}:/data", "-w", "/data/docs/arc", IMAGE, *args]
    return cmd


def _tex_args() -> list[str]:
    """pandoc: arc.md -> build/arc.tex. We own the engine step (Stage 4 ruling):
    pandoc must NOT compile internally, because it does so in a temp dir and
    discards the xelatex log the glyph gate reads. So this stops at LaTeX."""
    return [
        "arc.md", "-o", "build/arc.tex",
        f"--metadata-file={METADATA_FILE}",
        "--standalone", "--toc",
        f"--lua-filter={LUA_FILTER}",
        "--citeproc", f"--bibliography={BIB_FILE}", f"--csl={CSL_FILE}",
    ]


def _xelatex_args() -> list[str]:
    """One xelatex pass over build/arc.tex. Run from docs/arc (the cwd) so the
    figures' ``../architecture/*.pdf`` paths resolve, with ``-output-directory``
    keeping arc.pdf/arc.log/arc.aux in build/. Run twice — the TOC needs the
    second pass to see the page numbers the first pass recorded."""
    return [
        "-interaction=nonstopmode",
        "-output-directory=build",
        "build/arc.tex",
    ]


def _html_args() -> list[str]:
    return [
        "arc.md", "-o", "build/arc.html",
        f"--metadata-file={METADATA_FILE}",
        "--standalone", "--embed-resources",
        "--citeproc", f"--bibliography={BIB_FILE}", f"--csl={CSL_FILE}",
    ]


class BuildError(RuntimeError):
    """A docker/pandoc invocation failed. Carries the full command and output so
    callers can print it verbatim — the failure must be debuggable without
    reading this script."""


def _run_docker(args: list[str], label: str, *, entrypoint: str | None = None) -> None:
    """Run one containerised step. Raises :class:`BuildError` (never silently
    no-ops) with the exact command line and captured output on any failure or
    timeout."""
    cmd = _docker_cmd(args, entrypoint=entrypoint)
    printable = " ".join(cmd)
    try:
        proc = subprocess.run(
            cmd, cwd=REPO_ROOT, capture_output=True, text=True, timeout=_BUILD_TIMEOUT
        )
    except FileNotFoundError as exc:  # docker not installed / not on PATH
        raise BuildError(
            f"`docker` not found on PATH - is Docker installed and running?\n"
            f"  command: {printable}"
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise BuildError(
            f"{label} build timed out after {_BUILD_TIMEOUT:.0f}s "
            f"(Docker hung or the daemon is unresponsive).\n  command: {printable}"
        ) from exc
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip()[-2000:]
        raise BuildError(
            f"{label} build failed (exit {proc.returncode}).\n"
            f"  command: {printable}\n"
            f"  output tail:\n{tail}"
        )


def docker_available(timeout: float = _PREFLIGHT_TIMEOUT) -> bool:
    """True iff the Docker daemon answers ``docker info`` within ``timeout``.
    The programmatic parallel to render_diagrams' ``server_reachable`` — used by
    the test suite to skip the live build on a Docker-less checkout/CI."""
    try:
        proc = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True, text=True, timeout=timeout,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return False
    return proc.returncode == 0


def _preflight() -> None:
    """Confirm the Docker daemon answers before attempting a build, so an outage
    is one clear line rather than a confusing pandoc error. Bounded by a timeout
    so a hung daemon cannot stall the script."""
    try:
        proc = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True, text=True, timeout=_PREFLIGHT_TIMEOUT,
        )
    except FileNotFoundError:
        raise SystemExit(
            "[render_paper] `docker` not found on PATH - install Docker Desktop "
            "and start it before rendering."
        ) from None
    except subprocess.TimeoutExpired:
        raise SystemExit(
            f"[render_paper] `docker info` did not respond within "
            f"{_PREFLIGHT_TIMEOUT:.0f}s - the Docker daemon appears to be hung or "
            "still starting."
        ) from None
    if proc.returncode != 0:
        raise SystemExit(
            "[render_paper] Docker daemon unreachable - start Docker Desktop "
            f"before rendering.\n  {(proc.stderr or proc.stdout).strip()}"
        )


def build(*, verbose: bool = True) -> None:
    """Build both artifacts into ``docs/arc/build/``. Raises :class:`BuildError`
    on failure (the caller decides whether that is fatal).

    The PDF is two steps we own (Stage 4 ruling): pandoc renders arc.md to
    build/arc.tex, then xelatex compiles it TWICE (TOC), leaving build/arc.log
    for the glyph gate. After building, any ``Missing character`` the typesetter
    reported is surfaced as a loud warning — the silent-blank-box catch."""
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    _run_docker(_tex_args(), "pandoc->tex")
    _run_docker(_xelatex_args(), "xelatex pass 1", entrypoint="xelatex")
    _run_docker(_xelatex_args(), "xelatex pass 2", entrypoint="xelatex")
    _run_docker(_html_args(), "HTML")
    if verbose:
        pdf, html = BUILD_DIR / "arc.pdf", BUILD_DIR / "arc.html"
        print(
            f"[render_paper] built {pdf.relative_to(REPO_ROOT)} "
            f"({pdf.stat().st_size:,} B) and {html.relative_to(REPO_ROOT)} "
            f"({html.stat().st_size:,} B)"
        )
    missing = glyph_gate()
    if missing:
        print(
            f"[render_paper] WARNING: xelatex could not set "
            f"{len(missing)} glyph(s) - they render as blank boxes:",
            file=sys.stderr,
        )
        for line in missing:
            print(f"  {line}", file=sys.stderr)


def _parse_missing(log_text: str) -> list[str]:
    """Return the deduped ``Missing character`` lines from an xelatex log,
    verbatim — each already names the glyph and the font, so diagnosis is free.
    Pure and stdlib-only, so the gate's parser is unit-testable without Docker."""
    seen: set[str] = set()
    out: list[str] = []
    for line in log_text.splitlines():
        if "Missing character" in line:
            stripped = line.strip()
            if stripped not in seen:
                seen.add(stripped)
                out.append(stripped)
    return out


def glyph_gate() -> list[str]:
    """The Stage 4 gate: interrogate the REAL build's xelatex log
    (``build/arc.log``) for glyphs the font could not set. Empty list = every
    glyph in the actual document was typeset; a non-empty list is exactly the
    silent-blank-box failure this gate exists to catch. Assumes a prior build."""
    log = BUILD_DIR / "arc.log"
    if not log.exists():
        raise BuildError(
            f"no xelatex log at {log.relative_to(REPO_ROOT)} - run a PDF build first"
        )
    return _parse_missing(log.read_text(encoding="utf-8", errors="replace"))


def _signature() -> dict[str, float]:
    """mtime of every watched path that currently exists."""
    return {str(p): p.stat().st_mtime for p in _watch_paths() if p.exists()}


def watch(poll: float = 1.0) -> None:
    """Rebuild on any change to a watched path. A failed rebuild is printed and
    the loop continues (a transient LaTeX error should not kill the watcher)."""
    print(
        f"[render_paper] watching {ARC_DIR.relative_to(REPO_ROOT)} and "
        f"docs/architecture - Ctrl-C to stop"
    )
    last = _signature()
    while True:
        time.sleep(poll)
        now = _signature()
        if now == last:
            continue
        last = now
        stamp = time.strftime("%H:%M:%S")
        try:
            build(verbose=False)
            print(f"[render_paper] {stamp} rebuilt arc.pdf + arc.html")
        except BuildError as exc:
            print(f"[render_paper] {stamp} rebuild FAILED:\n{exc}", file=sys.stderr)


def serve() -> http.server.ThreadingHTTPServer:
    """Return a threading HTTP server rooted at ``build/`` (not yet serving)."""
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(BUILD_DIR)
    )
    return http.server.ThreadingHTTPServer((SERVE_HOST, SERVE_PORT), handler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render docs/arc/arc.md to PDF + HTML.")
    parser.add_argument("--watch", action="store_true", help="rebuild on source changes")
    parser.add_argument(
        "--serve", action="store_true",
        help=f"serve build/ at http://{SERVE_HOST}:{SERVE_PORT}",
    )
    parser.add_argument(
        "--check-glyphs", action="store_true",
        help="build, then FAIL if xelatex reported any Missing character (Stage 4 gate)",
    )
    args = parser.parse_args(argv)

    _preflight()

    # Initial build. In watch mode a failure is reported but does not abort (the
    # watcher should survive a bad edit); otherwise it is fatal and loud.
    try:
        build()
    except BuildError as exc:
        if not args.watch:
            raise SystemExit(f"[render_paper] {exc}") from None
        print(f"[render_paper] initial build FAILED:\n{exc}", file=sys.stderr)

    if args.check_glyphs:
        missing = glyph_gate()
        if missing:
            raise SystemExit(
                "[render_paper] glyph gate RED - xelatex could not set "
                f"{len(missing)} glyph(s):\n" + "\n".join(f"  {m}" for m in missing)
            )
        print("[render_paper] glyph gate GREEN - every glyph in the build was set")
        return 0

    if args.serve:
        httpd = serve()
        url = f"http://{SERVE_HOST}:{SERVE_PORT}/arc.html"
        print(f"[render_paper] serving docs/arc/build at {url} - Ctrl-C to stop")
        if args.watch:
            import threading

            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            try:
                watch()
            except KeyboardInterrupt:
                print("\n[render_paper] stopped")
                httpd.shutdown()
        else:
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                print("\n[render_paper] stopped")
                httpd.shutdown()
        return 0

    if args.watch:
        try:
            watch()
        except KeyboardInterrupt:
            print("\n[render_paper] stopped")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
