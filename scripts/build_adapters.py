#!/usr/bin/env python3
"""Deterministic Cross-AI Adapter Generator for Omnia.

Generates root and scoped rules for Antigravity, Gemini CLI, Claude Code,
OpenAI Codex, Cursor, Windsurf, Devin, and GitHub Copilot while enforcing
hard platform character/byte/line caps and zero-emoji hygiene.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

EMOJI_RE = re.compile(
    r"[\U0001F000-\U0001FAFF\U00002300-\U000023FF\U00002600-\U000027BF\U00002B00-\U00002BFF\U0000FE0F\U0000200D\U000020E3]"
)
SENSITIVE_RE = re.compile(r"C:[/\\]+Users[/\\]+(?!<YOU>|you\b)|gmail\.com|sk-ant-[A-Za-z0-9_-]{16,}|sk-proj-[A-Za-z0-9_-]{16,}", re.IGNORECASE)

SPOKE_TABLE = """| Domain Playbook | Path | Trigger |
| :--- | :--- | :--- |
| Engineering Intelligence | `{base}/engineering-intelligence.md` | Architecture, PACELC, outbox, migrations, flags, reviews |
| Web UI & Motion | `{base}/web-ui-motion.md` | CSS @layer, containing blocks, container queries, WAAPI, GSAP, Lenis, Dialog |
| App Security | `{base}/app-security.md` | OWASP 2025, DAL auth, JWT/OAuth 2.1/PKCE, SSRF, supply chain, DSAR |
| Conversion & Compliance | `{base}/conversion-compliance.md` | Stripe 3DS/dunning, CWV p75, BFcache, SPF/DKIM/DMARC/RFC 8058, WCAG 2.2 AA |
| Runtime Reliability | `{base}/runtime-reliability.md` | Node/Python/Go/Rust async, Safari ITP, IDB, SSE/WS, monotonic clocks |
| Systems & Concurrency | `{base}/systems-concurrency.md` | Outbox, idempotency keys, full jitter, retry budgets, fencing tokens, sagas |
| Databases & SQL | `{base}/databases-sql.md` | Postgres lock_timeout/CONCURRENTLY, PgBouncer, write skew, SQLite WAL, UUIDv7 |
| Cloud, DevOps & CI/CD | `{base}/cloud-devops-cicd.md` | Non-root Docker, PID 1, K8s probes/CFS/preStop, SHA-pinned Actions, Terraform |
| AI, RAG & Agents | `{base}/ai-ml-agents.md` | OWASP LLM 2025, Workflows vs Agents, Hybrid RRF + RBAC, caching, ML leakage |
| Mobile & Desktop | `{base}/mobile-desktop.md` | iOS Keychain/PrivacyInfo, Android Tink/SavedState/R8, Electron/Tauri, signing |
| Testing & Observability | `{base}/testing-sre-observability.md` | OTel cardinality, redacted wide logs, traceparent, burn-rate SLOs, Testcontainers |
| Performance & Caching | `{base}/performance-caching.md` | Tenant-scoped singleflight, XFetch, cache poisoning/Vary, BREACH, bundles, INP |
| A11y, i18n & Clean Arch | `{base}/accessibility-i18n-architecture.md` | WCAG 2.2, CJK IME Enter, ICU, Intl.Segmenter, Turkish casing, RTL, unions |
| CLI & SDK Tooling | `{base}/cli-sdk-tooling.md` | clig.dev stdout/stderr/TTY/NO_COLOR/SIGINT, secrets, package.json exports |
| Data & Streaming | `{base}/data-streaming-pipelines.md` | Kafka idempotence/read_committed, MERGE upserts, rebalances, DLQ, Schema Registry |
| Graphics & WebGL | `{base}/graphics-webgl-realtime.md` | Fixed timestep, clamped dt, alpha lerp, Three.js dispose, InstancedMesh, context loss |
| Financial Ledgers | `{base}/financial-ledgers.md` | Double-entry per currency, immutable posted, two-phase balances, reconciliation |"""

CORE_PRINCIPLES_COMPACT = """## 1. Core Engineering Intelligence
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
- String-parsed integer cents (`MonetaryMath`, never `1.005 * 100`) & integer basis points; normalized `/` paths; Windows `EBUSY`/`EPERM`/`EACCES`/`ENOTEMPTY` backoff + jitter; reserved device name sanitization (`CON`..`LPT9`); monotonic clocks for timeouts/durations; Postgres `lock_timeout` + `CONCURRENTLY`; normalized lowercase emails; UTC storage; HEIC conversion; webhook-first fulfillment."""

SUPERPOWERS_PREAMBLE = """# Superpowers Bootstrap Rule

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
  1. **Master Hub & 17 Domain Playbooks**: `{skills_prefix}/omnia/SKILL.md`
  2. **UI/UX & Motion**: `{skills_prefix}/craft-design/SKILL.md`
  3. **Security & Auth**: `{skills_prefix}/vibe-security/SKILL.md`
  4. **Reliability & Edge Cases**: `{skills_prefix}/engineering-reliability/SKILL.md`"""

FRONTEND_SCOPED_BODY = """# Omnia Frontend, UI, Motion & Accessibility Rules

