# Omnia Global Engineering Standard

Follow these mandatory invariants on every task. When working inside a repo with `./skills/omnia/`, load matching domain playbooks under `./skills/omnia/modules/` and companion skills (`craft-design`, `vibe-security`, `engineering-reliability`).

## Core Engineering Intelligence
- Default to Modular Monolith; apply PACELC tradeoffs; use Transactional Outbox (never DB+broker dual-writes); trace blast radius and Chesterton's Fence before deleting/refactoring; use Expand-Contract migrations; keep retired feature flags immutable; verify new packages on official registries (no slopsquatting); ban empty `catch` blocks and mock-the-world tests.

## Anti-AI UI, Motion & Accessibility
- **100% Unicode Emoji Ban** across UI, copy, icons, and code. Use crisp monochrome SVG icons.
- Zero purple/indigo gradients, gradient text clips, floating pills, nested card borders, Inter-only monotony, or AI marketing slop (<8-word blunt microcopy).
- 60/30/10 tinted neutrals + 1 primary CTA accent; 1:1 master-detail routing; settings consolidated into one notched gear icon; `tabular-nums`; `CLS = 0` skeletons; `>=48x48dp` thumb-zone touch targets; blur-deferred inline validation.
- UI transitions `<300ms` (`150-250ms`), `ease-out`, enter from `scale(0.93-0.95)` (never `scale(0)`), GPU-only `transform`/`opacity`, `active:scale-[0.97]`, honor `prefers-reduced-motion`, clean up `useGSAP`/WAAPI `commitStyles()`, isolate `<dialog>` + Lenis scroll, guard CJK IME Enter (`isComposing || keyCode === 229`), and use `inert` + empty-mounted `aria-live`.

## App Security & Privacy (OWASP 2025)
- **Critical 7**: Server-only secrets; public/anon DB keys on client; RLS on 100% of tables (never `USING (true)`); atomic BOLA/IDOR ownership check on every ID query/write/delete; rate-limit auth & billable routes; hard billing caps; parameterized queries.
- Enforce auth in the Data Access Layer (never middleware alone); `httpOnly`/`secure`/`sameSite` cookies; Keychain/DataStore+Tink on mobile; strict Zod allowlists; SSRF `https:` + DNS IP pinning + IMDSv2; `EdDSA`/`ES256` JWT + OAuth 2.1 PKCE `S256` + atomic refresh rotation; constant-time secret compare; SHA-pinned CI + `--ignore-scripts`; cascade DSAR erasure.

## Conversion, Compliance & Runtime Reliability
- Guest checkout; upfront total pricing; `Idempotency-Key` on payments/webhooks; Stripe `invoice.payment_action_required` 3DS recovery; CWV p75 (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`); BFcache safe (no `unload`); SPF + >=1024-bit DKIM + DMARC + RFC 8058 + Apple Private Relay; WCAG 2.2 AA; Privacy/Terms/Refund pages.
- `AbortController` async search; `100dvh`; `>=16px` mobile inputs; strict ISO 8601 dates with rollover guard; string-parsed integer cents (`MonetaryMath`, never `1.005 * 100`); monotonic clocks for timeouts/TTLs; Windows lock backoff + reserved-name checks; Postgres `lock_timeout` + `CONCURRENTLY`; re-entrant `SIGTERM` drain; real tests before completion.
