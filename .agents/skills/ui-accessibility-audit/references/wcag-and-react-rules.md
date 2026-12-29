# WCAG 2.1 AA & React/Next.js Audit Rules

Use this catalog as the authoritative checklist when auditing UI files.

## 1. Accessibility (WCAG 2.1 AA)

| Rule ID | Severity | Pattern to Flag | Minimal Fix |
| :--- | :--- | :--- | :--- |
| `A11Y-SEM` | HIGH | `<div onClick={...}>`, `<span onClick={...}>`, or `<li onClick={...}>` used as a button or link | Use native `<button type="button">` or `<a href="...">`. |
| `A11Y-IMG` | HIGH | `<img>` or Next.js `<Image>` missing `alt` prop | Add descriptive `alt="..."` (or `alt=""` if purely decorative). |
| `A11Y-LABEL` | HIGH | `<input>`, `<select>`, or `<textarea>` without associated `<label htmlFor>`, `aria-label`, or `aria-labelledby`; icon-only `<button>` without `aria-label` | Associate `<label htmlFor={id}>` or add `aria-label`. |
| `A11Y-FOCUS` | HIGH | `outline: none`, `outline: 0`, or Tailwind `outline-none` without a visible `:focus-visible` ring; `tabIndex > 0` | Keep default focus ring or add `focus-visible:ring-2`; use `tabIndex={0}` or `-1` only. |
| `A11Y-CONTRAST` | MEDIUM | Low-contrast combinations (e.g., light gray text `#9ca3af` on white `#ffffff`, `< 4.5:1` for normal text or `< 3:1` for large text/controls) | Darken foreground or increase background contrast to meet WCAG AA. |
| `A11Y-HEADING` | LOW | Skipped heading levels (`<h1>` straight to `<h4>`) or multiple `<h1>` tags per page | Follow sequential `<h1>` → `<h2>` → `<h3>` hierarchy. |
| `A11Y-DIALOG` | HIGH | Custom modal/drawer without `role="dialog"`, `aria-modal="true"`, `aria-labelledby`, `Escape` key handler, or `aria-label` on icon-only `✕` close buttons | Use native `<dialog>` or add `role="dialog" aria-modal="true"`, `aria-labelledby`, `Escape` handler, and `aria-label="Close"`. |
| `A11Y-LIVE` | MEDIUM | Dynamic status banners, turn indicators, or error alerts updated via JS without a live region | Add `aria-live="polite"` (or `role="alert"` for urgent errors) on dynamic status containers. |
| `A11Y-TOOLTIP` | MEDIUM | Floating hover tooltip relies only on `mouseleave` and freezes on screen when its target element re-renders or detaches | Track the anchor element and hide tooltip on DOM re-render, `pointerdown`, `scroll`, `blur`, and detached-anchor `mousemove`. |

## 2. React & Next.js Performance

| Rule ID | Severity | Pattern to Flag | Minimal Fix |
| :--- | :--- | :--- | :--- |
| `PERF-WATERFALL` | HIGH | Consecutive `await` calls on independent async operations (`const a = await fetchA(); const b = await fetchB();`) | Run in parallel with `const [a, b] = await Promise.all([fetchA(), fetchB()])`. |
| `PERF-BARREL` | MEDIUM | Barrel imports pulling full icon/component/utility indexes (`import { X } from 'lodash'`, `import { Y } from '@mui/icons-material'`, or project-internal `../components` barrel files in client bundles) | Import from direct subpath (`lodash/debounce`, `@mui/icons-material/Add`) or enable `experimental.optimizePackageImports` in `next.config`. |
| `PERF-DERIVED-STATE` | MEDIUM | `useEffect` calling `setState` solely to mirror props or another state value | Compute derived values directly during render (or `useMemo` if expensive). |
| `PERF-KEY` | MEDIUM | Dynamic list `.map((item, idx) => <Row key={idx} ... />)` where items can reorder/insert/delete | Use a stable unique ID (`key={item.id}`). |
| `PERF-RERENDER` | LOW | Inline object/array/callback literals passed to `React.memo` children or hot list items | Hoist static constants or stabilize with `useCallback` / `useMemo`. |
| `PERF-CLIENT-BOUNDARY` | MEDIUM | `"use client"` placed at a high layout/page boundary when only a small leaf control needs interactivity | Push `"use client"` down to the smallest interactive leaf component. |
