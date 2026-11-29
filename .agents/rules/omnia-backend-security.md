---
trigger: glob
globs: ["**/*.ts", "**/*.js", "**/*.mjs", "**/*.cjs", "**/*.py", "**/*.go", "**/*.rs", "**/*.sql", "**/api/**"]
description: Omnia backend security, concurrency, database, and runtime reliability rules.
---

# Omnia Backend, Security, Reliability & Data Rules

1. **Critical 7 Security Non-Negotiables**: Server-only secrets; public/anon DB keys on client; RLS enabled on 100% of tables (never `USING (true)`); atomic BOLA/IDOR ownership check on every ID query/write/delete; server rate limits on auth & billable routes; hard billing caps; parameterized queries everywhere.
2. **Defense-in-Depth Auth & SSRF**: Enforce auth inside the Data Access Layer (never middleware alone); `httpOnly`/`secure`/`sameSite` cookies; strict Zod `.strict()` allowlists; SSRF `https:` + DNS-resolved non-private IP pinning + IMDSv2; `EdDSA`/`ES256` JWT; OAuth 2.1 PKCE `S256`; atomic refresh token rotation with reuse revocation; constant-time HMAC compare.
3. **Reliability & Concurrency**: Use `AbortController`, re-entrant `SIGTERM`/`SIGINT` drains, monotonic clocks (`performance.now()`, `hrtime.bigint()`, `time.monotonic()`) for timeouts/TTLs, full-jitter retries with retry budgets, Transactional Outbox (no DB+broker dual-writes), and idempotency keys on mutations/webhooks (`.returning()` + ACID/state-machine).
4. **Precision Money, Dates & Databases**: String-parsed integer cents (`MonetaryMath`, never `1.005 * 100`) & integer basis points; strict ISO 8601 regex with calendar rollover check; Postgres `SET LOCAL lock_timeout = '2s'`, `CREATE INDEX CONCURRENTLY` + `indisvalid`, `UUIDv7`, keyset pagination, SQLite `WAL` + `BEGIN IMMEDIATE`.
5. **Deep References**: Load `skills/vibe-security/SKILL.md`, `skills/engineering-reliability/SKILL.md`, `skills/omnia/modules/app-security.md`, `skills/omnia/modules/runtime-reliability.md`, `skills/omnia/modules/systems-concurrency.md`, and `skills/omnia/modules/databases-sql.md`.
