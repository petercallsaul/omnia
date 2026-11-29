# Omnia -- Universal AI Engineering, Design & Security System

Omnia is a modular hub-and-spoke engineering standard that upgrades AI coding agents with production guardrails across **Core Engineering Intelligence**, **Anti-AI High-Craft Web UI & Motion**, **Application Security (OWASP 2025 / 50-Point Audit)**, **Production Conversion & Compliance**, **Runtime Reliability**, and **17 deep domain playbooks**, alongside **29 portable skills**.

---

## Architecture (Hub-and-Spoke)

Root rule files stay compact under every AI platform's truncation limit while routing domain-specific tasks on demand:

- **Master Hub**: [`skills/omnia/SKILL.md`](skills/omnia/SKILL.md)
- **17 Deep Engineering Playbooks** ([`skills/omnia/modules/`](skills/omnia/modules/)):
  1. [`engineering-intelligence.md`](skills/omnia/modules/engineering-intelligence.md) -- Modular Monolith, PACELC, Transactional Outbox, Blast-Radius trace, Chesterton's Fence, Expand-Contract, immutable feature flags, code review heuristics, anti-slopsquatting
  2. [`web-ui-motion.md`](skills/omnia/modules/web-ui-motion.md) -- Anti-AI bans, CSS `@layer` & Tailwind v4, containing blocks, container queries, WAAPI `commitStyles()` cleanup, `useGSAP()` StrictMode, `<dialog>` + Lenis, `prefers-reduced-motion`, `inert`, `aria-live`, 20 motion rules
  3. [`app-security.md`](skills/omnia/modules/app-security.md) -- OWASP Top 10:2025, API Top 10, MASVS v2, DAL auth (CVE-2025-29927 lesson), SSRF DNS IP pinning + IMDSv2, JWT/OAuth 2.1 PKCE/DPoP, atomic refresh rotation, constant-time compare, supply chain, DSAR cascade erasure
  4. [`conversion-compliance.md`](skills/omnia/modules/conversion-compliance.md) -- Stripe 3DS/SCA (`invoice.payment_action_required`) recovery & dunning, CrUX p75 (`LCP/INP/CLS`), BFcache, SPF/DKIM/DMARC/RFC 8058/Apple Private Relay, EAA / ADA Title II / WCAG 2.2 AA
  5. [`runtime-reliability.md`](skills/omnia/modules/runtime-reliability.md) -- Exact string-parsed integer cents (`MonetaryMath`), strict ISO 8601 dates, Safari ITP 7-day cap, `IndexedDB` `onversionchange`, `navigator.locks`, SSE/WS, Node/Python/Go/Rust async invariants, circuit breakers, monotonic clocks
  6. [`systems-concurrency.md`](skills/omnia/modules/systems-concurrency.md) -- Transactional Outbox + CDC, `Idempotency-Key`, full-jitter backoff + retry budgets, fencing tokens, sagas, bounded queues + load shedding, `SIGTERM` drain
  7. [`databases-sql.md`](skills/omnia/modules/databases-sql.md) -- Postgres `lock_timeout`, `CREATE INDEX CONCURRENTLY` + `indisvalid`, PgBouncer traps, Write Skew (`SERIALIZABLE` / `FOR UPDATE`), SQLite `WAL` + `BEGIN IMMEDIATE`, `UUIDv7`, keyset pagination, HikariCP sizing, Redis `SCAN`/`UNLINK`, restore drills
  8. [`cloud-devops-cicd.md`](skills/omnia/modules/cloud-devops-cicd.md) -- Multi-stage non-root distroless + PID 1, `/livez` vs `/readyz` + `startupProbe`, Linux CFS CPU throttling, `preStop` zero-502 rollouts, BuildKit secrets, 40-char SHA-pinned GitHub Actions + OIDC, Terraform locking/`prevent_destroy`
  9. [`ai-ml-agents.md`](skills/omnia/modules/ai-ml-agents.md) -- OWASP LLM Top 10:2025, Workflows vs Agents, Hybrid BM25 + Dense + RRF (`k=60`) + pre-retrieval RBAC, strict tool validation, bounded loops + HITL, static prefix KV caching, zero ML train/eval leakage, pinned model IDs
  10. [`mobile-desktop.md`](skills/omnia/modules/mobile-desktop.md) -- iOS Keychain uninstall reconciliation + `PrivacyInfo.xcprivacy` + `@MainActor`, Android `SavedStateHandle` + DataStore + Google Tink + R8 + Play Signing `assetlinks.json`, Electron sandbox & Tauri v2 capabilities, code signing, Windows `MAX_PATH`
  11. [`testing-sre-observability.md`](skills/omnia/modules/testing-sre-observability.md) -- OTel bounded metric labels vs high-cardinality spans, redacted canonical logs + `traceparent`, Google SRE multi-window burn-rate SLO alerts, Testcontainers, web-first Playwright, contract testing
  12. [`performance-caching.md`](skills/omnia/modules/performance-caching.md) -- Tenant-scoped `singleflight` + XFetch, TTL jitter + negative caching, Web Cache Poisoning/`Vary`, BREACH warning, zero barrel imports, streaming transforms, `scheduler.yield()` for `INP <= 200ms`
  13. [`accessibility-i18n-architecture.md`](skills/omnia/modules/accessibility-i18n-architecture.md) -- WCAG 2.2 AA, CJK IME Enter (`isComposing || keyCode === 229`), ICU MessageFormat, `Intl.Segmenter`, Turkish `I`/`i` casing isolation, CSS logical properties + `<bdi>` + icon mirroring, Parse-Don't-Validate, Discriminated Unions, Vertical Slices
  14. [`cli-sdk-tooling.md`](skills/omnia/modules/cli-sdk-tooling.md) -- `clig.dev` `stdout`/`stderr`, independent TTY, `NO_COLOR`/`TERM=dumb`, `<100ms` feedback, double-`SIGINT`, config precedence, Node `package.json` `"exports"` ordering & dual-package singleton defense
  15. [`data-streaming-pipelines.md`](skills/omnia/modules/data-streaming-pipelines.md) -- Kafka idempotent producers + `read_committed`, `MERGE INTO` sink upserts, rebalance tuning, DLQ + per-key ordering, Schema Registry transitive rollout order, Event Time watermarks
  16. [`graphics-webgl-realtime.md`](skills/omnia/modules/graphics-webgl-realtime.md) -- Fixed physics timestep + clamped frame delta + `alpha` interpolation, Three.js `ResourceTracker` `.dispose()`, `InstancedMesh`, capped DPR resize, `webglcontextlost`/`restored`
  17. [`financial-ledgers.md`](skills/omnia/modules/financial-ledgers.md) -- Append-only double-entry journal (`debits == credits` per currency), immutable `posted` entries, two-phase balances, selective locking vs hot omnibus accounts, clearing-account zeroing, daily timezone-aligned reconciliation