1. **Zero-Tolerance Visual Bans**: 100% Unicode emoji ban in UI/copy/SVG fallbacks; zero purple/indigo gradients (`#8B5CF6`/`#6366F1`), gradient text clips, floating pills, nested bordered card boxes, Inter-only monotony, or AI marketing fluff (microcopy <8 words).
2. **Color & Layout**: 60% tinted neutral canvas, 30% secondary structural surface, 10% single primary accent strictly for CTAs/focus. Consolidate settings into one notched gear icon; route overview cards 1:1 to dedicated scrollable views; `tabular-nums` for changing values; `CLS = 0` geometry-matched skeletons.
3. **Ergonomics, Forms & CWV**: `>=48x48dp` (`44x44pt`) touch targets; thumb-zone primary CTAs; `100dvh`; `>=16px` mobile input font; blur-deferred validation with live error clearing; auto-advance/auto-submit OTP; `scheduler.yield()` for `INP <= 200ms`; zero `unload` listeners (preserve BFcache).
4. **Motion & CSS**: Micro-interactions `<300ms` (`150-250ms`), `ease-out`, enter from `scale(0.93-0.95)` (never `scale(0)`), GPU-only `transform`/`opacity`, `active:scale-[0.97]`. Keep `position: fixed` outside transformed/filtered ancestors. Clean up `useGSAP`/`ctx.revert()`, WAAPI `commitStyles()` + `cancel()`, and `<dialog>` + Lenis scroll isolation (`data-lenis-prevent`, `overscroll-behavior: contain`).
5. **Accessibility & i18n**: Honor `prefers-reduced-motion: reduce`; use `inert` on background when modals open; mount `aria-live` empty before updating; guard CJK IME Enter (`e.nativeEvent.isComposing || e.keyCode === 229`); use `Intl.Segmenter`, ICU MessageFormat, CSS logical properties (`ms-*`/`me-*`/`start-*`), and `<bdi>`.
6. **Deep References**: Load `skills/craft-design/SKILL.md`, `skills/omnia/modules/web-ui-motion.md`, `skills/omnia/modules/accessibility-i18n-architecture.md`, and `skills/omnia/modules/conversion-compliance.md`."""

BACKEND_SCOPED_BODY = """# Omnia Backend, Security, Reliability & Data Rules

1. **Critical 7 Security Non-Negotiables**: Server-only secrets; public/anon DB keys on client; RLS enabled on 100% of tables (never `USING (true)`); atomic BOLA/IDOR ownership check on every ID query/write/delete; server rate limits on auth & billable routes; hard billing caps; parameterized queries everywhere.
2. **Defense-in-Depth Auth & SSRF**: Enforce auth inside the Data Access Layer (never middleware alone); `httpOnly`/`secure`/`sameSite` cookies; strict Zod `.strict()` allowlists; SSRF `https:` + DNS-resolved non-private IP pinning + IMDSv2; `EdDSA`/`ES256` JWT; OAuth 2.1 PKCE `S256`; atomic refresh token rotation with reuse revocation; constant-time HMAC compare.
3. **Reliability & Concurrency**: Use `AbortController`, re-entrant `SIGTERM`/`SIGINT` drains, monotonic clocks (`performance.now()`, `hrtime.bigint()`, `time.monotonic()`) for timeouts/TTLs, full-jitter retries with retry budgets, Transactional Outbox (no DB+broker dual-writes), and idempotency keys on mutations/webhooks (`.returning()` + ACID/state-machine).
4. **Precision Money, Dates & Databases**: String-parsed integer cents (`MonetaryMath`, never `1.005 * 100`) & integer basis points; strict ISO 8601 regex with calendar rollover check; Postgres `SET LOCAL lock_timeout = '2s'`, `CREATE INDEX CONCURRENTLY` + `indisvalid`, `UUIDv7`, keyset pagination, SQLite `WAL` + `BEGIN IMMEDIATE`.
5. **Deep References**: Load `skills/vibe-security/SKILL.md`, `skills/engineering-reliability/SKILL.md`, `skills/omnia/modules/app-security.md`, `skills/omnia/modules/runtime-reliability.md`, `skills/omnia/modules/systems-concurrency.md`, and `skills/omnia/modules/databases-sql.md`."""

DATA_AI_SCOPED_BODY = """# Omnia Data, Streaming, Financial Ledgers & AI Rules

