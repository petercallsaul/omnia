# Engineering Intelligence & Architectural Judgment

Load this module before making architectural choices, modifying unfamiliar legacy code, introducing dependencies, reviewing PRs, or deciding between synchronous vs asynchronous / monolith vs distributed boundaries.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Premature Microservices (Distributed Monolith)**:
   - Splitting a codebase into network-separated microservices before team boundaries, independent deployment cadence, or scaling bottlenecks force it trades fast in-process function calls for distributed transactions, partial network failures, schema versioning drift, and 10x operational overhead.
   - **Rule**: Default to a **Modular Monolith** with strict module/package boundaries and zero cross-module direct table joins; extract a separate service only when a concrete operational driver (independent scaling profile, isolation boundary, language runtime, or distinct team autonomy) demands it.
2. **PACELC Misjudgment**:
   - Ignoring **PACELC** (*if Partition: Availability vs Consistency; Else: Latency vs Consistency*): reading stale follower replicas for read-your-own-writes flows (auth permissions, post-checkout entitlement, balance checks), or forcing synchronous global quorum writes across regions on latency-critical reads.
   - **Rule**: Route read-your-own-writes and invariant-critical checks to primary/leader or quorum reads; explicitly budget staleness for read replicas.
3. **Dual-Write / Split-Brain State (DB + External Call Inside One Flow)**:
   - Publishing to Kafka/SQS/webhooks/Stripe inside or right after a DB commit without atomicity guarantees: either the DB commits and the broker call fails (silent lost event) or the broker publishes before DB rollback (phantom event).
   - **Rule**: Write state mutations AND an outbox event row inside the **same ACID database transaction** (Transactional Outbox), and publish asynchronously with idempotent consumers.
4. **Blind Edits Without Blast-Radius Tracing**:
   - Renaming a shared type, changing an API response field, or altering a webhook handler without tracing every downstream consumer (frontend, mobile builds on older app versions, background workers, SQL views, cron jobs, analytics pipelines).
5. **Chesterton's Fence Violation**:
   - Deleting an odd-looking guard, sleep, fallback header, or check simply because its purpose isn't immediately obvious. Often that guard defends against a documented Safari quirk, Windows lock, or race condition. Understand *why* it exists via git blame/history/tests before removing it.
6. **Mutable / Repurposed Feature Flags (Knight Capital 2012 Post-Mortem)**:
   - Knight Capital lost ~$440M in 45 minutes in 2012 partly because an old unused flag (`Power Peg`) was repurposed in a new deployment while 1 of 8 servers didn't receive the new code and executed dead legacy routing under the reused flag!
   - **Rule**: Feature flags are strictly **immutable once retired** — never reuse old flag keys, always archive & remove dead code paths before retiring flags, and verify rollout atomicity across all instances.
7. **Slopsquatting (Hallucinated Package Names)**:
   - Blindly running `npm install` / `pip install` on package names recalled from memory or suggested by an LLM without verifying the official registry. Attackers register plausible hallucinated package names on npm/PyPI containing install-time malware.
8. **Mock-the-World Tests & Empty `catch` Blocks**:
   - Mocking the DB/ORM/HTTP layer so heavily that tests only verify mock expectations (passing while real SQL/migrations fail in prod), or writing `try { ... } catch (e) {}` that silently swallows failures and hides data corruption.

---

## 2. Production Code Guardrails & Reference Snippets

### A. Blast-Radius & Chesterton's Fence Pre-Flight Protocol
Run before any non-trivial refactor, schema change, or dependency removal:
```bash
# 1. Trace all symbol callers, dynamic string keys, and SQL/webhook references
rg -n "symbol_or_column_name" src/ migrations/ scripts/ tests/

# 2. Inspect historical rationale before deleting strange guards (Chesterton's Fence)
git log -S "guard_expression" -p -n 3
```

### B. Expand-and-Contract + Strangler Fig Safe Evolution
Never perform breaking schema/API renames in a single deploy while old containers still run:
```text
Phase 1 (Expand):   Add new column/endpoint (nullable/optional) alongside old one.
                    Deploy code that dual-writes both old and new formats.
Phase 2 (Backfill): Backfill historical rows in bounded throttled batches + verify parity.
Phase 3 (Switch):   Deploy code reading from new column/service (Strangler Fig traffic shift).
Phase 4 (Contract): After zero legacy readers remain across all versions/rollbacks, drop old column.
```

### C. Explicit Error Handling (Ban Empty Catches)
Every caught error must either recover explicitly with context, translate to a typed domain error, or log with structured correlation metadata and rethrow:
```ts
// Bad: Silent swallow hides corrupted state and breaks observability
try {
  await syncBillingState(accountId);
} catch {}

// Good: Structured error boundary with actionable context or intentional typed fallback
try {
  await syncBillingState(accountId);
} catch (err) {
  logger.error({ err, accountId, op: "syncBillingState" }, "Billing sync failed");
  throw new BillingSyncError("Unable to synchronize billing state", { cause: err });
}
```

### D. Google `eng-practices` Code Review Heuristics
When reviewing or preparing changes:
- **Small, single-purpose CLs**: Split unrelated cleanups from behavior changes so regressions bisect cleanly.
- **Review order**: Architecture & design fit -> Functional correctness & concurrency/edge cases -> Complexity (is it over-engineered?) -> Real tests -> Naming & comments (*why*, not *what*).
- **Explicit severity labels**: Prefix optional style preferences with `Nit:` so authors know what blocks merge vs what is advisory.
- **Fact-based critique**: Comment strictly on the code and invariants, never personal tone.

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Architecture boundary check**: No unnecessary network hops/microservices added where a modular boundary suffices; PACELC read/write consistency requirements explicitly respected.
- [ ] **No dual-write split-brain**: DB writes and downstream events/side effects use Transactional Outbox or single atomic source of truth.
- [ ] **Blast radius mapped**: All callers, migrations, old mobile clients, webhooks, and cron jobs checked before breaking changes; Expand-Contract used for schema/API transitions.
- [ ] **Chesterton's Fence honored**: Every removed guard or condition has a verified explanation via git history/tests.
- [ ] **Immutable feature flags**: No repurposed flag keys; dead code paths deleted rather than hidden behind flipped legacy flags.
- [ ] **Zero empty `catch` blocks**: No swallowed rejections/exceptions; all failure paths fail closed or propagate typed context.
- [ ] **Real verification**: Tests hit real parsers/DB/constraints rather than mocking away the layer under test.
- [ ] **Registry verified**: Every newly added dependency verified on official registry (maintainer, download history, lockfile hash, zero slopsquatting).

---

## 4. Verification & Ecosystem Tools

- **Dependency & Supply-Chain Verification**: `npm view <pkg>`, `pip index versions <pkg>`, `npm audit`, `osv-scanner`, `cargo audit`, lockfile-lint.
- **Static Quality & Complexity**: TypeScript `strict: true` + `noUncheckedIndexedAccess: true`, ESLint (`no-empty`, `no-floating-promises`), Ruff (`BLE001` blind except, `S110` try-except-pass), Semgrep custom rules.
- **Architecture Enforcement**: `eslint-plugin-boundaries`, `dependency-cruiser` (JS/TS), `import-linter` (Python), Go `internal/` package visibility, Rust workspace crate boundaries.
- **Reference Standards**: Google Engineering Practices (`google.github.io/eng-practices/review/`), Martin Fowler Strangler Fig & Parallel Change, Daniel Abadi PACELC.
