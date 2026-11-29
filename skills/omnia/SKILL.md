---
name: omnia
description: Unified engineering hub combining Core Engineering Intelligence, Anti-AI High-Craft Design, App Security (OWASP 2025/50-point audit), Production Conversion & Compliance, Runtime Reliability, and 17 on-demand deep domain playbooks plus 29 portable bundled skills.
---

# Omnia -- Universal Engineering, Design & Security Hub

Omnia is a modular hub-and-spoke engineering standard. Core invariants stay active across every task; deep domain playbooks in [modules/](modules/) and specialist companion skills in [BUNDLED_SKILLS_INDEX.md](references/BUNDLED_SKILLS_INDEX.md) load strictly on demand so context stays sharp and unbloated.

---

## 1. Execution Protocol & Core Engineering Intelligence

Before writing or refactoring code in any domain:
1. **Skill & Spoke Check**: Load matching domain playbooks from Section 3 and companion skills (`craft-design`, `vibe-security`, `engineering-reliability`, `superpowers`, etc.) before touching code.
2. **Blast-Radius Trace**: Search all callers, DB migrations, webhooks, queues, mobile clients, and tests before modifying shared contracts or deleting code.
3. **Chesterton's Fence**: Understand *why* any odd guard, retry, or fallback exists (via git history/tests) before removing it.
4. **Architecture Judgment**: Default to a **Modular Monolith** with strict package boundaries; respect **PACELC** consistency vs latency tradeoffs; replace DB + broker dual-writes with a **Transactional Outbox**; use **Expand-Contract** + **Strangler Fig** for breaking transitions; keep feature flags **immutable** once retired (never repurpose old flag keys).
5. **Hygiene Invariants**: Verify every new dependency against its official registry (anti-slopsquatting); ban empty `catch` blocks; never write mock-the-world tests that stub out the layer under test.

---

## 2. Always-Active Four Core Pillars

### Pillar 1: Anti-AI High-Craft Web UI & Motion (`../craft-design/SKILL.md`)
- **Zero-Tolerance Bans**: 100% Unicode emoji ban across UI/copy/code; zero purple/indigo gradients, gradient text clips, floating pills, decorative `01/02/03` badges, nested card boxes, Inter-only monotony, or AI marketing fluff (microcopy <8 words).
- **Color, Layout & Ergonomics**: 60/30/10 tinted-neutral palette + 1 primary accent for primary CTAs only; 1:1 master-detail routing; settings consolidated into one notched gear trigger; `>=48x48dp` (`44x44pt`) touch targets in mobile thumb zone; `tabular-nums` for dynamic numbers; `CLS = 0` geometry-matched skeletons.
- **Motion Physics**: UI micro-interactions `<300ms` (`150–250ms`), `ease-out` (`cubic-bezier(0.16, 1, 0.3, 1)`), enter from `scale(0.93–0.95)` (never `scale(0)`), GPU-only `transform`/`opacity`, critically-damped springs, tactile press `scale(0.97)`, honor `prefers-reduced-motion`.
- **Deep Playbook**: Load [web-ui-motion.md](modules/web-ui-motion.md) for CSS `@layer`, containing blocks, container queries, WAAPI `commitStyles()` cleanup, `useGSAP()` StrictMode, `<dialog>` + Lenis, `inert`, and `aria-live`.

### Pillar 2: App Security, Auth & Privacy (`../vibe-security/SKILL.md`)
- **Critical 7 Non-Negotiables**: (1) Server-only secrets; (2) public/anon DB keys only on client; (3) RLS enabled on 100% of DB tables (zero `USING (true)`); (4) BOLA/IDOR ownership verified atomically on every read/write/delete; (5) server-enforced rate limits on auth & billable endpoints; (6) hard billing caps & alerts; (7) parameterized queries everywhere.
- **Hardening Invariants**: Verify auth inside the **Data Access Layer (DAL)** (never middleware alone); `httpOnly`/`secure`/`sameSite` cookies (Web) and Keychain/Tink (Mobile); strict Zod allowlists; SSRF DNS-resolved IP pinning + IMDSv2; timing-safe comparisons; SHA-pinned CI + `--ignore-scripts`.
- **Deep Playbook**: Load [app-security.md](modules/app-security.md) for OWASP Top 10:2025, API Top 10, MASVS v2, OAuth 2.1/PKCE/DPoP, atomic refresh rotation, prototype pollution/ReDoS/`CL.TE`, and DSAR erasure.

