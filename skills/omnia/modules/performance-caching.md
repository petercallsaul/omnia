# Performance, Distributed Caching & Web Cache Security

Load this module whenever adding in-memory or Redis/CDN caching, preventing stampedes, configuring HTTP `Cache-Control` / `Vary` headers, optimizing client bundle trees, or fixing main-thread INP bottlenecks.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Cross-Tenant Data Leak Inside Naive `singleflight` / Shared Caches**:
   - Coalescing concurrent requests under an incomplete cache key (e.g. `product:42` or `/api/dashboard` without `tenantId`, `host`, `locale`, `currency`, and `authRole/tier`) serves Tenant A's private data to Tenant B during concurrent cache misses!
2. **Cache Stampede / Thundering Herd Collapse**:
   - When a hot cache key expires simultaneously across 500 app requests, all 500 miss and hammer the database at once, cascading into pool exhaustion and outage.
3. **Web Cache Poisoning via Unkeyed Headers & `Vary` Explosions**:
   - Allowing a CDN or reverse proxy to cache responses whose HTML/links depend on unkeyed headers (`X-Forwarded-Host`, `X-Original-URL`, `X-Rewrite-URL`) lets an attacker poison the cached URL for every subsequent visitor! Conversely, setting `Vary: User-Agent` or `Vary: Cookie` on public CDN assets destroys cache hit ratios completely.
4. **BREACH Compression Side-Channel Vulnerability**:
   - Returning HTTP-compressed (`gzip` / `br`) responses that reflect user/attacker-controlled input (query params, search echo) in the same body as static secrets (CSRF tokens, session tokens) lets attackers recover secrets byte-by-byte via ciphertext length differences.
5. **Client Barrel Imports & Synchronous Blocking Transforms**:
   - Importing `import { Check } from "lucide-react"` or `import { debounce } from "lodash"` without tree-shaking / `optimizePackageImports` drags megabytes into client JS bundles; running `await req.arrayBuffer()` / `JSON.stringify` over huge payloads buffers entire multi-MB payloads in RAM instead of streaming.
6. **Main-Thread Long Tasks (>50ms) Tanking INP**:
   - Processing large client-side filter/sort loops or hydration work synchronously blocks input responsiveness past the `200ms` INP budget.

---

## 2. Production Code Guardrails & Reference Snippets

### A. Tenant-Scoped `singleflight` + Probabilistic Early Expiration (XFetch) + Jitter
```ts
import crypto from "node:crypto";

interface CacheEnvelope<T> {
  value: T | null; // Explicit null represents negative-cached 404/miss
  deltaMs: number; // Computation duration for XFetch
  expiresAtMs: number;
}

const inflight = new Map<string, Promise<unknown>>();

function buildScopedKey(parts: {
  namespace: string;
  tenantId: string;
  host: string;
  locale: string;
  authTier: string;
  resourceId: string;
}): string {
  // Always hash or canonicalize full isolation context into the coalescing/cache key
  const raw = `${parts.namespace}|${parts.tenantId}|${parts.host}|${parts.locale}|${parts.authTier}|${parts.resourceId}`;
  return crypto.createHash("sha256").update(raw).digest("hex");
}

// XFetch probabilistic early recomputation: currentTime - delta * beta * ln(rand()) >= expiry
function shouldEarlyRefresh(nowMs: number, entry: CacheEnvelope<unknown>, beta = 1.0): boolean {
  const rand = Math.max(Number.MIN_VALUE, Math.random());
  const xfetchThreshold = nowMs - entry.deltaMs * beta * Math.log(rand);
  return xfetchThreshold >= entry.expiresAtMs;
}

export async function getCachedWithStampedeProtection<T>(
  scope: Parameters<typeof buildScopedKey>[0],
  ttlMs: number,
  loader: () => Promise<T | null>
): Promise<T | null> {
  const key = buildScopedKey(scope);
  const nowMs = Date.now();
  const cached = await cacheStore.get<CacheEnvelope<T>>(key);

  if (cached && nowMs < cached.expiresAtMs && !shouldEarlyRefresh(nowMs, cached)) {
    return cached.value;
  }

  const active = inflight.get(key) as Promise<T | null> | undefined;
  if (active) return active;

  const promise = (async () => {
    const start = performance.now();
    const val = await loader();
    const deltaMs = Math.max(1, performance.now() - start);
    // Short TTL (e.g. 15-30s) for negative cache misses; jitter +/-10% on normal TTLs
    const baseTtl = val === null ? Math.min(ttlMs, 30_000) : ttlMs;
    const jitteredTtl = Math.floor(baseTtl * (0.9 + Math.random() * 0.2));
    await cacheStore.set(key, { value: val, deltaMs, expiresAtMs: Date.now() + jitteredTtl }, jitteredTtl);
    return val;
  })().finally(() => inflight.delete(key));

  inflight.set(key, promise);
  return promise;
}
```

