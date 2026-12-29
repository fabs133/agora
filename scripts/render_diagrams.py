#!/usr/bin/env python
"""Render every ``docs/architecture/*.puml`` to a sibling ``.svg`` AND ``.pdf``
via the local PlantUML server.

Standalone by design: stdlib only, no project imports, so it runs in a bare
checkout with nothing installed. It PlantUML-text-encodes each source (raw
DEFLATE + PlantUML's URL-safe base64 alphabet), GETs ``/svg/<encoded>`` and
``/pdf/<encoded>`` from the server, and writes the two artifacts next to the
source. The SVG feeds the HTML/GitHub view; the PDF feeds LaTeX (xelatex embeds
the ``.pdf`` directly, avoiding the SVG-in-LaTeX rasterisation problem). One
source, two formats, generated together — so the two can never drift.

The server is the ``plantuml-server`` docker container from
``D:\\Projekte\\mcp-server\\docker\\plantuml.yml`` (``ports: "18080:8080"``), so
the default URL is ``http://localhost:18080`` (override with ``AGORA_PLANTUML_URL``).
If it is unreachable the script exits LOUDLY rather than silently leaving stale
artifacts — a diagram that quietly failed to regenerate reads as "up to date"
when it is not.

**Deterministic PDFs.** PlantUML stamps every PDF with a per-second
``/CreationDate`` and a random ``/ID``, so two renders of the *same* source
differ byte-for-byte — which would make the artifacts churn in git on every run
and defeat any staleness screen. :func:`_normalize_pdf` overwrites both fields
with fixed same-length values (same length ⇒ the PDF xref byte-offsets stay
valid), and the write path skips a file whose bytes are already current. The
result: re-running on unchanged sources is a genuine no-op — no new bytes, no
mtime churn.
"""

from __future__ import annotations

import base64
import os
import re
import string
import urllib.error
import urllib.request
import zlib
from pathlib import Path

#: Formats rendered for every source. SVG for HTML/GitHub, PDF for LaTeX
#: (xelatex embeds it directly), PNG for anything that cannot take vector --
#: slides, posts, issue threads. One source, three formats, generated
#: together, so none of them can drift from the others.
FORMATS = ("svg", "pdf", "png")

#: Linear scale factor for the PNG pass. PlantUML renders raster at its
#: natural size (~96 dpi), which is thin for print; 3x is print-usable at
#: 300 dpi and sharp on any display. ``skinparam dpi`` is ignored by the
#: server's PNG endpoint -- ``scale`` is the mechanism that works.
PNG_SCALE = 3

#: PlantUML server base URL. Port 18080 per mcp-server/docker/plantuml.yml.
#: Env-only by DESIGN: this script is standalone (stdlib only, no project
#: imports — see the module docstring) so it can run in a bare checkout with
#: nothing installed. It therefore CANNOT read Settings; AGORA_PLANTUML_URL is a
#: dev-tool knob outside the config distributor (candidate 5th allowlist entry,
#: integration-hardening 2B.3 — flagged for the owner).
PLANTUML_URL = os.environ.get("AGORA_PLANTUML_URL", "http://localhost:18080").rstrip("/")
#: Where the .puml sources live (rendered SVGs are written alongside them).
ARCH_DIR = Path(__file__).resolve().parents[1] / "docs" / "architecture"

# PlantUML uses standard base64 over the raw-deflated bytes, then remaps the
# alphabet to a URL-safe one. These translation tables convert between the two.
_B64 = (string.ascii_uppercase + string.ascii_lowercase + string.digits + "+/").encode()
_PLANTUML = (string.digits + string.ascii_uppercase + string.ascii_lowercase + "-_").encode()
_B64_TO_PLANTUML = bytes.maketrans(_B64, _PLANTUML)
_PLANTUML_TO_B64 = bytes.maketrans(_PLANTUML, _B64)


def plantuml_encode(text: str) -> str:
    """Encode PlantUML source into the server's URL token: raw-DEFLATE the UTF-8
    bytes (zlib stream minus its 2-byte header and 4-byte adler32 trailer), then
    base64 into PlantUML's ``0-9A-Za-z-_`` alphabet. Inverse of
    :func:`plantuml_decode`."""
    raw_deflate = zlib.compress(text.encode("utf-8"), 9)[2:-4]
    return base64.b64encode(raw_deflate).translate(_B64_TO_PLANTUML).decode("ascii")


