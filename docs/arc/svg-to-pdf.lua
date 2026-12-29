-- svg-to-pdf.lua — rewrite figure targets from .svg to .pdf for LaTeX/PDF output.
--
-- The architecture figures are committed in BOTH formats (scripts/render_diagrams.py):
-- .svg for HTML/GitHub, .pdf for LaTeX. arc.md references the .svg (the GitHub view
-- must work), but xelatex cannot embed SVG — it needs the sibling .pdf. This filter
-- swaps the extension so the PDF build picks up <name>.pdf while the source, and the
-- HTML build, keep <name>.svg untouched.
--
-- Attach it ONLY to the PDF invocation (that is how "PDF output only" is enforced);
-- the FORMAT guard below is a second belt so the filter is inert if ever mis-attached
-- to a non-LaTeX output.

function Image(img)
  if FORMAT:match("latex") and img.src:sub(-4) == ".svg" then
    img.src = img.src:sub(1, -5) .. ".pdf"
  end
  return img
end
