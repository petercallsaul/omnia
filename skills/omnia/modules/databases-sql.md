# Databases, SQL Internals & Zero-Downtime Migrations

Load this module whenever writing SQL schemas, migrations, transactions, pagination queries, connection pools, Postgres/SQLite/Redis code, or backup/restore procedures.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Unbounded Migration Locks Stalling All Production Queries**:
   - Running `ALTER TABLE orders ADD COLUMN ...` or `CREATE INDEX ...` without `lock_timeout` queues an `ACCESS EXCLUSIVE` lock behind a long analytical `SELECT`. Every subsequent `SELECT`/`INSERT` on `orders` piles up behind that lock, causing total outage within seconds!
2. **Invalid Concurrent Indexes & Blocking `CREATE INDEX`**:
   - Standard `CREATE INDEX` blocks table writes for minutes/hours; `CREATE INDEX CONCURRENTLY` avoids write locks, but if it fails (e.g. duplicate key on `UNIQUE`), it leaves behind an **`INVALID`** index (`pg_index.indisvalid = false`) that slows down writes while never serving reads!
3. **PgBouncer Transaction-Pooling Traps**:
   - Running migrations through transaction-pooled port `6543`, or relying on session-scoped `SET` variables, temporary tables, `LISTEN`/`NOTIFY`, or incompatible prepared statements across pooled backend connections leaks or errors randomly under load.
4. **Snapshot Isolation Write Skew Anomaly**:
   - Under PostgreSQL `REPEATABLE READ` (Snapshot Isolation), two concurrent transactions read an overlapping set (e.g. "at least 1 doctor on call", or "sum of pending withdrawals <= balance") and update *disjoint* rows (`doctor_A` vs `doctor_B`). Both commit cleanly, violating the invariant!
5. **SQLite `SQLITE_BUSY` Deadlocks in Production**:
   - Using default rollback-journal mode without `WAL` and `busy_timeout`, or starting a read `BEGIN` and later upgrading to `UPDATE` inside the same transaction (which immediately throws `SQLITE_BUSY` without honoring `busy_timeout`!).
6. **Random `UUIDv4` B-Tree Fragmentation & Deep `OFFSET` Scans**:
   - Indexing random `UUIDv4` primary keys thrashes B-tree buffer cache on insert-heavy tables; `OFFSET 50000 LIMIT 20` scans and discards 50,000 rows on every page turn.
7. **Oversized Connection Pools & Unblocked Redis `KEYS *`**:
   - Opening 500 Postgres connections slows throughput via context switching and lock contention; running `KEYS *` or deleting a 1M-element key with `DEL` freezes single-threaded Redis completely.
8. **Untested Backups (GitLab 2017 Incident)**:
   - GitLab lost ~6 hours of production DB data in 2017 when five distinct backup/snapshot/replication recovery methods turned out to be broken or outdated during an emergency. Backups without automated **restore drills** do not exist.
9. **Shared Dev/Prod Databases & Serverless Auto-Pause Cold Starts**:
   - Pointing local dev, CI, or experimental migrations at the live production DB risks accidental wipes and lock outages; launching on free-tier/serverless databases that auto-pause after idle windows causes multi-second cold-start stalls or connection-refused errors on the first user burst.

---

## 2. Production Code Guardrails & Reference Snippets

### A. Lock-Safe Postgres Migrations & `CONCURRENTLY` Verification
```sql
-- Always fail fast if lock cannot be acquired within 2 seconds; retry in deploy script
SET LOCAL lock_timeout = '2s';
SET LOCAL statement_timeout = '10s';

-- Add NOT NULL constraint in 2 lock-minimal phases (PostgreSQL)
ALTER TABLE invoices ADD CONSTRAINT chk_currency_not_null CHECK (currency IS NOT NULL) NOT VALID;
-- Subsequent transaction (takes SHARE UPDATE EXCLUSIVE, does NOT block reads/writes):
ALTER TABLE invoices VALIDATE CONSTRAINT chk_currency_not_null;
```
```sql
-- Build index without blocking writes (MUST run outside explicit BEGIN/COMMIT transaction!)
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_orders_user_created
  ON orders (user_id, created_at DESC, id DESC);

-- Verify index actually succeeded and is valid (drop + rebuild if indisvalid = false)
SELECT indexrelid::regclass, indisvalid
FROM pg_index
WHERE indexrelid = 'idx_orders_user_created'::regclass;
```
- **PgBouncer Port Rule**: Run migrations exclusively over direct/session connection (`:5432`), never transaction-mode pooler (`:6543`).

