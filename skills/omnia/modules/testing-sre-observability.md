# Testing Strategy, SRE Alerting & OpenTelemetry Observability

Load this module whenever designing monitoring/alerting rules, structured logging, distributed tracing, SLO error budgets, integration tests, end-to-end tests, or API contract tests.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Metric Cardinality Explosion OOM-Crashing Telemetry**:
   - Attaching unbounded high-cardinality labels (`user_id`, `request_id`, `email`, raw URL path `/orders/12345`) to Prometheus/OpenTelemetry metrics creates millions of unique time series and crashes Prometheus/OTel collectors!
   - **Rule**: Metric labels MUST come from a small bounded enum (`route_template: "/orders/:id"`, `status_class: "5xx"`, `method: "POST"`). Put high-cardinality IDs (`user_id`, `order_id`, `trace_id`) onto **Trace Spans** and **Structured Logs**!
2. **Noisy Threshold Alerts (CPU > 80%) Instead of SLO Burn-Rate Alerts**:
   - Paging on-call at 3 AM because CPU spiked to 85% while zero user requests failed causes alert fatigue; conversely, waiting until a 30-day error budget is 100% exhausted catches slow outages far too late.
3. **Mocked-Database Unit Tests Passing While Prod SQL Fails**:
   - Stubbing Prisma/Drizzle/SQLAlchemy with in-memory JS/dict mocks misses constraint violations, RLS policies, SQL syntax errors, index deadlocks, transaction isolation bugs, and migration drift.
4. **Flaky E2E Tests Using `waitForTimeout()` & Brittle CSS Selectors**:
   - Sleeping arbitrary `await page.waitForTimeout(2000)` makes suites both slow and flaky under CI CPU variance; selecting `.btn-primary > div:nth-child(2)` breaks on harmless styling edits instead of testing real accessible semantics.
5. **Unredacted Secrets/PII in Logs & Missing Trace Context Propagation**:
   - Dumping raw `req.headers` (`Authorization`, `Cookie`) or `req.body` (`password`, `token`, `ssn`) into stdout logs creates compliance breaches; failing to propagate W3C `traceparent` across HTTP clients and queue messages breaks end-to-end trace correlation.
6. **No Exception Tracking SDK or Exposed Public Source Maps**:
   - Relying solely on scrolling raw server stdout misses silent client-side crashes, release regressions, and grouped error frequency; conversely, serving `.js.map` files publicly exposes proprietary source code instead of uploading them privately to an error tracker.

---

## 2. Production Code Guardrails & Reference Snippets

### A. Wide Structured Redacted Logs + W3C `traceparent` + Bounded Metric Labels
Emit one rich canonical log line per request with explicit secret redaction and OTel trace correlation:
```ts
import pino from "pino";
import { trace, context, metrics } from "@opentelemetry/api";

export const logger = pino({
  redact: {
    paths: [
      "req.headers.authorization",
      "req.headers.cookie",
      "*.password",
      "*.token",
      "*.secret",
      "*.apiKey"
    ],
    censor: "[REDACTED]"
  },
  mixin() {
    const span = trace.getSpan(context.active());
    const sc = span?.spanContext();
    return sc ? { trace_id: sc.traceId, span_id: sc.spanId } : {};
  }
});

// High-cardinality IDs go on span attributes; bounded route template goes on metric labels!
const meter = metrics.getMeter("api");
const httpDuration = meter.createHistogram("http.server.request.duration");

export function recordHttpTelemetry(routeTemplate: string, statusCode: number, durationMs: number, tenantId: string) {
  trace.getActiveSpan()?.setAttributes({ "app.tenant_id": tenantId }); // High-cardinality OK on spans
  httpDuration.record(durationMs, {
    "http.route": routeTemplate,                 // Bounded template, NEVER /users/uuid
    "http.response.status_code": Math.floor(statusCode / 100) * 100
  });
}
```
- **Context Propagation**: Configure HTTP/gRPC and queue producers/consumers to inject and extract W3C **`traceparent`** / `tracestate` headers automatically.

