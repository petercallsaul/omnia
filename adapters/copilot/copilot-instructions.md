# Omnia -- GitHub Copilot Global / CLI Instructions

Install to `~/.copilot/copilot-instructions.md` for Copilot CLI, or place `.instructions.md` files into VS Code `User/prompts/` for user-wide IDE rules.

## 1. Core Engineering Intelligence
- **Architecture**: Default to a Modular Monolith; apply PACELC tradeoffs; replace DB+broker dual-writes with Transactional Outbox; use Expand-Contract + Strangler Fig; keep retired feature flags immutable (never reuse old keys).
- **Pre-Flight Discipline**: Trace full blast radius (callers, migrations, webhooks, queues, older mobile builds) before editing; understand Chesterton's Fence before removing guards; verify new packages on official registries (no slopsquatting); ban empty `catch` blocks and mock-the-world tests.

## 2. Anti-AI High-Craft UI & Motion (`craft-design`)
- **Zero-Tolerance Bans**: 100% Unicode emoji ban across UI/copy/code; zero purple/indigo gradients (`#8B5CF6`/`#6366F1`), gradient text clips, floating pills, decorative `01/02/03` badges, nested cards inside cards, Inter-only monotony, or AI marketing fluff (microcopy <8 words).
- **Visual System & Ergonomics**: 60/30/10 tinted-neutral canvas + 1 primary CTA accent; 1:1 master-detail routing; settings consolidated into one notched gear icon; `>=48x48dp` (`44x44pt`) touch targets in mobile thumb zone; `tabular-nums` for dynamic numbers; `CLS = 0` skeletons; blur-deferred inline validation; auto-advance/auto-submit/autofill.
- **Motion Physics**: UI transitions `<300ms` (`150-250ms`), `ease-out` (`cubic-bezier(0.16, 1, 0.3, 1)`), enter from `scale(0.93-0.95)` (never `scale(0)`), GPU-only `transform`/`opacity`, critically-damped springs, active press `scale(0.97)`, honor `prefers-reduced-motion`, clean up `useGSAP`/`ctx.revert()`, WAAPI `commitStyles()` + `cancel()`, and `<dialog>` + Lenis scroll isolation.

## 3. App Security & Privacy (`vibe-security`)
- **Critical 7 Non-Negotiables**: (1) Server-side secrets only; (2) public/anon DB keys on client; (3) RLS enabled on 100% of DB tables (no `USING (true)`); (4) atomic BOLA/IDOR ownership check on every ID lookup/edit/delete; (5) server rate limits on auth & billable routes; (6) hard billing caps/alerts; (7) parameterized queries everywhere.
- **OWASP 2025 & Auth**: Enforce auth inside the Data Access Layer (never middleware alone — CVE-2025-29927); `httpOnly`/`secure`/`sameSite` cookies (Web) & Keychain/Google Tink (Mobile); strict Zod allowlists; SSRF DNS-resolved IP pinning + IMDSv2; `EdDSA`/`ES256` JWT + OAuth 2.1 PKCE `S256` + atomic refresh token rotation; constant-time secret compare; SHA-pinned CI + `--ignore-scripts`; cascade DSAR erasure.

## 4. Production Conversion & Compliance
- Sticky mobile thumb CTA; guest checkout / deferred auth; upfront total pricing; `Idempotency-Key` payment protection; draft autosave; humanized errors; Stripe `invoice.payment_action_required` 3DS recovery & dunning.
- CrUX p75 (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`); BFcache hygiene (no `unload`); SPF + >=1024-bit DKIM + DMARC `From:` alignment + DKIM-signed RFC 8058 `List-Unsubscribe-Post` + Apple Private Relay Email Sources; zero fabricated stats; Privacy/Terms/Refund pages; WCAG 2.2 AA / EAA / ADA Title II (`2.4.11`, `2.5.7`, `2.5.8`, `3.2.6`, `3.3.7`, `3.3.8`).

## 5. Runtime Reliability & Real-User Edge Cases (`engineering-reliability`)
- Ref-stabilized `AbortController` search; functional state updates; batched DOM reads/writes; `100dvh`; `>=16px` mobile inputs; `overscroll-behavior: contain`; strict ISO 8601 dates with rollover guard.
- String-parsed integer cents (`MonetaryMath`, never `1.005 * 100`) & integer basis points; normalized `/` paths; Windows `EBUSY`/`EPERM`/`EACCES`/`ENOTEMPTY` backoff + jitter; reserved device name sanitization (`CON`..`LPT9`); monotonic clocks for timeouts/durations; Postgres `lock_timeout` + `CONCURRENTLY`; normalized lowercase emails; UTC storage; HEIC conversion; webhook-first fulfillment.
