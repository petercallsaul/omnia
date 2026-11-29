# Distributed Systems, Concurrency & Fault-Tolerant Queues

Load this module whenever designing asynchronous job pipelines, webhooks, idempotent APIs, retry/backoff policies, distributed locking, sagas, rate limiting, or graceful shutdown lifecycles.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Dual-Write Race Between Database and Broker**:
   - Executing `await db.update(...)` followed by `await kafka.publish(...)` (or HTTP webhook) fails whenever crashes or network partitions happen between the two calls, leaving downstream billing/email/search permanently out of sync.
2. **Retry Storms & Unjittered Exponential Backoff**:
   - Retrying immediately or with deterministic `2^attempt` backoff causes synchronized thundering herds when a degraded service recovers, multiplying load by 3x-10x and preventing recovery. Missing **Retry Budgets** turns a 5% partial degradation into a 100% self-inflicted DoS.
3. **Distributed Lock Lease Expiry Without Fencing Tokens**:
   - Even with Redis/Redlock, a worker holding a 10s lock can hit a 15s GC pause, kernel stall, or network hiccup. Another worker acquires the lock and writes v2; the stalled first worker wakes up thinking it still owns the lock and overwrites storage with stale v1!
4. **Non-Idempotent State-Changing Mutations**:
   - Mobile network drops after the client sends `POST /transfers` (before receiving the `200 OK`) cause automatic client/gateway retries that double-charge or double-create records when endpoints lack an `Idempotency-Key` store.
5. **Unbounded In-Memory Queues & Missing Load Shedding**:
   - Queuing unlimited pending tasks in RAM causes OOM crashes and skyrocketing p99 latency under traffic bursts instead of failing fast with `429` / `503` + `Retry-After`.
6. **Abrupt Process Termination (`SIGTERM` Dropped Requests)**:
   - Killing a container immediately without stopping LB traffic (`/readyz -> 503`), waiting for endpoint propagation, and draining in-flight transactions/DB connections drops live user requests during every deploy.

---

## 2. Production Code Guardrails & Reference Snippets

### A. Transactional Outbox Pattern (Atomicity Without 2PC)
Persist the domain mutation and the outbox event in a **single local ACID transaction**; a CDC connector (Debezium) or polling relay publishes asynchronously until acknowledged:
```sql
CREATE TABLE outbox_events (
  id BIGSERIAL PRIMARY KEY,
  aggregate_type TEXT NOT NULL,
  aggregate_id TEXT NOT NULL,
  event_type TEXT NOT NULL,
  payload JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  published_at TIMESTAMPTZ
);
CREATE INDEX idx_outbox_unpublished ON outbox_events (id) WHERE published_at IS NULL;
```
```ts
// Inside ONE transaction: state mutation + outbox write succeed or roll back together
await db.transaction(async (tx) => {
  await tx.update(orders).set({ status: "paid" }).where(eq(orders.id, orderId));
  await tx.insert(outboxEvents).values({
    aggregateType: "order",
    aggregateId: orderId,
    eventType: "order.paid.v1",
    payload: { orderId, paidAtIso: new Date().toISOString() }
  });
});
```

### B. Idempotency Key Middleware (Payload-Verified + In-Flight Lock)
```ts
import crypto from "node:crypto";

export async function withIdempotency<T>(
  key: string,
  userId: string,
  routeScope: string, // e.g. "POST /api/transfers" prevents cross-endpoint key collisions
  rawBody: string,
  run: () => Promise<{ status: number; body: T }>
) {
  const reqHash = crypto.createHash("sha256").update(rawBody).digest("hex");
  const now = new Date();
  const leaseCutoff = new Date(now.getTime() - 2 * 60 * 1000);

  let [claimed] = await db
    .insert(idempotencyKeys)
    .values({ key, userId, routeScope, requestHash: reqHash, status: "in_progress", updatedAt: now })
    .onConflictDoNothing()
    .returning();

  if (!claimed) {
    // Reclaim expired in_progress lease if a previous worker crashed mid-flight
    [claimed] = await db
      .update(idempotencyKeys)
      .set({ updatedAt: now })
      .where(
        and(
          eq(idempotencyKeys.key, key),
          eq(idempotencyKeys.userId, userId),
          eq(idempotencyKeys.routeScope, routeScope),
          eq(idempotencyKeys.requestHash, reqHash),
          eq(idempotencyKeys.status, "in_progress"),
          lt(idempotencyKeys.updatedAt, leaseCutoff)
        )
      )
      .returning();
  }

  if (!claimed) {
    const existing = await db.query.idempotencyKeys.findFirst({
      where: and(
        eq(idempotencyKeys.key, key),
        eq(idempotencyKeys.userId, userId),
        eq(idempotencyKeys.routeScope, routeScope)
      )
    });
    if (!existing) throw new ConflictError("Idempotency scope mismatch");
    if (existing.requestHash !== reqHash) {
      throw new UnprocessableError("Idempotency-Key reused with different request payload");
    }
    if (existing.status === "in_progress") {
      throw new ConflictError("Concurrent request with same Idempotency-Key is in progress");
    }
    return { status: existing.responseStatus, body: existing.responseBody as T };
  }

  try {
    const result = await run();
    await db
      .update(idempotencyKeys)
      .set({ status: "completed", responseStatus: result.status, responseBody: result.body, updatedAt: new Date() })
      .where(and(eq(idempotencyKeys.key, key), eq(idempotencyKeys.userId, userId), eq(idempotencyKeys.routeScope, routeScope)));
    return result;
  } catch (err) {
    await db
      .delete(idempotencyKeys)
      .where(
        and(
          eq(idempotencyKeys.key, key),
          eq(idempotencyKeys.userId, userId),
          eq(idempotencyKeys.routeScope, routeScope),
          eq(idempotencyKeys.status, "in_progress")
        )
      );
    throw err;
  }
}
```