### B. Google SRE Multi-Window Multi-Burn-Rate SLO Alerts
For a `99.9%` availability SLO (`0.1%` error budget over 30 days = `720h`):
- **Page (Critical — Fast Burn)**: 2% of 30-day budget consumed in `1h` (**14.4x** burn rate) **AND** `5m` short window also >= `14.4x` (prevents paging on brief resolved spikes).
- **Page (Critical — Medium Burn)**: 5% of budget consumed in `6h` (**6x** burn rate) **AND** `30m` short window >= `6x`.
- **Ticket (Low-Urgency — Slow Burn)**: 10% of budget consumed in `3d` (**1x** burn rate) **AND** `6h` short window >= `1x`.

### C. Real Database Integration Tests (Testcontainers) + Web-First Playwright
```ts
// Integration test against real Postgres (constraints, RLS, transactions) via Testcontainers
import { PostgreSqlContainer } from "@testcontainers/postgresql";

let container: StartedPostgreSqlContainer;
beforeAll(async () => {
  container = await new PostgreSqlContainer("postgres:16-alpine").start();
  await runMigrations(container.getConnectionUri());
}, 60_000);
afterAll(async () => {
  await container.stop();
});
```
```ts
// Playwright: web-first auto-retrying semantic locators, zero waitForTimeout()
await page.getByRole("textbox", { name: "Email" }).fill("user@example.com");
await page.getByRole("button", { name: "Save settings" }).click();
await expect(page.getByRole("status")).toHaveText("Settings saved");
```

### D. Consumer-Driven Contract Testing
Validate producer/consumer boundaries using shared OpenAPI / JSON Schema / Zod contracts or Pact broker verification in CI so breaking field renames or enum removals fail PR checks before hitting staging.

### E. Client & Server Error Tracking (Release-Tagged + Private Source Maps)
- Wire a dedicated exception tracker (e.g., Sentry, GlitchTip, Bugsnag) on both **client and server** runtimes to capture unhandled exceptions, React Error Boundary crashes, and API `5xx` errors with deduplicated issue grouping.
- Tag every event with immutable `release` (Git commit SHA) and `environment` (`staging`/`production`) so regressions pinpoint the exact deploy.
- Upload source maps privately in CI and **delete `.map` files from public static/CDN output** (`hidden-source-map` / plugin deletion) so stack traces stay readable without leaking source code.
- Scrub PII/tokens inside the SDK's `beforeSend` hook before transmitting events externally.

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Bounded Metric Cardinality**: Zero `user_id`, `request_id`, email, or raw path parameters in metric labels; high-cardinality context placed on trace spans and redacted JSON logs.
- [ ] **Secret Redaction**: Logger explicitly redacts `authorization`, `cookie`, passwords, API keys, and PII.
- [ ] **Trace Continuity**: W3C `traceparent` propagated across outbound HTTP calls and background job payloads.
- [ ] **Actionable SLO Alerts**: Multi-window multi-burn-rate rules (`14.4x`, `6x`, `1x`) tied to user-visible error budgets rather than noisy raw CPU/memory thresholds.
- [ ] **Exception Tracking & Source Maps**: Client + server error tracking SDK wired with release SHA tags, `beforeSend` PII scrubbing, and private CI source-map upload (zero `.map` files served publicly).
- [ ] **Real Test Pyramid**: SQL/RLS/migration tests run against real Testcontainers DB; Playwright uses accessible semantic locators (`getByRole`, `getByLabel`) with web-first assertions and zero `waitForTimeout`; API changes pass schema/contract checks.

---

## 4. Verification & Ecosystem Tools

- **Telemetry & Alerting**: OpenTelemetry SDKs, Prometheus/PromQL recording rules, Sloth / Pyrra (automated multi-window burn-rate alert generator), Grafana Tempo / Jaeger / Honeycomb.
- **Testing Frameworks**: Testcontainers (`@testcontainers/*`, `testcontainers-python`, `testcontainers-go`), Playwright, Vitest / `node:test`, Pact / `oasdiff`.
- **Reference Standards**: Google SRE Workbook (*Alerting on SLOs*), W3C Trace Context (`traceparent`), OpenTelemetry Semantic Conventions.
