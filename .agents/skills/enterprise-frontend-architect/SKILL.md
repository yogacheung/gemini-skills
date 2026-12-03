---
name: enterprise-frontend-architect
description: Architects production Next.js App Router and TypeScript frontend applications with DESIGN.md token systems, auth-guarded layouts and routes, SSR/ISR caching boundaries, and CSP security headers, backed by a deterministic architecture checker script. Don't use for WCAG/performance code audits (use ui-accessibility-audit) or headless browser E2E checks (use playwright-local-verify).
---

# Enterprise Frontend Architect

Use this skill when designing or hardening a production Next.js App Router / TypeScript web application so routing, design tokens, authentication boundaries, caching, and browser security headers follow enterprise standards from day one.

## Architectural Pillars

1. **App Router & Server-First Boundaries**:
   - Default to React Server Components (RSC); isolate `"use client"` to small interactive leaf components.
   - Co-locate `layout.tsx`, `loading.tsx`, `error.tsx`, and `not-found.tsx` at route-group boundaries so failures and streaming states never blank the shell.
2. **Design Token Discipline (`DESIGN.md`)**:
   - Define semantic tokens (surface, foreground, accent, status, spacing, radius, typography) in `DESIGN.md` and map them to CSS custom properties / Tailwind theme tokens—avoid hardcoded hex values scattered across components.
3. **Auth-Guarded Routes & Middleware**:
   - Enforce session validation in `middleware.ts` for route protection **and** re-verify authorization inside every Server Action and Route Handler (defense in depth; never trust middleware alone).
4. **SSR / ISR Caching Boundaries**:
   - Explicitly declare `cache`, `next: { revalidate, tags }`, or `export const dynamic` on data fetches; never cache authenticated user-specific responses in shared CDN/ISR layers.
5. **Security Headers & Client Env Hygiene**:
   - Configure `Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, and `X-Frame-Options` (or CSP `frame-ancestors`) in `next.config.*` or middleware.
   - Never expose secrets, private keys, or database URLs via `NEXT_PUBLIC_*` variables.

See concrete implementation blueprints in [references/nextjs-enterprise-patterns.md](references/nextjs-enterprise-patterns.md).

## Automated Architecture Check

Run the bundled stdlib Python checker against any Next.js/React project root:

```bash
python3 .agents/skills/enterprise-frontend-architect/scripts/check_frontend_arch.py /path/to/web-app
python3 .agents/skills/enterprise-frontend-architect/scripts/check_frontend_arch.py /path/to/web-app --json
```

Run `--help` to view all options. Address every `HIGH` finding (`NEXT_PUBLIC_` secret leaks, missing security headers) before deploying.