### C. Full-Jitter Exponential Backoff + Retry Budget
```ts
export class RetryBudget {
  private attempts = 0;
  private retries = 0;
  constructor(private readonly maxRetryRatio = 0.2, private readonly minAllowance = 10) {}

  recordAttempt() { this.attempts++; }
  canRetry(): boolean {
    return this.retries < this.minAllowance || (this.retries / Math.max(1, this.attempts)) < this.maxRetryRatio;
  }
  recordRetry() { this.retries++; }
}

export async function retryWithFullJitter<T>(
  fn: () => Promise<T>,
  budget: RetryBudget,
  maxAttempts = 4,
  baseMs = 100,
  capMs = 5000
): Promise<T> {
  budget.recordAttempt();
  for (let attempt = 0; attempt < maxAttempts; attempt++) {
    try {
      return await fn();
    } catch (err) {
      const isLast = attempt === maxAttempts - 1;
      if (isLast || !isRetryable(err) || !budget.canRetry()) throw err;
      budget.recordRetry();
      const maxDelay = Math.min(capMs, baseMs * Math.pow(2, attempt));
      const sleepMs = Math.floor(Math.random() * maxDelay); // Full Jitter
      await new Promise((r) => setTimeout(r, sleepMs));
    }
  }
  throw new Error("Unreachable");
}
```

### D. Fencing Tokens, Sagas, Load Shedding & 12-Factor Drain
- **Fencing Tokens**: Lock service issues a strictly monotonic `fencing_token` (`BIGINT` sequence/epoch) on acquire. Downstream DB/storage enforces `WHERE fencing_token < $incoming_token` (or rejects writes with `stale_token <= last_seen_token`) so stalled expired lock holders cannot corrupt newer state!
- **Sagas (Compensating Workflows)**: Never rely on distributed 2PC across HTTP services. Model multi-step workflows as an explicit state machine where every forward step before the *pivot transaction* has an idempotent **compensating action** (`reserve_inventory` -> `release_inventory`), persisted in a durable workflow log.
- **Bounded Queues & Adaptive Load Shedding**: Bound worker queues; shed excess traffic early with `HTTP 429` or `503` + `Retry-After` (and consider LIFO queue ordering when latency exceeds deadline so fresh requests succeed instead of timing out every request in a deep FIFO backlog).
- **12-Factor `SIGTERM` Graceful Drain**: On `SIGTERM`: (1) flip `/readyz` to `503`, (2) wait `5-10s` (or use Kubernetes `preStop`) so load balancers stop sending new connections, (3) `server.close()` and await in-flight requests within deadline, (4) flush telemetry/outbox and close DB/Redis pools cleanly.

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Transactional Outbox / CDC**: Zero non-atomic dual-writes between DB and message brokers/webhooks.
- [ ] **Idempotent Mutations**: Payment, booking, and creation endpoints require `Idempotency-Key` with payload hash verification and concurrent in-flight protection.
- [ ] **Full Jitter + Retry Budgets**: All network retries use randomized full jitter, retry only safe/idempotent or transient errors, and respect a global retry budget (`<=20%`).
- [ ] **Fencing Tokens on Distributed Locks**: Storage/DB rejects writes from stale lock epochs rather than trusting client lease timers.
- [ ] **Bounded Queues & Load Shedding**: Worker queues have hard max depth; overload returns `429`/`503` with `Retry-After`.
- [ ] **Graceful Drain**: `SIGTERM` stops readiness, drains active requests, and closes pools cleanly before exit.

---

## 4. Verification & Ecosystem Tools

- **Chaos & Fault Injection**: Toxiproxy (latency/drop/reset simulation), Jepsen/Maelstrom concepts, Kubernetes pod-kill rollout testing under `k6` / `hey` load.
- **Durable Workflows & CDC**: Temporal, Inngest, DBOS, Trigger.dev, Debezium + Kafka Connect.
- **Reference Standards**: AWS Architecture Blog (*Exponential Backoff And Jitter*), Martin Kleppmann (*Designing Data-Intensive Applications* — Fencing Tokens & Sagas), 12-Factor App (*Disposability*).