### B. Web Cache Poisoning & BREACH Defenses
- **Edge Header Sanitization**: Strip or ignore `X-Forwarded-Host`, `X-Host`, `X-Original-URL`, `X-Rewrite-URL` unless explicitly from a trusted reverse proxy and included in the CDN cache key.
- **Minimal `Vary` Discipline**: Keep public cacheable responses to `Vary: Accept-Encoding` (or explicit version/API headers). Never put `Cookie` or `User-Agent` in `Vary` on public endpoints; mark user-specific responses strictly `Cache-Control: private, no-store`!
- **BREACH Defense**: Keep CSRF tokens per-request randomized (masked XOR pad), or serve secret-bearing HTML without HTTP body compression / without echoing attacker query parameters into the same compressed body.

### C. Client Bundles, Streaming & `scheduler.yield()` for `<200ms` INP
```ts
// Yield cleanly back to browser input/paint queue during heavy client loops
export async function yieldToMain(): Promise<void> {
  const globalSched = (globalThis as { scheduler?: { yield?: () => Promise<void> } }).scheduler;
  if (typeof globalSched?.yield === "function") {
    await globalSched.yield();
    return;
  }
  await new Promise<void>((resolve) => setTimeout(resolve, 0));
}
```
- **Direct Imports**: Import specific icons/functions or enable bundler `optimizePackageImports`; lazy-load heavy charts/editors via dynamic `import()`.
- **Streaming**: Use `TransformStream` / Node `pipeline()` for large CSV/JSON/media responses rather than buffering entire responses in memory.

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Full Context Keying**: Cache and `singleflight` keys include tenant, host, locale, and auth/tier scope so zero cross-tenant bleed can occur.
- [ ] **Stampede & Negative Caching**: Hot keys protected by `singleflight` + XFetch early refresh + randomized TTL jitter + short-TTL negative caching for missing keys.
- [ ] **Cache Poisoning & BREACH**: Unkeyed forwarding headers stripped; user-private endpoints use `Cache-Control: private, no-store`; `Vary` minimal; CSRF/secrets protected from BREACH reflection+compression.
- [ ] **Bundle & Main Thread**: Zero unshaken barrel imports; heavy UI routes dynamically split; long client tasks chunked via `scheduler.yield()` (`INP <= 200ms`); large server payloads streamed.

---

## 4. Verification & Ecosystem Tools

- **Web & Cache Analysis**: Chrome DevTools Performance trace (Long Animation Frames / LoAFs), `web-vitals` (`onINP`), `@next/bundle-analyzer` / `rollup-plugin-visualizer`, `curl -I` cache header inspection (`Age`, `X-Cache`, `Vary`).
- **Load & Stampede Testing**: `k6` synchronized burst tests on expiring cache keys; PortSwigger Param Miner / cache-poisoning header checks.
- **Reference Standards**: Vattani et al. (*Optimal Probabilistic Cache Stampede Prevention* — XFetch), PortSwigger Web Cache Poisoning, BREACH Paper, Chrome `scheduler.yield()` docs.
