# Paper rendering pipeline — plan (no code; handover to executor)

*Drafted 2026-07-25. Goal: render `docs/arc/arc.md` to a publication PDF
and an HTML preview, entirely locally, with a localhost preview server —
no system-wide TeX install, no online renderer. Branch:
`chore/paper-rendering` off main.*

## Findings that set the scope

Surveyed on the reference box: **no local toolchain exists** — no
pandoc, no pdflatex/xelatex/lualatex, no tectonic, no latexmk, and no
TeX or pandoc Docker images. `D:\Projekte\manifold-paper` holds bare
`main.tex` + `references.bib` with nothing able to build them, so prior
papers were compiled off-machine (Overleaf or equivalent). Nothing to
recover or reuse; this is a clean build.

## Decisions (with rationale)

- **Image: `pandoc/latex`, not `texlive/texlive`.** The source is
  Markdown; pandoc goes md -> LaTeX -> PDF in one step. ~1-2 GB vs ~5 GB.
  If a venue later demands hand-maintained LaTeX, pandoc exports `.tex`
  and the full image becomes worth pulling *then*, not now.
- **Script shape mirrors `scripts/render_diagrams.py`**: stdlib-only,
  shells out to Docker, fails loudly when Docker is down. Same pattern,
  same discipline, no new concepts in the repo.
- **PDF engine: xelatex.** The document contains `≠ § ‴ × → ✓ —` and
  pdflatex cannot handle them. This is a hard requirement, not a
  preference (see the glyph gate in Stage 4).
- **No `--number-sections`.** Sections are already hand-numbered
  (`## 0.`, `## 1.` …); auto-numbering would double them.
- **Figures: one source, two formats, generated from the same `.puml`.**
  PlantUML serves `/pdf/` exactly as it serves `/svg/`. Extending the
  existing renderer to emit both prevents SVG/PDF drift — the same
  reasoning as F20's re-runnable records and F24's staleness screen.
- **Bibliography: build it.** Currently citations are prose ("(arXiv
  2606.26300)"). A paper whose thesis is verifiable claims should have
  machine-checkable references, and the verified list already exists in
  Appendix B. Staged last so the pipeline lands first.

## Stage 0 — commit the approved edits (separate, first)

`docs/arc/arc.md` (v0.94: finished-vs-landed, S6 mechanism, axiom
derivation, related work, FACT/PROSE cross-reference fix) and the new
`docs/theory/verification-and-decomposition.md` are approved and
uncommitted. Commit them as their own change **before** any rendering
work — different concern, clean history, and the rendering stages should
build against a committed source.

## Stage 1 — figures in both formats

Extend `scripts/render_diagrams.py`: for every `docs/architecture/*.puml`
emit BOTH `.svg` (HTML/GitHub) and `.pdf` (LaTeX), via the PlantUML
server's `/svg/` and `/pdf/` endpoints. Existing encoding logic and the
loud-failure-when-server-down behaviour are unchanged.
**Acceptance:** all five diagrams produce a non-empty `.pdf` beside the
existing `.svg`; re-running on unchanged sources is idempotent; the
existing render test still passes and gains a PDF assertion.

## Stage 2 — `scripts/render_paper.py`

Stdlib only. Invokes `docker run --rm -v <repo-root>:/data -w /data/docs/arc
pandoc/latex …`. Handle Windows path -> Docker volume conversion; fail
loudly with the exact `docker` command on failure.

Three modes:
- default: build `arc.pdf` and `arc.html` into `docs/arc/build/`
- `--watch`: poll mtimes of `arc.md`, `metadata.yaml`, the bib, and
  `docs/architecture/*` — rebuild on change, print each build result
- `--serve`: `http.server` on `localhost:8090` over `docs/arc/build/`
  (combinable with `--watch`)

PDF options: `--pdf-engine=xelatex --standalone --toc`, no section
numbering. HTML options: `--standalone --embed-resources` so the preview
is a single self-contained file (SVG figures inline, no broken relative
paths through the server).

**SVG->PDF path rewriting:** a small pandoc Lua filter that rewrites
image targets ending `.svg` to `.pdf` **for the PDF output only**; HTML
keeps `.svg`. Filter lives at `docs/arc/svg-to-pdf.lua`. (Fallback if the
filter proves awkward: render from a temp copy with the substitution
applied — but the filter is the pandoc-native solution and should be
tried first.)

`docs/arc/build/` is gitignored — artifacts regenerate.

**Acceptance:** one command produces both artifacts from a clean tree;
`--serve` shows them at `localhost:8090`; killing Docker produces a named
error and a non-zero exit, never a silent no-op or a hang (the
`agora doctor` Conduit lesson).

## Stage 3 — paper front matter

`docs/arc/metadata.yaml`: title, subtitle, author, ORCID
(0009-0008-8447-6159), date, abstract, keywords, and the repo URL.
Pandoc reads it via `--metadata-file`. The abstract already exists in
`arc.md` — move it to metadata or reference it; do not duplicate it in
two places that can drift (F26).

**Front-matter ruling (binding — resolves the stop-and-flag):**

MOVE to `metadata.yaml`, DELETE from `arc.md`: L1 title; L3 subtitle; from L5 the author name, ORCID, version ("Draft v0.94") and date; L12–30 the `## Abstract` heading and its text.

KEEP in `arc.md` as the first body element, italic, immediately before the `---` and §0 — the substantive sentence only: *"Companion record: this repository. All claims cite committed artifacts; readers who trust nothing can re-run the verification records and read the pre-registrations in commit order."*