- **29 Portable Bundled Skills**: See [`skills/omnia/references/BUNDLED_SKILLS_INDEX.md`](skills/omnia/references/BUNDLED_SKILLS_INDEX.md) (including `craft-design`, `vibe-security`, `engineering-reliability`, `react-best-practices`, `ui-ux-pro-max`, `superpowers`, `copywriting`, `humanizer`, `seo-audit`, `hyperframes`, `herk-edit-kit`, `remotion-best-practices`, `caveman`, `fullstack`).

---

## Cross-AI Platform Adapters & Enforced Limits

| AI Tool | Root / Global Rule Path | Scoped Workspace Rules | Enforced Safety Cap |
| :--- | :--- | :--- | :--- |
| **Google Antigravity** | `GEMINI.md` (`~/.gemini/config/GEMINI.md`) | `.agents/rules/*.md` (`trigger:`, `globs:`) | `<= 20,000` bytes (cap 24,000 bytes) |
| **Gemini CLI** | `adapters/gemini-cli/GEMINI.md` (`~/.gemini/GEMINI.md`) | `GEMINI.md` | `<= 20,000` bytes (isolated unless `gemini-cli` or `all`) |
| **Claude Code** | `CLAUDE.md` (`~/.claude/CLAUDE.md`) | `.claude/rules/*.md` (`paths:`) | `< 200` lines root |
| **OpenAI Codex** | `AGENTS.md` (`~/.codex/AGENTS.md`) | `AGENTS.md` (no frontmatter) | `<= 14,000` bytes (under 32 KiB cumulative cap) |
| **Cursor** | Cursor Settings User Rules | `.cursor/rules/*.mdc` (`alwaysApply`, `globs`, `description`) | `< 500` lines per `.mdc` (`.cursorrules` removed) |
| **Windsurf** | `adapters/windsurf/global_rules.md` (`~/.codeium/windsurf/memories/global_rules.md`) | `.windsurf/rules/*.md` (`trigger:`, `globs:`) | `<= 5,500` chars global / `<= 11,500` chars workspace |
| **Devin** | -- | `adapters/devin/rules/*.md` | `<= 11,500` chars per file |
| **GitHub Copilot** | `.github/copilot-instructions.md` & `adapters/copilot/copilot-instructions.md` (`~/.copilot/`) | `.github/instructions/*.instructions.md` (`applyTo:`) + VS Code `User/prompts/` | Skill `name == dir` & `description <= 1,024` chars |

---

## Quick Installation

### 1. Universal Skills CLI (`npx skills`)
```bash
npx skills add petercallsaul/omnia --global
```

### 2. Automated Installer -- macOS / Linux / Git Bash (`install.sh`)
```bash
# Install for Google Antigravity globally (default)
./install.sh --target antigravity --scope global

# Install into a specific project workspace for Claude Code, Cursor, Codex, and Copilot
./install.sh --target claude,cursor,codex,copilot --scope project --project-dir /path/to/repo

# Install every supported target globally (including standalone ~/.gemini/GEMINI.md)
./install.sh --target all --scope global
```

### 3. Automated Installer -- Windows PowerShell 5.1+ (`install.ps1`)
Writes clean UTF-8 **without BOM**, creates timestamped backups inside `.omnia-backups/`, avoids symlinks, and retries transient Windows file locks:
```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 --target antigravity --scope global
powershell -ExecutionPolicy Bypass -File .\install.ps1 --target claude,cursor,windsurf,copilot --scope project --project-dir C:\path\to\repo
```

### 4. Manual Per-Platform Setup
- **VS Code GitHub Copilot (User-wide)**: Copy `.github/instructions/*.instructions.md` into:
  - **Windows**: `%APPDATA%\Code\User\prompts\`
  - **macOS**: `~/Library/Application Support/Code/User/prompts/`
  - **Linux**: `~/.config/Code/User/prompts/`
- **GitHub Copilot CLI**: Copy `adapters/copilot/copilot-instructions.md` to `~/.copilot/copilot-instructions.md` and `skills/` to `~/.copilot/skills/`.
- **Web Chats (ChatGPT / Claude.ai Projects)**: Upload `skills/omnia/SKILL.md` and relevant files from `skills/omnia/modules/` to Project Knowledge.

---

## Verification

Run the automated repository verification suite (checks frontmatter, link integrity, platform byte/char/line caps, zero-emoji compliance, zero-secret/PII leaks, UTF-8 without BOM, `ui-ux-pro-max` unit tests, and installer tests):

```bash
python tests/verify_omnia.py
```
