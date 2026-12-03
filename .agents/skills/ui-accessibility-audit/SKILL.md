---
name: ui-accessibility-audit
description: Audits frontend components (HTML, JSX, TSX, CSS, React, Next.js) for WCAG 2.1 AA accessibility (semantic elements, ARIA, keyboard focus, color contrast) and React/Next.js performance anti-patterns (request waterfalls, barrel imports, unnecessary re-renders), outputting terse file:line findings. Don't use for backend API audits, database query tuning, or visual graphic design ideation.
---

# UI Accessibility & React Performance Audit

Use this skill to perform a fast, deterministic code audit of UI components and pages, reporting actionable findings in terse `file:line` format.

## Audit Workflow

1. **Read Target Files**: Inspect every target `.tsx`, `.jsx`, `.html`, and `.css` file in full before reporting.
2. **Apply Rule Catalog**: Check each file against the WCAG 2.1 AA and React/Next.js rules in [references/wcag-and-react-rules.md](references/wcag-and-react-rules.md):
   - **A11Y-SEM**: Non-semantic interactive elements (`<div onClick>`, `<span onClick>` without native `<button>`/`<a>`).
   - **A11Y-ARIA**: Missing accessible names (`aria-label` on icon-only buttons, `alt` on `<img>`, `<label htmlFor>` on form inputs).
   - **A11Y-FOCUS**: Removed focus outlines (`outline: none` / `outline-none` without `:focus-visible` replacement), broken tab order (`tabIndex > 0`), or modal focus-trap omissions.
   - **A11Y-CONTRAST**: Low-contrast text/icon pairings (normal text `< 4.5:1`, large text/UI `< 3:1`).
   - **PERF-WATERFALL**: Sequential `await` calls for independent data fetches instead of `Promise.all()`, or client `useEffect` fetch cascades.
   - **PERF-BARREL**: Barrel imports from large icon/UI/utility libraries (`import { X } from 'lucide-react'` or `'@mui/icons-material'` or `'lodash'` when direct subpath imports or tree-shaking config are absent).
   - **PERF-RERENDER**: Unstable inline objects/functions passed into memoized children, missing `key` or array-index `key` on dynamic lists, or derived state stored in `useEffect` + `useState`.
3. **Emit Terse `file:line` Output**:
   - Report one line per finding using the exact format below—no fluff, no filler prose.

## Required Output Format

```text
<file>:<line> [<SEVERITY>][<RULE_ID>] <concise issue> -> <minimal fix>
```

Example:

```text
src/components/Card.tsx:14 [HIGH][A11Y-SEM] Clickable <div> lacks keyboard support -> Replace with <button type="button">.
src/components/Card.tsx:2 [MEDIUM][PERF-BARREL] Barrel import from 'lucide-react' -> Import directly or verify optimizePackageImports.
```

## Summary Footer

End every audit with a single count line:

```text
Audit complete: <N> HIGH, <M> MEDIUM, <K> LOW across <F> files.
```