Why it stays in the body rather than folding onto the abstract: it is a CLAIM about the paper's evidentiary standard, not front matter. The abstract closes on "what may never be waived" — a deliberate rhetorical landing — and appending a practical pointer blunts it and mixes registers. The abstract also becomes the Zenodo deposit description, where "Companion record: this repository" reads without its referent. As a standfirst after the abstract and before §0, it lands where a reader needs it.

DROPPED deliberately: L5's parenthetical changelog ("theory imports: finished-vs-landed, …"). Git log carries it; keeping it in the file too is the same fact in two places that can drift (F26). Version and date survive in metadata.

**Markdown gotcha:** preserve the blank line between the italic standfirst and `---`. Without it, `---` under a text line is a setext H2, not a horizontal rule.

**Acceptance:** the rendered PDF opens with a proper title block and
abstract; `arc.md` contains no duplicated title, subtitle, or abstract text; the standfirst sentence appears exactly once, in the body; the `---` renders as a rule, not a heading.

## Stage 4 — the glyph gate (do not skip)

*Rewritten 2026-07-25 after an executor stop-and-flag. The original spec
hardcoded a test string `≠ § ‴ × → ✓ — ×` asserted from memory: `✓` and
`≠` appear NOWHERE in the sources, and DejaVu Serif cannot set `✓` at
all — so the gate as written would have failed on a glyph the paper does
not contain, in a font correctly chosen. A hardcoded glyph list is the
same fact in two places, drifting on day one (F24/F26). It is removed.*

**Verified:** the document's actual non-ASCII set is nine glyphs —
`§ · × – — ′ ‴ → ↔` — and DejaVu Serif covers all nine, `‴` included.
The font choice stands; only the gate changes.

**The gate: assert on the real build's xelatex log.** No test string, no
derived glyph set, no synthetic document — the build IS the test.
xelatex emits `Missing character: There is no <glyph> in font <font>`
as a WARNING and exits 0, which is exactly the silent-blank-box failure
this stage exists to catch. Parse the log; assert zero such lines; on
failure print the offending glyph and font verbatim (the log names both,
so diagnosis is free).

Why this beats both the original spec and a derived-set precheck:
- **Nothing to drift.** A derived set is still a second representation
  of the document; the log is the typesetter's own report about the
  actual artifact.
- **It covers fonts the mainfont check would miss.** Code spans and
  fenced blocks are set in the MONO font, whose coverage differs. Real-
  build gating tests every glyph in the font it is actually typeset in;
  a mainfont-only precheck does not.
- **It grows automatically.** New glyphs introduced by future edits, by
  `metadata.yaml`, or by Stage 5's bibliography (author names carry
  diacritics) are covered without touching the gate.

**Consequence for Stage 2 (binding):** pandoc must NOT manage the engine
internally, because it renders in a temp directory and discards the log
on success. The PDF path becomes two steps we own: `pandoc … -o arc.tex`,
then `xelatex -interaction=nonstopmode arc.tex` run twice (TOC needs the
second pass), keeping `arc.log` in the build directory. Update Stage 2's
implementation accordingly; its acceptance criteria are unchanged.

**Acceptance:** the built PDF's log contains zero `Missing character`
lines; deliberately introducing a glyph the font lacks (e.g. `✓`) makes
the gate go red with the glyph and font named — red-team it once before
trusting it, per the phase-0 rule. If a *wanted* glyph turns out to be
uncoverable, report before substituting anything in the source: changing
`F18‴` would break cross-references into the findings record.
## Stage 5 — bibliography (last)

Build `docs/arc/references.bib` from the verified citations in the theory
document's Appendix B: Verification Horizon (2606.26300), verification
gap (2602.18998), self-verification cliff (ICML 2026), VAGEN
(2602.00575), ProgRM (2505.18121), RubricBench (2603.01562), Support
Vector Rubrics (2606.08077), UltraHorizon (2509.21766). Convert the
inline prose citations in §11 to `[@key]` syntax; add `--citeproc
--bibliography=references.bib` and a CSL style.

**Do NOT add the three `[UNVERIFIED]` entries** (SPARK, the RaR family,
Context-Folding) — they are flagged not-for-publication and must not
enter a bibliography.

**Acceptance:** a test asserting bib keys and the theory document's
Appendix B agree in both directions — every bib entry appears in the
status table and vice versa. That makes the citation-status table a
mechanically checked artifact rather than a claim, which is the point.

## Out of scope

Journal-specific LaTeX templates; the companion theory paper's own
rendering (same pipeline will serve it later, unchanged); Zenodo upload
mechanics; **changes to the paper's argument or claims** in `arc.md`.

*Fence correction (2026-07-25, after an executor stop-and-flag):* this clause originally read "changing any prose beyond the abstract relocation", which wrongly swept in mechanical front matter and made Stage 3's own acceptance criterion unreachable — pandoc renders BOTH a metadata title block and the body H1/H2, so a title block requires removing the body copies. Front matter is format, not argument. The fence protects claims; it does not protect line 1.

## Risks

- `pandoc/latex` image contents vary by tag: pin an explicit version tag,
  do not use `latest` (the daemon-drift lesson applied to base images).
- Windows volume mounting is the most likely source of a first-run
  failure; the error path must print the full `docker run` line so it is
  debuggable without reading the script.
- Watch mode on a network/OneDrive-backed path can miss mtime changes —
  if the repo path is local (it is: `D:\Projekte\agora`), fine; note it
  in the script docstring.
