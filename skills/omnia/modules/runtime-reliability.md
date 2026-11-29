# Multi-Language Runtime Reliability & Browser Quirk Defense

Load this module alongside [engineering-reliability](../../engineering-reliability/SKILL.md) whenever writing async concurrency in TypeScript/Node.js, Python, Go, or Rust, implementing browser storage/realtime channels, or using timers/clocks/filesystems.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Wall-Clock Time for Durations / Timeouts (Cloudflare 2017 RRDNS Post-Mortem)**:
   - Cloudflare suffered a major DNS outage on Jan 1, 2017 because Go's wall-clock `time.Now()` went backward on a leap second (`t2.Sub(t1) < 0` in pre-monotonic Go 1.8), panicking on a negative random range. Wall clocks jump backward/forward on NTP sync, DST, and leap seconds.
   - **Rule**: ALWAYS use monotonic clocks (`performance.now()`, `process.hrtime.bigint()`, Python `time.monotonic()`, Go `time.Since()` monotonic component, Rust `std::time::Instant`) for timeouts, TTLs, rate limits, and elapsed durations.
2. **IEEE-754 Float Money & Naive Date Strings**:
   - `Math.round(1.005 * 100) === 100` (off by 1 cent!), and `new Date("01/02/2025")` or `new Date("2025-02-30")` fails on Safari or silently rolls into March.
3. **Safari ITP 7-Day Storage Cap & `IndexedDB` Upgrade Deadlock**:
   - Safari Intelligent Tracking Prevention (ITP) purges ALL script-writable storage (`localStorage`, `IndexedDB`, Cache Storage) after 7 days of no user interaction on that origin! Storing auth/entitlement state only in client storage causes silent logouts/data loss. Meanwhile, forgetting `db.onversionchange = () => db.close()` deadlocks other browser tabs attempting `IndexedDB` schema upgrades (`onblocked`).
4. **Python `asyncio` Fire-and-Forget GC Loss & Event Loop Starvation**:
   - Calling `asyncio.create_task(coro())` without keeping a strong reference lets Python's garbage collector cancel/destroy the running task mid-flight! Calling synchronous `requests.get()` or `time.sleep()` inside `async def` freezes the entire event loop.
5. **Go `http.DefaultClient` Leak & Missing `Body.Close()`**:
   - `http.DefaultClient` and `http.Get()` have **zero timeout**, leaking goroutines and sockets forever when a peer hangs! Forgetting `defer resp.Body.Close()` (or ignoring `go test -race`) leaks file descriptors and masks data races.
6. **Rust Tokio `select!` Cancel-Safety & Blocking `std::sync::Mutex` Across `.await`**:
   - Holding a `std::sync::MutexGuard` across `.await` fails compilation or deadlocks the Tokio executor; dropping a non-cancel-safe future (like a buffered framed writer or multi-read future) inside a `tokio::select!` loop silently discards partial bytes!
7. **Cascading Downstream Hang (Missing Circuit Breakers & Bulkheads)**:
   - Without per-dependency timeouts, bulkheads (bounded concurrency semaphores), and circuit breakers, one slow downstream API exhausts all worker threads/connections across unrelated endpoints.

---

## 2. Production Code Guardrails & Reference Snippets

### A. Browser Cross-Tab Coordination, Safari ITP & Realtime Reconnects
```ts
// 1. IndexedDB upgrade safety: close stale connection immediately when another tab upgrades
export function openSafeDatabase(name: string, version: number, onUpgrade: (db: IDBDatabase) => void): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(name, version);
    req.onupgradeneeded = () => onUpgrade(req.result);
    req.onsuccess = () => {
      const db = req.result;
      db.onversionchange = () => {
        db.close(); // Unblocks upgrading tab cleanly
      };
      resolve(db);
    };
    req.onerror = () => reject(req.error);
  });
}

// 2. Single-tab WebSocket/SSE leader via Web Locks API + BroadcastChannel
export async function startLeaderRealtime(channelName: string, onEvent: (data: unknown) => void) {
  const bc = new BroadcastChannel(channelName);
  bc.onmessage = (e) => onEvent(e.data);

  if ("locks" in navigator) {
    void navigator.locks.request(`${channelName}:leader`, async () => {
      // Only ONE tab holds this lock until closed/crashed; runs SSE with Last-Event-ID + jittered reconnect
      await runSseWithBackoff((msg) => {
        onEvent(msg);
        bc.postMessage(msg);
      });
    });
  }
}
```
- **SSE `Last-Event-ID` & Jittered WebSocket Reconnect**: Always emit monotonic `id:` fields on SSE events so browser reconnect automatically sends `Last-Event-ID` for missed-event replay; for WebSockets, reconnect with full-jitter backoff (`rand(0, min(30_000, 500 * 2**attempt))`) + client/server heartbeat pings so half-open NAT connections are detected quickly.