1. **AI & RAG (OWASP LLM:2025)**: Prefer deterministic workflows over open-ended agents; enforce tenant/ACL RBAC inside retrieval queries *before* `LIMIT` (Hybrid BM25 + Dense + RRF `k=60` + cross-encoder rerank); validate tool args strictly via Pydantic/Zod; keep auth context server-injected; require HITL confirmation for destructive actions; bound agent loops; put static system/tool prefix first for KV cache hits; pin immutable model IDs; prevent ML train/eval leakage.
2. **Streaming Pipelines**: Enable `enable.idempotence=true` + `acks=all` + `isolation.level=read_committed`; use idempotent `MERGE`/`ON CONFLICT` sinks with monotonic sequence guards; `CooperativeStickyAssignor` + bounded `max.poll.records`; route poison pills to DLQ while preserving per-key ordering; follow Schema Registry transitive compatibility deploy order; use Event Time watermarks + late-data side outputs.
3. **Financial Ledgers**: Append-only double-entry journal (`sum(debits) == sum(credits)` per currency); immutable `posted` lines (undo via reversing transaction only); two-phase `pending -> posted/archived`; selective user-row `FOR UPDATE` sorted by `account_id` (avoid hot omnibus row locks); daily timezone-aligned reconciliation + clearing-account zeroing.
4. **Deep References**: Load `skills/omnia/modules/ai-ml-agents.md`, `skills/omnia/modules/data-streaming-pipelines.md`, and `skills/omnia/modules/financial-ledgers.md`."""

MOBILE_DESKTOP_SCOPED_BODY = """# Omnia Mobile Native & Desktop Rules

