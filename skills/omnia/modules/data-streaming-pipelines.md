# Data Engineering, Kafka & Streaming Pipelines

Load this module whenever building Kafka producers/consumers, stream processing (Flink/Kafka Streams/Spark), warehouse ingestion sinks, schema evolutions, or event-time window aggregations.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Duplicate Sink Rows on At-Least-Once Replays**:
   - Assuming Kafka consumers never redeliver messages and running blind `INSERT INTO warehouse_events` creates duplicate billing, metric, and analytical rows on every consumer restart or rebalance!
2. **Consumer Rebalance Storms From Slow Batches (`max.poll.interval.ms`)**:
   - Fetching 500 records per `poll()` and taking 7 minutes to process them when `max.poll.interval.ms` defaults to `300s` causes the Kafka broker to assume the consumer died, evicting it and triggering cluster-wide stop-the-world rebalances!
3. **Poison-Pill Crash Loops & Per-Key Reordering on Async Retry**:
   - Crashing the entire consumer loop on a single malformed message blocks an entire partition indefinitely; conversely, pushing a failed message for `key=user_42` into an arbitrary delayed retry topic while continuing to consume *newer* `user_42` updates out-of-order overwrites newer state with stale data!
4. **Breaking Schema Registry Upgrades**:
   - Deploying a producer with a new required field or renamed column under `BACKWARD` compatibility before consumers upgrade, or removing fields under `FORWARD` compatibility before consumers stop reading them, crashes deserialization across the pipeline.
5. **Processing-Time Window Corruption on Late / Replayed Events**:
   - Aggregating windows using `wall-clock processing time` instead of **Event Time + Watermarks + Allowed Lateness** misclassifies backfilled or mobile-offline delayed events into the wrong day/hour bucket.

---

## 2. Production Code Guardrails & Reference Snippets

### A. Idempotent Producers, `read_committed` Consumers & Rebalance Stability
```properties
# Producer: prevent duplicate broker writes & out-of-order retries on partition
acks=all
enable.idempotence=true
retries=2147483647
max.in.flight.requests.per.connection=5
compression.type=zstd

# Consumer: ignore aborted transactional writes; prevent stop-the-world rebalances
isolation.level=read_committed
enable.auto.commit=false
partition.assignment.strategy=org.apache.kafka.clients.consumer.CooperativeStickyAssignor
# Set group.instance.id per pod/container (K8s StatefulSet) for static membership across brief restarts
# Cap max.poll.records so worst-case batch duration is < 50% of max.poll.interval.ms
max.poll.records=100
max.poll.interval.ms=300000
```
- **Commit Discipline**: Commit offsets ONLY *after* the downstream sink write/flush succeeds!

### B. Idempotent Sink Upserts (`MERGE INTO` / `ON CONFLICT DO UPDATE`)
```sql
-- Warehouse / Postgres sink upsert keyed by deterministic event_id + version guard
INSERT INTO user_account_snapshots (account_id, balance_cents, event_seq, last_event_id, updated_at)
VALUES ($1, $2, $3, $4, $5)
ON CONFLICT (account_id) DO UPDATE
SET balance_cents = EXCLUDED.balance_cents,
    event_seq     = EXCLUDED.event_seq,
    last_event_id = EXCLUDED.last_event_id,
    updated_at    = EXCLUDED.updated_at
WHERE user_account_snapshots.event_seq < EXCLUDED.event_seq; -- Prevents stale out-of-order overwrite!
```

### C. Poison-Pill DLQ Routing + Per-Key Ordering Preservation
- **Non-Retryable Poison Pills** (deserialization failure, invalid schema, permanent validation error): route immediately to `<topic>.dlq` preserving original key, partition, offset, headers, and error stack, then commit offset so healthy records continue flowing.
- **Retryable Transient Failures With Per-Key Ordering**: Either pause the partition / pause per-key in-flight queue until key `k` succeeds (or fails over to DLQ), OR enforce monotonic `event_seq` version guards at every downstream sink so delayed retries cannot regress newer state!

### D. Schema Registry Compatibility & Rollout Order
| Mode | Allowed Change | Mandatory Deploy Order |
| :--- | :--- | :--- |
| **`BACKWARD`** *(default)* | Delete fields; add **optional** fields with defaults | **Upgrade Consumers FIRST**, then Producers |
| **`FORWARD`** | Add fields; delete **optional** fields | **Upgrade Producers FIRST**, then Consumers |
| **`FULL`** | Only add/delete **optional** fields with defaults | Either order safe (still prefer `*_TRANSITIVE`) |

- Prefer **`BACKWARD_TRANSITIVE` / `FULL_TRANSITIVE`** so new consumers can read *every* historical schema version in Kafka retention/S3 archives, not just `version - 1`.

### E. Event Time, Watermarks & Allowed Lateness
- Extract timestamps from the immutable **event creation timestamp** (`occurred_at`), never `Date.now()` at consumer arrival.
- Advance watermarks via bounded-out-of-orderness (`max_event_time - max_lateness`), configure explicit `allowed_lateness` for delayed mobile/edge telemetry, and route post-watermark arrivals to a side-output late-events topic/reconciliation table rather than silently corrupting closed windows.

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Producer & Consumer Safety**: `enable.idempotence=true`, `acks=all`, `isolation.level=read_committed`, manual offset commit strictly after durable sink commit.
- [ ] **Sink Idempotency**: Every sink uses `MERGE INTO` / `ON CONFLICT` keyed by deterministic event ID with monotonic sequence guard (`old.seq < new.seq`).
- [ ] **Rebalance Hygiene**: `CooperativeStickyAssignor`, bounded `max.poll.records` safely below `max.poll.interval.ms`, static `group.instance.id` where pods persist identity.
- [ ] **Poison Pills & Ordering**: Non-retryable messages route to DLQ with full provenance headers; transient retries preserve per-key ordering or sequence guards.
- [ ] **Schema & Event Time**: Transitive compatibility verified in Schema Registry with correct producer/consumer deploy order; aggregations use Event Time watermarks + late-data side output.

---

## 4. Verification & Ecosystem Tools

- **Schema & Pipeline Testing**: Confluent Schema Registry compatibility API checks in CI, `testcontainers` Kafka/Redpanda integration tests, `kcat` / `rpk` partition lag & DLQ inspection.
- **Streaming Engines**: Apache Flink (Checkpoints + Savepoints + Watermark lag metrics), Kafka Streams, dbt incremental `merge` models.
- **Reference Standards**: Kleppmann *Designing Data-Intensive Applications* (Stream Processing), Confluent Schema Evolution Docs, Apache Flink Event Time & Watermarks.