### B. Node.js Streams (`pipeline`), Timeouts & Monotonic Clocks
```ts
import { pipeline } from "node:stream/promises";
import { createReadStream, createWriteStream } from "node:fs";

// Composed timeout + caller abort signal without hung fetches
export async function fetchWithTimeout(url: string, callerSignal?: AbortSignal, timeoutMs = 5000) {
  const timeoutSignal = AbortSignal.timeout(timeoutMs);
  const signal = callerSignal ? AbortSignal.any([callerSignal, timeoutSignal]) : timeoutSignal;
  return await fetch(url, { signal });
}

// Stream pipeline guarantees backpressure and destroys both streams on failure
export async function copyFileStreamed(src: string, dest: string) {
  await pipeline(createReadStream(src), createWriteStream(dest));
}

// Monotonic elapsed measurement (immune to NTP/leap-second backward clock jumps)
const startNs = process.hrtime.bigint();
// ... work ...
const elapsedMs = Number(process.hrtime.bigint() - startNs) / 1_000_000;
```

### C. Python `asyncio` Strong Refs, `TaskGroup` & `to_thread`
```python
import asyncio
import time

_background_tasks: set[asyncio.Task[object]] = set()

def spawn_background(coro) -> asyncio.Task[object]:
    task = asyncio.create_task(coro)
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)  # Prevents GC before completion
    return task

async def process_batch(items: list[str]) -> list[str]:
    start = time.monotonic()  # Never time.time() for durations
    results: list[str] = []
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(asyncio.to_thread(blocking_parse, item)) for item in items]
    for t in tasks:
        results.append(t.result())
    _elapsed = time.monotonic() - start
    return results
```

### D. Go Explicit `http.Client` Timeouts & `Body.Close()`
```go
package netclient

import (
	"context"
	"io"
	"net/http"
	"time"
)

// NEVER use http.DefaultClient (zero timeout leaks goroutines forever)
var SafeClient = &http.Client{
	Timeout: 10 * time.Second,
	Transport: &http.Transport{
		MaxIdleConns:          100,
		IdleConnTimeout:       90 * time.Second,
		TLSHandshakeTimeout:   5 * time.Second,
		ResponseHeaderTimeout: 5 * time.Second,
	},
}

func FetchLimited(ctx context.Context, url string) ([]byte, error) {
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)
	if err != nil {
		return nil, err
	}
	resp, err := SafeClient.Do(req)
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()
	return io.ReadAll(io.LimitReader(resp.Body, 4<<20)) // Cap response size to prevent OOM
}
```

### E. Rust Tokio `select!` Cancel Safety, Mutex Discipline & Bulkhead/Circuit Breaker
```rust
use std::sync::Mutex;
use std::time::Instant;

// 1. Scope std::sync::Mutex strictly so the guard is dropped BEFORE any .await
async fn record_and_send(state: &Mutex<u64>, tx: &tokio::sync::mpsc::Sender<u64>) {
    let seq = {
        let mut guard = state.lock().expect("poisoned");
        *guard += 1;
        *guard
    }; // MutexGuard dropped here; never held across .await
    let _ = tx.send(seq).await;
}

// 2. Pin non-cancel-safe sleep or channels outside loop in tokio::select!
async fn run_with_deadline(mut rx: tokio::sync::mpsc::Receiver<String>) {
    let start = Instant::now(); // Monotonic clock
    let sleep = tokio::time::sleep(std::time::Duration::from_secs(5));
    tokio::pin!(sleep);
    loop {
        tokio::select! {
            _ = &mut sleep => break,
            msg = rx.recv() => match msg {
                Some(_m) => { /* process */ }
                None => break,
            }
        }
    }
    let _elapsed = start.elapsed();
}
```
- **Circuit Breakers & Bulkheads**: Wrap each external integration in a bounded semaphore/pool (**Bulkhead**) so one slow upstream cannot consume all worker slots, paired with a **Circuit Breaker** (`Closed -> Open` after threshold failure rate, `Half-Open` single probe after cooldown).

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Exact Money & Strict Dates**: `MonetaryMath` string parser + integer cents/bps (`toCents("1.005") === 101`); strict ISO 8601 regex with calendar rollover check.
- [ ] **Monotonic Clocks**: Zero wall-clock (`Date.now()`, `time.time()`) duration/timeout/TTL arithmetic.
- [ ] **Browser Resilience**: Critical auth/app data persisted server-side (not Safari ITP-vulnerable `localStorage` alone); `IndexedDB` handles `onversionchange`; multi-tab coordination via `navigator.locks` + `BroadcastChannel`.
- [ ] **Runtime Hygiene**: Node uses `AbortSignal.timeout`/`pipeline()` and re-entrancy-safe `SIGTERM` drain; Python retains `create_task` refs + uses `TaskGroup`/`to_thread`; Go avoids `http.DefaultClient` + closes response bodies; Rust avoids `std::sync::Mutex` across `.await` + uses cancel-safe `select!`.
- [ ] **Fault Containment**: Every external network call has explicit timeout, response byte limit, bulkhead concurrency cap, and circuit breaker / full-jitter retry.

---

## 4. Verification & Ecosystem Tools

- **JS / TS / Node**: Node `--test`, Vitest, `eslint-plugin-n`, Playwright offline/reconnect simulation.
- **Python**: `pytest-asyncio`, `ruff` (`ASYNC`, `RUF006` dangling `create_task` check!), `mypy --strict`.
- **Go**: `go test -race ./...`, `golangci-lint` (`bodyclose`, `noctx`, `gosec`), `goleak`.
- **Rust**: `cargo clippy -- -D warnings`, `tokio-console`, `loom` concurrency permutation testing.
- **Windows / Filesystem**: [engineering-reliability](../../engineering-reliability/SKILL.md) Windows lock retry & reserved name sanitizer tests.
