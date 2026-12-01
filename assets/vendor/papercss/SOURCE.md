# PaperCSS vendor notice

- Upstream: https://github.com/papercss/papercss
- File: `master/dist/paper.min.css`
- License: ISC (see `LICENSE.md`)
- Local SHA256: `9B27B65F5A75F3B342EABC182B7A2159706FFAA9BE033A422A69A67D1B152B5A`
- Local change: removed the Google Fonts `@import` line so the local-first app works offline.
  PaperCSS component classes and rules are otherwise unchanged.

The same CSS is embedded in `app.py` as `PAPER_CSS` for single-file exe packaging.