1. **iOS**: Reconcile Keychain across app uninstall via `UserDefaults` sentinel on launch; maintain `PrivacyInfo.xcprivacy` for all Required Reason APIs + third-party SDKs; isolate UI updates on `@MainActor` with `[weak self]` and `Task.isCancelled`.
2. **Android**: Preserve transient UI state across process death via `SavedStateHandle`; use Jetpack DataStore + Google Tink AEAD (replacing deprecated `EncryptedSharedPreferences`); test release R8 minified builds (`@Keep` / codegen serialization); put Play App Signing SHA-256 (not upload key) in `assetlinks.json`.
3. **Electron & Tauri**: Enforce `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, `webSecurity: true`, `webviewTag: false`, `https:`-only `shell.openExternal`, and validated `senderFrame`; scope Tauri v2 capabilities narrowly per window; sign/notarize releases; guard Windows `MAX_PATH` and reserved filenames (`CON`..`LPT9`).
4. **Deep Reference**: Load `skills/omnia/modules/mobile-desktop.md`."""


def write_clean(path: Path, content: str) -> None:
    if EMOJI_RE.search(content):
        raise ValueError(f"Emoji detected in generated adapter {path}")
    if SENSITIVE_RE.search(content):
        raise ValueError(f"Sensitive leak detected in generated adapter {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = content.rstrip() + "\n"
    path.write_text(normalized, encoding="utf-8", newline="\n")


def main() -> None:
    # 1. Antigravity root GEMINI.md (<= 20,000 bytes; hard cap 24,000)
    gemini_antigravity = "\n\n".join([
        SUPERPOWERS_PREAMBLE.format(skills_prefix="./skills"),
        "---",
        CORE_PRINCIPLES_COMPACT,
        "## 6. On-Demand 17-Domain Playbooks\n\n" + SPOKE_TABLE.format(base="./skills/omnia/modules"),
    ])
    write_clean(REPO_ROOT / "GEMINI.md", gemini_antigravity)

    # 2. Standalone Gemini CLI adapter (<= 20,000 bytes)
    gemini_cli = "\n\n".join([
        SUPERPOWERS_PREAMBLE.format(skills_prefix="~/.gemini/skills"),
        "---",
        CORE_PRINCIPLES_COMPACT,
        "## 6. On-Demand 17-Domain Playbooks\n\n" + SPOKE_TABLE.format(base="~/.gemini/skills/omnia/modules"),
    ])
    write_clean(REPO_ROOT / "adapters" / "gemini-cli" / "GEMINI.md", gemini_cli)

    # 3. Antigravity workspace scoped rules (.agents/rules/*.md)
    write_clean(
        REPO_ROOT / ".agents" / "rules" / "omnia-core.md",
        "---\ntrigger: always_on\ndescription: Omnia core engineering, security, conversion, and reliability invariants.\n---\n\n"
        + CORE_PRINCIPLES_COMPACT
        + "\n\n## On-Demand Playbooks\n\n"
        + SPOKE_TABLE.format(base="./skills/omnia/modules"),
    )
    write_clean(
        REPO_ROOT / ".agents" / "rules" / "omnia-frontend.md",
        '---\ntrigger: glob\nglobs: ["**/*.tsx", "**/*.jsx", "**/*.css", "**/*.html", "**/*.vue", "**/*.svelte"]\ndescription: Omnia Anti-AI UI, motion physics, CWV, and accessibility rules.\n---\n\n'
        + FRONTEND_SCOPED_BODY,
    )
    write_clean(
        REPO_ROOT / ".agents" / "rules" / "omnia-backend-security.md",
        '---\ntrigger: glob\nglobs: ["**/*.ts", "**/*.js", "**/*.mjs", "**/*.cjs", "**/*.py", "**/*.go", "**/*.rs", "**/*.sql", "**/api/**"]\ndescription: Omnia backend security, concurrency, database, and runtime reliability rules.\n---\n\n'
        + BACKEND_SCOPED_BODY,
    )

    # 4. OpenAI Codex AGENTS.md (<= 14,000 bytes; safe margin under 32 KiB cumulative cap; NO frontmatter)
    agents_md = "\n\n".join([
        "# Omnia Engineering, Design, Security & Reliability Standard",
        "Before modifying code or designing features, load matching playbooks from `./skills/omnia/modules/` and companion skills (`./skills/craft-design/SKILL.md`, `./skills/vibe-security/SKILL.md`, `./skills/engineering-reliability/SKILL.md`).",
        CORE_PRINCIPLES_COMPACT,
        "## 6. On-Demand 17-Domain Playbooks\n\n" + SPOKE_TABLE.format(base="./skills/omnia/modules"),
        "## 7. Verification Gate\nRun real unit/integration tests and edge-case checks before reporting completion. Confirm zero Unicode emojis, zero client secrets, and strict ownership/input/runtime checks.",
    ])
    write_clean(REPO_ROOT / "AGENTS.md", agents_md)

    # 5. Claude Code lean root CLAUDE.md (< 200 lines) + .claude/rules/*.md (with paths: frontmatter)
    claude_md = """# Omnia -- Claude Code Engineering Instructions

Follow modular scoped rules in `.claude/rules/` and load detailed domain playbooks from `./skills/omnia/modules/` and companion skills in `./skills/` before coding.

## Mandatory Pre-Flight & Core Invariants
1. **Skill & Spoke Dispatch**: Read `./skills/omnia/SKILL.md` for routing, `./skills/craft-design/SKILL.md` before UI/motion work, `./skills/vibe-security/SKILL.md` before auth/DB/API work, and `./skills/engineering-reliability/SKILL.md` before async/mobile/Windows/query code.
2. **Engineering Intelligence**: Default to Modular Monolith; apply PACELC tradeoffs; use Transactional Outbox (no DB+broker dual-writes); trace blast radius and Chesterton's Fence before edits; use Expand-Contract; never reuse retired feature flags; verify new packages on official registries; ban empty `catch` blocks and mock-the-world tests.
3. **Zero-Tolerance UI Bans**: 100% Unicode emoji ban across UI/copy/code; no purple gradients, gradient text clips, floating pills, nested cards, Inter-only monotony, or AI marketing copy (<8 word microcopy). Enforce 60/30/10 tinted neutrals + 1 primary CTA accent, `>=48x48dp` thumb-zone touch targets, `<300ms` `ease-out` GPU motion from `scale(0.95)`, `prefers-reduced-motion`, and multi-viewport visual verification.
4. **Critical 7 Security Non-Negotiables**: Server-only secrets; public/anon DB keys on client; RLS on 100% of tables (never `USING (true)`); atomic BOLA/IDOR ownership check on every ID lookup/write/delete; server rate limits on auth & billable routes; hard billing caps; parameterized queries. Enforce auth in the Data Access Layer (never middleware alone), `httpOnly`/`secure`/`sameSite` cookies, SSRF DNS-resolved IP pinning + IMDSv2, and SHA-pinned CI.
5. **Conversion, Privacy & Reliability**: Guest checkout, upfront totals, `Idempotency-Key`, Stripe `invoice.payment_action_required` recovery, CWV p75 (`LCP <= 2.5s`, `INP <= 200ms`, `CLS <= 0.1`), BFcache safety, SPF/DKIM/DMARC/RFC 8058/Apple Private Relay, WCAG 2.2 AA, `AbortController`, monotonic clocks, string-parsed integer cents (`MonetaryMath`), strict ISO 8601 dates, and real integration verification.

## On-Demand 17-Domain Playbooks (`./skills/omnia/modules/`)
""" + SPOKE_TABLE.format(base="./skills/omnia/modules")
    write_clean(REPO_ROOT / "CLAUDE.md", claude_md)

    write_clean(
        REPO_ROOT / ".claude" / "rules" / "omnia-core.md",
        "# Omnia Core Engineering Invariants\n\n" + CORE_PRINCIPLES_COMPACT,
    )
    write_clean(
        REPO_ROOT / ".claude" / "rules" / "omnia-frontend.md",
        '---\npaths:\n  - "**/*.tsx"\n  - "**/*.jsx"\n  - "**/*.css"\n  - "**/*.html"\n  - "**/*.vue"\n  - "**/*.svelte"\n---\n\n'
        + FRONTEND_SCOPED_BODY,
    )
    write_clean(
        REPO_ROOT / ".claude" / "rules" / "omnia-backend-security.md",
        '---\npaths:\n  - "**/*.ts"\n  - "**/*.js"\n  - "**/*.mjs"\n  - "**/*.cjs"\n  - "**/*.py"\n  - "**/*.go"\n  - "**/*.rs"\n  - "**/*.sql"\n  - "**/api/**"\n---\n\n'
        + BACKEND_SCOPED_BODY,
    )
    write_clean(
        REPO_ROOT / ".claude" / "rules" / "omnia-data-ai.md",
        '---\npaths:\n  - "**/*.sql"\n  - "**/migrations/**"\n  - "**/rag/**"\n  - "**/agents/**"\n  - "**/pipelines/**"\n---\n\n'
        + DATA_AI_SCOPED_BODY,
    )
    write_clean(
        REPO_ROOT / ".claude" / "rules" / "omnia-mobile-desktop.md",
        '---\npaths:\n  - "**/*.swift"\n  - "**/*.kt"\n  - "**/*.java"\n  - "**/*.dart"\n  - "**/src-tauri/**"\n  - "**/electron/**"\n---\n\n'
        + MOBILE_DESKTOP_SCOPED_BODY,
    )

    # 6. Cursor .cursor/rules/*.mdc (< 500 lines each; deprecated .cursorrules replaced)
    write_clean(
        REPO_ROOT / ".cursor" / "rules" / "omnia-core.mdc",
        '---\ndescription: Omnia core engineering, security, conversion, reliability, and 17-domain routing.\nglobs: ""\nalwaysApply: true\n---\n\n'
        + CORE_PRINCIPLES_COMPACT
        + "\n\n## On-Demand Playbooks\n\n"
        + SPOKE_TABLE.format(base="./skills/omnia/modules"),
    )
    write_clean(
        REPO_ROOT / ".cursor" / "rules" / "omnia-frontend.mdc",
        '---\ndescription: Omnia Anti-AI UI, CSS cascade, motion physics, CWV, and accessibility rules.\nglobs: "**/*.tsx,**/*.jsx,**/*.css,**/*.html,**/*.vue,**/*.svelte"\nalwaysApply: false\n---\n\n'
        + FRONTEND_SCOPED_BODY,
    )
    write_clean(
        REPO_ROOT / ".cursor" / "rules" / "omnia-backend-security.mdc",
        '---\ndescription: Omnia OWASP 2025 security, concurrency, SQL migrations, and runtime reliability.\nglobs: "**/*.ts,**/*.js,**/*.mjs,**/*.cjs,**/*.py,**/*.go,**/*.rs,**/*.sql"\nalwaysApply: false\n---\n\n'
        + BACKEND_SCOPED_BODY,
    )
    write_clean(
        REPO_ROOT / ".cursor" / "rules" / "omnia-mobile-desktop.mdc",
        '---\ndescription: Omnia iOS, Android, Electron, and Tauri native reliability & security rules.\nglobs: "**/*.swift,**/*.kt,**/*.java,**/*.dart,**/src-tauri/**,**/electron/**"\nalwaysApply: false\n---\n\n'
        + MOBILE_DESKTOP_SCOPED_BODY,
    )

    # 7. Windsurf global_rules.md (<= 5,500 chars; hard cap 6,000) & workspace .windsurf/rules/*.md (<= 11,500 chars) + Devin mirror
    windsurf_global = """# Omnia Global Engineering Standard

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
- `AbortController` async search; `100dvh`; `>=16px` mobile inputs; strict ISO 8601 dates with rollover guard; string-parsed integer cents (`MonetaryMath`, never `1.005 * 100`); monotonic clocks for timeouts/TTLs; Windows lock backoff + reserved-name checks; Postgres `lock_timeout` + `CONCURRENTLY`; re-entrant `SIGTERM` drain; real tests before completion."""

    write_clean(REPO_ROOT / "adapters" / "windsurf" / "global_rules.md", windsurf_global)

    windsurf_core = (
        "---\ntrigger: always_on\ndescription: Omnia core engineering, security, conversion, reliability, and spoke routing.\n---\n\n"
        + CORE_PRINCIPLES_COMPACT
        + "\n\n## On-Demand Playbooks\n\n"
        + SPOKE_TABLE.format(base="./skills/omnia/modules")
    )
    windsurf_frontend = (
        '---\ntrigger: glob\nglobs: "**/*.tsx, **/*.jsx, **/*.css, **/*.html, **/*.vue, **/*.svelte"\ndescription: Omnia Anti-AI UI, CSS cascade, motion physics, CWV, and accessibility rules.\n---\n\n'
        + FRONTEND_SCOPED_BODY
    )
    windsurf_backend = (
        '---\ntrigger: glob\nglobs: "**/*.ts, **/*.js, **/*.mjs, **/*.cjs, **/*.py, **/*.go, **/*.rs, **/*.sql"\ndescription: Omnia OWASP 2025 security, concurrency, SQL migrations, and runtime reliability.\n---\n\n'
        + BACKEND_SCOPED_BODY
    )

    for rel_name, body in [
        ("omnia-core.md", windsurf_core),
        ("omnia-frontend.md", windsurf_frontend),
        ("omnia-backend-security.md", windsurf_backend),
    ]:
        write_clean(REPO_ROOT / ".windsurf" / "rules" / rel_name, body)
        write_clean(REPO_ROOT / "adapters" / "devin" / "rules" / rel_name, body)

    # 8. GitHub Copilot (.github/copilot-instructions.md, .github/instructions/*.instructions.md, adapters/copilot/)
    copilot_repo = (
        "# Omnia -- GitHub Copilot Repository Instructions\n\n"
        "Consult `./skills/omnia/SKILL.md` and domain playbooks under `./skills/omnia/modules/` for full implementation guidance.\n\n"
        + CORE_PRINCIPLES_COMPACT
        + "\n\n## On-Demand 17-Domain Playbooks\n\n"
        + SPOKE_TABLE.format(base="./skills/omnia/modules")
    )
    write_clean(REPO_ROOT / ".github" / "copilot-instructions.md", copilot_repo)
    write_clean(
        REPO_ROOT / "adapters" / "copilot" / "copilot-instructions.md",
        "# Omnia -- GitHub Copilot Global / CLI Instructions\n\n"
        "Install to `~/.copilot/copilot-instructions.md` for Copilot CLI, or place `.instructions.md` files into VS Code `User/prompts/` for user-wide IDE rules.\n\n"
        + CORE_PRINCIPLES_COMPACT,
    )
    write_clean(
        REPO_ROOT / ".github" / "instructions" / "omnia-frontend.instructions.md",
        '---\napplyTo: "**/*.tsx,**/*.jsx,**/*.css,**/*.html,**/*.vue,**/*.svelte"\n---\n\n' + FRONTEND_SCOPED_BODY,
    )
    write_clean(
        REPO_ROOT / ".github" / "instructions" / "omnia-backend.instructions.md",
        '---\napplyTo: "**/*.ts,**/*.js,**/*.mjs,**/*.cjs,**/*.py,**/*.go,**/*.rs,**/*.sql"\n---\n\n' + BACKEND_SCOPED_BODY,
    )
    write_clean(
        REPO_ROOT / ".github" / "instructions" / "omnia-data-mobile.instructions.md",
        '---\napplyTo: "**/*.swift,**/*.kt,**/*.java,**/*.dart,**/migrations/**,**/pipelines/**,**/rag/**,**/agents/**,**/src-tauri/**,**/electron/**"\n---\n\n'
        + DATA_AI_SCOPED_BODY + "\n\n---\n\n" + MOBILE_DESKTOP_SCOPED_BODY,
    )

    # Assert strict platform caps right inside generator
    checks = [
        ("GEMINI.md bytes <= 20000", (REPO_ROOT / "GEMINI.md").stat().st_size <= 20_000),
        ("adapters/gemini-cli/GEMINI.md bytes <= 20000", (REPO_ROOT / "adapters" / "gemini-cli" / "GEMINI.md").stat().st_size <= 20_000),
        ("AGENTS.md bytes <= 14000", (REPO_ROOT / "AGENTS.md").stat().st_size <= 14_000),
        ("AGENTS.md no frontmatter", not (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8").startswith("---")),
        ("CLAUDE.md lines < 200", len((REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8").splitlines()) < 200),
        ("windsurf global chars <= 5500", len((REPO_ROOT / "adapters" / "windsurf" / "global_rules.md").read_text(encoding="utf-8")) <= 5_500),
    ]
    for p in (REPO_ROOT / ".windsurf" / "rules").glob("*.md"):
        checks.append((f".windsurf/rules/{p.name} chars <= 11500", len(p.read_text(encoding="utf-8")) <= 11_500))
    for p in (REPO_ROOT / "adapters" / "devin" / "rules").glob("*.md"):
        checks.append((f"adapters/devin/rules/{p.name} chars <= 11500", len(p.read_text(encoding="utf-8")) <= 11_500))
    for p in (REPO_ROOT / ".cursor" / "rules").glob("*.mdc"):
        checks.append((f".cursor/rules/{p.name} lines < 500", len(p.read_text(encoding="utf-8").splitlines()) < 500))

    failed = [name for name, ok in checks if not ok]
    if failed:
        raise RuntimeError(f"Adapter cap assertions failed: {failed}")

    print("Generated all adapters successfully:")
    print(f"  GEMINI.md: {(REPO_ROOT / 'GEMINI.md').stat().st_size} bytes (cap 20,000)")
    print(f"  adapters/gemini-cli/GEMINI.md: {(REPO_ROOT / 'adapters' / 'gemini-cli' / 'GEMINI.md').stat().st_size} bytes")
    print(f"  AGENTS.md: {(REPO_ROOT / 'AGENTS.md').stat().st_size} bytes (cap 14,000)")
    print(f"  CLAUDE.md: {len((REPO_ROOT / 'CLAUDE.md').read_text(encoding='utf-8').splitlines())} lines (< 200)")
    print(f"  adapters/windsurf/global_rules.md: {len((REPO_ROOT / 'adapters' / 'windsurf' / 'global_rules.md').read_text(encoding='utf-8'))} chars (cap 5,500)")


if __name__ == "__main__":
    main()