def plantuml_decode(token: str) -> str:
    """Inverse of :func:`plantuml_encode` — used by the round-trip test to prove
    the encoding is lossless without needing the server."""
    raw_deflate = base64.b64decode(token.encode("ascii").translate(_PLANTUML_TO_B64))
    return zlib.decompress(raw_deflate, -15).decode("utf-8")


def server_reachable(url: str = PLANTUML_URL, timeout: float = 5.0) -> bool:
    """True iff the PlantUML server answers 200 at its root within ``timeout``."""
    try:
        with urllib.request.urlopen(url + "/", timeout=timeout) as resp:
            return resp.status == 200
    except (urllib.error.URLError, OSError):
        return False


# The only two non-deterministic fields PlantUML writes into a PDF. Both are
# replaced with fixed values of the SAME length, so every byte offset recorded in
# the PDF's xref table stays valid after substitution (see module docstring).
_PDF_DATE_RE = re.compile(rb"(/CreationDate \(D:)\d{14}(Z\))")
_PDF_ID_RE = re.compile(rb"(/ID \[)<[0-9A-Fa-f]{32}> <[0-9A-Fa-f]{32}>(\])")
_PDF_FIXED_ID = b"<00000000000000000000000000000000> <00000000000000000000000000000000>"


def _normalize_pdf(data: bytes) -> bytes:
    """Zero out the PDF's ``/CreationDate`` and ``/ID`` so the same source always
    renders to the same bytes. Idempotent; a no-op on already-normalised input and
    on any bytes that happen to lack the fields."""
    data = _PDF_DATE_RE.sub(rb"\g<1>00000000000000\g<2>", data)
    data = _PDF_ID_RE.sub(rb"\g<1>" + _PDF_FIXED_ID + rb"\g<2>", data)
    return data


def render_format(puml: Path, fmt: str, *, timeout: float = 30.0) -> Path:
    """Render one ``.puml`` to a sibling ``.<fmt>`` via the server's ``/<fmt>/``
    endpoint and return the output path. PDFs are normalised for determinism. The
    write is skipped when the file is already byte-current, so an unchanged source
    neither rewrites bytes nor bumps the mtime."""
    source = puml.read_text(encoding="utf-8")
    if fmt == "png":
        # Raster only: PlantUML renders PNG at its natural size, which is
        # fine on screen and too thin for print. Injected here rather than
        # written into the .puml so SVG and PDF stay byte-identical -- the
        # sources remain the single truth and only the raster pass is scaled.
        # Insert after the FIRST LINE, not after the "@startuml" token: the
        # sources use "@startuml <name>", so token-replacement would produce
        # "scale N <name>" and the server answers 400.
        head, sep, rest = source.partition("\n")
        source = f"{head}{sep}scale {PNG_SCALE}\n{rest}"
    token = plantuml_encode(source)
    with urllib.request.urlopen(f"{PLANTUML_URL}/{fmt}/{token}", timeout=timeout) as resp:
        data = resp.read()
    if fmt == "pdf":
        data = _normalize_pdf(data)
    out = puml.with_suffix(f".{fmt}")
    if not (out.exists() and out.read_bytes() == data):
        out.write_bytes(data)
    return out


def render(puml: Path, *, timeout: float = 30.0) -> Path:
    """Render one ``.puml`` file to a sibling ``.svg`` and return the SVG path.
    Back-compat wrapper over :func:`render_format`."""
    return render_format(puml, "svg", timeout=timeout)


def main() -> int:
    if not server_reachable():
        raise SystemExit(
            f"[render_diagrams] PlantUML server unreachable at {PLANTUML_URL} — "
            "start the plantuml-server container (docker compose -f "
            "D:/Projekte/mcp-server/docker/plantuml.yml up -d) before rendering."
        )
    sources = sorted(ARCH_DIR.glob("*.puml"))
    if not sources:
        raise SystemExit(f"[render_diagrams] no *.puml sources under {ARCH_DIR}")
    for puml in sources:
        outs = [render_format(puml, fmt) for fmt in FORMATS]
        rendered = ", ".join(f"{o.name} ({o.stat().st_size:,} B)" for o in outs)
        print(f"rendered {puml.name} -> {rendered}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