### B. Write Skew Defense (`SERIALIZABLE` + Retry or `FOR UPDATE`)
```ts
// Option 1: SERIALIZABLE isolation with 40001 serialization-failure retry loop
// Option 2: Explicit pessimistic lock on parent/guard row (SELECT ... FOR UPDATE)
await db.transaction(async (tx) => {
  const onCall = await tx.select().from(shifts).where(eq(shifts.date, shiftDate));
  if (onCall.filter((s) => s.active).length <= 1) {
    throw new DomainError("Cannot remove last on-call engineer");
  }
  await tx.update(shifts).set({ active: false }).where(eq(shifts.id, targetShiftId));
}, { isolationLevel: "serializable" }); // Wrap call in retry loop for SQLSTATE 40001 & 40P01!
```

### C. Production SQLite Pragma Bootstrap & `BEGIN IMMEDIATE`
```sql
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;     -- Safe and fast under WAL
PRAGMA busy_timeout = 5000;      -- Wait up to 5s on lock contention
PRAGMA foreign_keys = ON;        -- Disabled by default per connection in SQLite!
PRAGMA temp_store = MEMORY;
```
- **Rule**: Start write transactions with **`BEGIN IMMEDIATE`** (not deferred `BEGIN`) so write locks are acquired upfront while honoring `busy_timeout`.

### D. `UUIDv7`, Keyset Pagination, Pool Sizing & Redis Hygiene
- **Primary Keys**: Prefer **UUIDv7** (RFC 9562 — 48-bit millisecond timestamp prefix preserves B-tree append locality; built-in `uuidv7()` in PostgreSQL 18+ or app-generated / `pg_uuidv7` on PG 14-17) or `BIGINT GENERATED ALWAYS AS IDENTITY`.
- **Keyset Pagination (Deterministic O(log N))**:
  ```sql
  SELECT id, created_at, total_cents
  FROM orders
  WHERE user_id = $1
    AND (created_at, id) < ($2, $3)
  ORDER BY created_at DESC, id DESC
  LIMIT 25;
  ```
- **Connection Pool Sizing (HikariCP Formula)**:
  `pool_size = (physical_core_count * 2) + effective_spindle_count` (typically `10–25` per primary DB across app nodes behind PgBouncer, NEVER hundreds of direct connections).
- **Redis Non-Blocking Operations**:
  - Replace `KEYS prefix:*` with cursor-based `SCAN 0 MATCH prefix:* COUNT 200`.
  - Replace `DEL huge_key` with `UNLINK huge_key` (O(1) unlink, async background memory reclaim).
- **Environment Isolation & Live DB Readiness**:
  - Maintain strictly separate credentials and databases for **local dev**, **staging**, and **production**; fail startup if test scripts detect a production `DATABASE_URL` host.
  - Disable idle auto-pause on production databases (or account for cold-start wake latency in client timeouts/retries and health probes) and verify plan-level max connection limits before launch.

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Zero-Downtime Migrations**: Expand-and-Contract used for column/type changes; `SET LOCAL lock_timeout = '2s'`; `CREATE INDEX CONCURRENTLY` outside tx + `indisvalid` checked; migrations hit direct `:5432` port.
- [ ] **Concurrency & Anomaly Safety**: Write-skew paths guarded via `SERIALIZABLE` (+ `40001` retry) or `FOR UPDATE` locking; deterministic lock ordering prevents deadlocks.
- [ ] **SQLite Safety (if used)**: `WAL`, `busy_timeout`, `foreign_keys = ON`, and `BEGIN IMMEDIATE` enforced on writes.
- [ ] **Query & Schema Performance**: `UUIDv7` / monotonic IDs for high-write tables; keyset pagination instead of deep `OFFSET`; bounded pool sizes; indexes match `WHERE`/`ORDER BY` predicates (`EXPLAIN (ANALYZE, BUFFERS)`).
- [ ] **Redis & Backups**: Zero `KEYS *` / blocking `DEL`; automated PITR backups verified with regular **automated restore + schema smoke-test drills**.
- [ ] **Live DB Isolation & Readiness**: Dev/staging/prod databases strictly isolated with distinct credentials; production DB idle auto-pause disabled (or cold-start timeouts handled) and connection ceiling verified against expected peak concurrency.

---

## 4. Verification & Ecosystem Tools

- **Schema & Migration Linting**: `squawk` (catches missing `CONCURRENTLY`, `lock_timeout`, unsafe `NOT NULL`), `atlas`, Prisma/Drizzle migration diff inspection.
- **Query Analysis**: `EXPLAIN (ANALYZE, BUFFERS)`, `pg_stat_statements`, `pganalyze` / `hypopg`, SQLite `EXPLAIN QUERY PLAN`.
- **Integration Testing**: Testcontainers (real Postgres/Redis instances, never mocked SQL).
- **Reference Standards**: PostgreSQL Concurrency Control Docs, RFC 9562 (`UUIDv7`), HikariCP About Pool Sizing, GitLab 2017 Incident Post-Mortem.