### Pillar 3: Production Conversion & Compliance (`modules/conversion-compliance.md`)
- **Conversion & Recovery**: Sticky mobile thumb-zone CTA, guest checkout / deferred auth, upfront total pricing, `Idempotency-Key` duplicate prevention, draft autosave, humanized errors, Stripe `invoice.payment_action_required` 3DS recovery & dunning.
- **Deliverability & CWV**: CrUX p75 (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`), BFcache preservation (no `unload`), SPF + >=1024-bit DKIM + DMARC `From:` alignment + DKIM-signed RFC 8058 `List-Unsubscribe-Post` + Apple Private Relay Email Sources.
- **Legal & Accessibility**: Zero fabricated stats/reviews; custom 404 & confirmation pages; Privacy/Terms/Refund pages; WCAG 2.2 AA / EAA / ADA Title II (`2.4.11`, `2.5.7`, `2.5.8`, `3.2.6`, `3.3.7`, `3.3.8`).

### Pillar 4: Runtime Reliability & Bug Defense (`../engineering-reliability/SKILL.md`)
- **Frontend & Browser**: `AbortController` + ref-stabilized race-safe search; functional state updates; batched DOM reads/writes; `100dvh`; `>=16px` mobile inputs; `overscroll-behavior: contain`; strict ISO 8601 dates with calendar rollover checks.
- **Money & Filesystems**: String-parsed integer cents (`MonetaryMath`, never `1.005 * 100`) & integer basis points; normalized `/` paths; Windows `EBUSY`/`EPERM`/`EACCES`/`ENOTEMPTY` backoff + jitter; reserved device filename sanitization (`CON`..`LPT9`).
- **Backend & Clocks**: Eager loading (no N+1); deadlock retry with jitter; re-entrant `SIGTERM`/`SIGINT` drain; **monotonic clocks** for durations/timeouts (never wall clocks).

---

## 3. On-Demand 17-Domain Playbook Routing

Load the relevant spoke module before writing domain-specific code:

| Domain Playbook | Load When Working On |
| :--- | :--- |
| [engineering-intelligence.md](modules/engineering-intelligence.md) | Architecture boundaries, PACELC, outbox, migrations, flags, code review, dependencies |
| [web-ui-motion.md](modules/web-ui-motion.md) | CSS `@layer`, container queries, `<dialog>` + Lenis, GSAP/WAAPI, View Transitions, focus/ARIA |
| [app-security.md](modules/app-security.md) | OWASP 2025, DAL auth, JWT/OAuth 2.1/PKCE, SSRF/DNS rebinding, supply chain, DSAR |
| [conversion-compliance.md](modules/conversion-compliance.md) | Stripe 3DS/dunning, CWV p75, BFcache, SPF/DKIM/DMARC/RFC 8058, WCAG 2.2 AA, legal |
| [runtime-reliability.md](modules/runtime-reliability.md) | Node/Python/Go/Rust async, Safari ITP, IDB, SSE/WS, monotonic clocks, circuit breakers |
| [systems-concurrency.md](modules/systems-concurrency.md) | Transactional Outbox, Idempotency Keys, full-jitter retries/budgets, fencing tokens, sagas |
| [databases-sql.md](modules/databases-sql.md) | Postgres `lock_timeout`/`CONCURRENTLY`, PgBouncer, write skew, SQLite WAL, UUIDv7, Redis |
| [cloud-devops-cicd.md](modules/cloud-devops-cicd.md) | Non-root Docker/PID 1, K8s `/livez`/`/readyz`/CFS/`preStop`, SHA-pinned Actions/OIDC, Terraform |
| [ai-ml-agents.md](modules/ai-ml-agents.md) | OWASP LLM 2025, Workflows vs Agents, Hybrid RRF + pre-retrieval RBAC, caching, ML leakage |
| [mobile-desktop.md](modules/mobile-desktop.md) | iOS Keychain/PrivacyInfo, Android `SavedStateHandle`/Tink/R8/`assetlinks`, Electron/Tauri |
| [testing-sre-observability.md](modules/testing-sre-observability.md) | OTel cardinality, redacted wide logs, `traceparent`, SRE burn-rate SLOs, Testcontainers, Playwright |
| [performance-caching.md](modules/performance-caching.md) | Tenant-scoped `singleflight`, XFetch, cache poisoning/`Vary`, BREACH, bundles, `scheduler.yield()` |
| [accessibility-i18n-architecture.md](modules/accessibility-i18n-architecture.md) | WCAG 2.2, CJK IME Enter, ICU, `Intl.Segmenter`, Turkish casing, RTL/BiDi, Parse-Don't-Validate |
| [cli-sdk-tooling.md](modules/cli-sdk-tooling.md) | `clig.dev` stdout/stderr/TTY/`NO_COLOR`/`SIGINT`, secrets, `package.json` `exports`, dual-package |
| [data-streaming-pipelines.md](modules/data-streaming-pipelines.md) | Kafka idempotence/`read_committed`, sink `MERGE`, rebalances, DLQ/ordering, Schema Registry, watermarks |
| [graphics-webgl-realtime.md](modules/graphics-webgl-realtime.md) | Fixed timestep + clamped `dt` + `alpha`, Three.js `.dispose()`, `InstancedMesh`, DPR, `webglcontextlost` |
| [financial-ledgers.md](modules/financial-ledgers.md) | Double-entry invariants, immutable `posted`, two-phase balances, omnibus locks, reconciliation |

---

## 4. Companion Skills & Reference Catalogs

- **Core Companion Skills**: [craft-design](../craft-design/SKILL.md), [vibe-security](../vibe-security/SKILL.md), [engineering-reliability](../engineering-reliability/SKILL.md), [react-best-practices](../react-best-practices/SKILL.md), [ui-ux-pro-max](../ui-ux-pro-max/SKILL.md), [fullstack](../fullstack/SKILL.md).
- **Portable Bundled Skills (29)**: Read [BUNDLED_SKILLS_INDEX.md](references/BUNDLED_SKILLS_INDEX.md) for all bundled skills (`superpowers`, `copywriting`, `seo-audit`, `humanizer`, `hyperframes`, `herk-edit-kit`, `remotion-best-practices`, `caveman`, etc.).
- **Optional Antigravity Plugin Catalog**: Read [ANTIGRAVITY_PLUGIN_SKILLS.md](references/ANTIGRAVITY_PLUGIN_SKILLS.md) when running inside Google Antigravity with local plugins enabled.

---

## 5. Universal Pre-Completion Gate

Before claiming any task complete:
1. Run real automated tests against actual code paths and boundary cases (not just mocks or single happy-path checks).
2. Verify zero Unicode emojis, zero client secrets, zero missing ownership/auth checks, and zero platform/runtime traps.
3. Cross-check the Pre-Merge Audit Gate in every loaded domain module.
