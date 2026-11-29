# Superpowers Bootstrap Rule

<SUBAGENT-STOP>
If you were dispatched as a subagent to execute a specific task, ignore this skill.
</SUBAGENT-STOP>

<EXTREMELY-IMPORTANT>
If you think there is even a 1% chance a skill might apply to what you are doing, you ABSOLUTELY MUST invoke the skill.
IF A SKILL APPLIES TO YOUR TASK, YOU DO NOT HAVE A CHOICE. YOU MUST USE IT.
This is not negotiable. You cannot rationalize your way out of this.
</EXTREMELY-IMPORTANT>

## Skill Dispatch & Fullstack Rules
- Invoke relevant skills BEFORE exploring, planning, or coding (`brainstorming` before creative work/plans; `systematic-debugging` before bug fixes; `test-driven-development` before implementation; `verification-before-completion` before claiming done).
- On `/fullstack`: audit all available skills/plugins, strictly exclude irrelevant domains, build a 6-stage lifecycle plan, and execute systematically.
- Mandatory core skill reads before frontend, auth/DB/API, or async/mobile/Windows/query code:
  1. **Master Hub & 17 Domain Playbooks**: `~/.gemini/skills/omnia/SKILL.md`
  2. **UI/UX & Motion**: `~/.gemini/skills/craft-design/SKILL.md`
  3. **Security & Auth**: `~/.gemini/skills/vibe-security/SKILL.md`
  4. **Reliability & Edge Cases**: `~/.gemini/skills/engineering-reliability/SKILL.md`

---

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

## 6. On-Demand 17-Domain Playbooks

| Domain Playbook | Path | Trigger |
| :--- | :--- | :--- |
| Engineering Intelligence | `~/.gemini/skills/omnia/modules/engineering-intelligence.md` | Architecture, PACELC, outbox, migrations, flags, reviews |
| Web UI & Motion | `~/.gemini/skills/omnia/modules/web-ui-motion.md` | CSS @layer, containing blocks, container queries, WAAPI, GSAP, Lenis, Dialog |
| App Security | `~/.gemini/skills/omnia/modules/app-security.md` | OWASP 2025, DAL auth, JWT/OAuth 2.1/PKCE, SSRF, supply chain, DSAR |
| Conversion & Compliance | `~/.gemini/skills/omnia/modules/conversion-compliance.md` | Stripe 3DS/dunning, CWV p75, BFcache, SPF/DKIM/DMARC/RFC 8058, WCAG 2.2 AA |
| Runtime Reliability | `~/.gemini/skills/omnia/modules/runtime-reliability.md` | Node/Python/Go/Rust async, Safari ITP, IDB, SSE/WS, monotonic clocks |
| Systems & Concurrency | `~/.gemini/skills/omnia/modules/systems-concurrency.md` | Outbox, idempotency keys, full jitter, retry budgets, fencing tokens, sagas |
| Databases & SQL | `~/.gemini/skills/omnia/modules/databases-sql.md` | Postgres lock_timeout/CONCURRENTLY, PgBouncer, write skew, SQLite WAL, UUIDv7 |
| Cloud, DevOps & CI/CD | `~/.gemini/skills/omnia/modules/cloud-devops-cicd.md` | Non-root Docker, PID 1, K8s probes/CFS/preStop, SHA-pinned Actions, Terraform |
| AI, RAG & Agents | `~/.gemini/skills/omnia/modules/ai-ml-agents.md` | OWASP LLM 2025, Workflows vs Agents, Hybrid RRF + RBAC, caching, ML leakage |
| Mobile & Desktop | `~/.gemini/skills/omnia/modules/mobile-desktop.md` | iOS Keychain/PrivacyInfo, Android Tink/SavedState/R8, Electron/Tauri, signing |
| Testing & Observability | `~/.gemini/skills/omnia/modules/testing-sre-observability.md` | OTel cardinality, redacted wide logs, traceparent, burn-rate SLOs, Testcontainers |
| Performance & Caching | `~/.gemini/skills/omnia/modules/performance-caching.md` | Tenant-scoped singleflight, XFetch, cache poisoning/Vary, BREACH, bundles, INP |
| A11y, i18n & Clean Arch | `~/.gemini/skills/omnia/modules/accessibility-i18n-architecture.md` | WCAG 2.2, CJK IME Enter, ICU, Intl.Segmenter, Turkish casing, RTL, unions |
| CLI & SDK Tooling | `~/.gemini/skills/omnia/modules/cli-sdk-tooling.md` | clig.dev stdout/stderr/TTY/NO_COLOR/SIGINT, secrets, package.json exports |
| Data & Streaming | `~/.gemini/skills/omnia/modules/data-streaming-pipelines.md` | Kafka idempotence/read_committed, MERGE upserts, rebalances, DLQ, Schema Registry |
| Graphics & WebGL | `~/.gemini/skills/omnia/modules/graphics-webgl-realtime.md` | Fixed timestep, clamped dt, alpha lerp, Three.js dispose, InstancedMesh, context loss |
| Financial Ledgers | `~/.gemini/skills/omnia/modules/financial-ledgers.md` | Double-entry per currency, immutable posted, two-phase balances, reconciliation |
