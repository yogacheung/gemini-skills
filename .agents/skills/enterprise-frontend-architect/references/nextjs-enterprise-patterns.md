# Next.js Enterprise Architecture Patterns

Reference patterns for production Next.js App Router and TypeScript web applications.

## 1. Route Group & Boundary Layout

```text
src/
├── app/
│   ├── layout.tsx              # Root HTML, fonts, semantic theme tokens
│   ├── error.tsx               # Global client error boundary
│   ├── not-found.tsx           # Branded 404 fallback
│   ├── (public)/               # Marketing & unauthenticated routes (ISR-safe)
│   └── (dashboard)/            # Auth-guarded workspace routes (no-store)
│       ├── layout.tsx          # Server-side session check + shell nav
│       ├── loading.tsx         # Streaming skeleton boundary
│       └── error.tsx           # Scoped recovery boundary
├── components/
│   ├── ui/                     # Token-backed primitives
│   └── features/               # Domain components
├── lib/
│   ├── auth.ts                 # Server-only session & RBAC helper
│   └── env.ts                  # Validated runtime config
└── DESIGN.md                   # Semantic design tokens & spacing rules
```

## 2. Security Headers in `next.config.ts`

```ts
import type { NextConfig } from "next";

const securityHeaders = [
  { key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains; preload" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "X-Frame-Options", value: "DENY" },
  {
    key: "Content-Security-Policy",
    value: "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'self'",
  },
];

const nextConfig: NextConfig = {
  async headers() {
    return [{ source: "/(.*)", headers: securityHeaders }];
  },
};

export default nextConfig;
```

## 3. Defense-in-Depth Auth Guard

- **Edge Middleware (`middleware.ts`)**: Fast redirect for unauthenticated requests to `/dashboard/:path*`.
- **Server Layout / Server Action / Route Handler**: Always call `requireSession()` and check tenant/role permissions directly against the verified session token before reading or mutating data.

## 4. Caching & Revalidation Matrix

| Data Type | Recommended Strategy | Notes |
| :--- | :--- | :--- |
| Public marketing / docs | Static / ISR (`revalidate: 3600`) | Safe for CDN edge caching |
| Catalog / shared reference | Tagged ISR (`next: { tags: ["catalog"] }`) | Invalidate via `revalidateTag()` |
| Authenticated user/tenant data | `cache: "no-store"` or per-request RSC | Never share across users |

## 5. `DESIGN.md` Token Contract

Keep a concise `DESIGN.md` at the frontend root defining:
- Semantic CSS variables (`--bg-surface`, `--fg-primary`, `--accent-primary`, `--border-subtle`)
- Typography scale and font families
- Breakpoints (`375px` mobile, `768px` tablet, `1440px` desktop)
- Interactive states (hover, active, disabled, `focus-visible` ring)
