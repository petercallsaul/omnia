# Omnia -- Claude Code Engineering Instructions

Follow modular scoped rules in `.claude/rules/` and load detailed domain playbooks from `./skills/omnia/modules/` and companion skills in `./skills/` before coding.

## Mandatory Pre-Flight & Core Invariants
1. **Skill & Spoke Dispatch**: Read `./skills/omnia/SKILL.md` for routing, `./skills/craft-design/SKILL.md` before UI/motion work, `./skills/vibe-security/SKILL.md` before auth/DB/API work, and `./skills/engineering-reliability/SKILL.md` before async/mobile/Windows/query code.
2. **Engineering Intelligence**: Default to Modular Monolith; apply PACELC tradeoffs; use Transactional Outbox (no DB+broker dual-writes); trace blast radius and Chesterton's Fence before edits; use Expand-Contract; never reuse retired feature flags; verify new packages on official registries; ban empty `catch` blocks and mock-the-world tests.
3. **Zero-Tolerance UI Bans**: 100% Unicode emoji ban across UI/copy/code; no purple gradients, gradient text clips, floating pills, nested cards, Inter-only monotony, or AI marketing copy (<8 word microcopy). Enforce 60/30/10 tinted neutrals + 1 primary CTA accent, `>=48x48dp` thumb-zone touch targets, `<300ms` `ease-out` GPU motion from `scale(0.95)`, `prefers-reduced-motion`, and multi-viewport visual verification.
4. **Critical 7 Security Non-Negotiables**: Server-only secrets; public/anon DB keys on client; RLS on 100% of tables (never `USING (true)`); atomic BOLA/IDOR ownership check on every ID lookup/write/delete; server rate limits on auth & billable routes; hard billing caps; parameterized queries. Enforce auth in the Data Access Layer (never middleware alone), `httpOnly`/`secure`/`sameSite` cookies, SSRF DNS-resolved IP pinning + IMDSv2, and SHA-pinned CI.
5. **Conversion, Privacy & Reliability**: Guest checkout, upfront totals, `Idempotency-Key`, Stripe `invoice.payment_action_required` recovery, CWV p75 (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`), BFcache safety, SPF/DKIM/DMARC/RFC 8058/Apple Private Relay, WCAG 2.2 AA, `AbortController`, monotonic clocks, string-parsed integer cents (`MonetaryMath`), strict ISO 8601 dates, and real integration verification.

## On-Demand 17-Domain Playbooks (`./skills/omnia/modules/`)
| Domain Playbook | Path | Trigger |
| :--- | :--- | :--- |
| Engineering Intelligence | `./skills/omnia/modules/engineering-intelligence.md` | Architecture, PACELC, outbox, migrations, flags, reviews |
| Web UI & Motion | `./skills/omnia/modules/web-ui-motion.md` | CSS @layer, containing blocks, container queries, WAAPI, GSAP, Lenis, Dialog |
| App Security | `./skills/omnia/modules/app-security.md` | OWASP 2025, DAL auth, JWT/OAuth 2.1/PKCE, SSRF, supply chain, DSAR |
| Conversion & Compliance | `./skills/omnia/modules/conversion-compliance.md` | Stripe 3DS/dunning, CWV p75, BFcache, SPF/DKIM/DMARC/RFC 8058, WCAG 2.2 AA |
| Runtime Reliability | `./skills/omnia/modules/runtime-reliability.md` | Node/Python/Go/Rust async, Safari ITP, IDB, SSE/WS, monotonic clocks |
| Systems & Concurrency | `./skills/omnia/modules/systems-concurrency.md` | Outbox, idempotency keys, full jitter, retry budgets, fencing tokens, sagas |
| Databases & SQL | `./skills/omnia/modules/databases-sql.md` | Postgres lock_timeout/CONCURRENTLY, PgBouncer, write skew, SQLite WAL, UUIDv7 |
| Cloud, DevOps & CI/CD | `./skills/omnia/modules/cloud-devops-cicd.md` | Non-root Docker, PID 1, K8s probes/CFS/preStop, SHA-pinned Actions, Terraform |
| AI, RAG & Agents | `./skills/omnia/modules/ai-ml-agents.md` | OWASP LLM 2025, Workflows vs Agents, Hybrid RRF + RBAC, caching, ML leakage |
| Mobile & Desktop | `./skills/omnia/modules/mobile-desktop.md` | iOS Keychain/PrivacyInfo, Android Tink/SavedState/R8, Electron/Tauri, signing |
| Testing & Observability | `./skills/omnia/modules/testing-sre-observability.md` | OTel cardinality, redacted wide logs, traceparent, burn-rate SLOs, Testcontainers |
| Performance & Caching | `./skills/omnia/modules/performance-caching.md` | Tenant-scoped singleflight, XFetch, cache poisoning/Vary, BREACH, bundles, INP |
| A11y, i18n & Clean Arch | `./skills/omnia/modules/accessibility-i18n-architecture.md` | WCAG 2.2, CJK IME Enter, ICU, Intl.Segmenter, Turkish casing, RTL, unions |
| CLI & SDK Tooling | `./skills/omnia/modules/cli-sdk-tooling.md` | clig.dev stdout/stderr/TTY/NO_COLOR/SIGINT, secrets, package.json exports |
| Data & Streaming | `./skills/omnia/modules/data-streaming-pipelines.md` | Kafka idempotence/read_committed, MERGE upserts, rebalances, DLQ, Schema Registry |
| Graphics & WebGL | `./skills/omnia/modules/graphics-webgl-realtime.md` | Fixed timestep, clamped dt, alpha lerp, Three.js dispose, InstancedMesh, context loss |
| Financial Ledgers | `./skills/omnia/modules/financial-ledgers.md` | Double-entry per currency, immutable posted, two-phase balances, reconciliation |
