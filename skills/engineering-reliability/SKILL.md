---
name: engineering-reliability
description: "Master engineering reliability and bug defense guide. Use whenever writing, reviewing, or debugging code across frontend, mobile (iOS/Android), desktop (Windows), backend APIs, or databases. Provides production patterns for async race conditions, iOS/Safari quirks, Windows filesystem locking, database N+1 queries, transaction deadlocks, and financial precision math."
---

# Universal Engineering Reliability & Master Bug Defense Guide

This skill provides battle-tested implementation patterns, defensive code recipes, and architectural invariants designed to eliminate the most notorious runtime bugs, concurrency races, platform quirks, and failure modes across Web, iOS, Android, Windows, Node.js, and modern databases.

> **Related Companion Modules**:
> - For multi-language concurrency (Node/Python/Go/Rust), Safari ITP, SSE/WebSockets, and circuit breakers, see [runtime-reliability](../omnia/modules/runtime-reliability.md).
> - For distributed systems, outbox, retries, and fencing tokens, see [systems-concurrency](../omnia/modules/systems-concurrency.md).

---

## 1. Frontend & React Runtime Defense

### A. Async Race Condition Defense (`useRaceConditionSafeSearch`)
In search-as-you-type and paginated views, out-of-order network responses overwrite current state if not cancelled. Keep `fetcher` in a ref to prevent stale closures or infinite effect loops, and check `!controller.signal.aborted` even if a custom fetcher resolves without throwing `AbortError`:
```tsx
import { useEffect, useRef, useState } from "react";

export function useRaceConditionSafeSearch<T>(
  query: string,
  fetcher: (q: string, signal: AbortSignal) => Promise<T[]>
) {
  const [results, setResults] = useState<T[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const fetcherRef = useRef(fetcher);

  useEffect(() => {
    fetcherRef.current = fetcher;
  }, [fetcher]);

  useEffect(() => {
    if (!query.trim()) {
      setResults([]);
      setLoading(false);
      setError(null);
      return;
    }

    const controller = new AbortController();
    setLoading(true);
    setError(null);

    fetcherRef.current(query, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setResults(data);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (!controller.signal.aborted && err?.name !== "AbortError") {
          setError(err instanceof Error ? err : new Error(String(err)));
          setLoading(false);
        }
      });

    // Abort active fetch if query changes or component unmounts
    return () => controller.abort();
  }, [query]);

  return { results, loading, error };
}
```

### B. Stale Closure Prevention
Never read mutable state inside async callbacks or timers without functional updates or `useRef`:
```tsx
// Bad: Captures count = 0 forever if dependencies are omitted
const [count, setCount] = useState(0);
useEffect(() => {
  const id = setInterval(() => {
    setCount(count + 1); // Stale closure bug
  }, 1000);
  return () => clearInterval(id);
}, []);

// Good: Functional state update reads latest value deterministically
useEffect(() => {
  const id = setInterval(() => {
    setCount((prev) => prev + 1);
  }, 1000);
  return () => clearInterval(id);
}, []);
```

### C. Layout Thrashing Prevention
Never interleave DOM geometry reads with writes:
```ts
// Bad: Forces synchronous layout recalculation on every iteration
for (const el of elements) {
  const height = el.offsetHeight; // Read (invalidates layout cache)
  el.style.width = `${height * 2}px`; // Write (forces reflow)
}

// Good: Batch reads first, then batch writes
const heights = elements.map((el) => el.offsetHeight); // Batch read
elements.forEach((el, i) => {
  el.style.width = `${heights[i] * 2}px`; // Batch write
});
```

---

## 2. Mobile & Cross-Browser Invariants (iOS Safari & Android)

### A. Viewport & Input Zoom Defense
```css
/* Prevent iOS Safari 100vh toolbar clipping */
.full-screen-layout {
  min-height: 100vh;
  min-height: 100dvh;
}

/* Prevent iOS Safari auto-zoom on input focus */
@media screen and (max-width: 768px) {
  input, select, textarea {
    font-size: 16px !important;
  }
}

/* Prevent modal overscroll rubber-banding */
.modal-container, .bottom-sheet-drawer {
  overscroll-behavior: contain;
}
```

### B. Strict ISO 8601 Date Parsing
Safari rejects non-standard date strings with slashes (`MM/DD/YYYY`) or space-separated timestamps (`YYYY-MM-DD HH:mm:ss`), and JavaScript `new Date()` silently rolls invalid calendar dates like `2025-02-30` into March. Validate strict ISO 8601 format and verify zero calendar rollover:
```ts
const STRICT_ISO_8601_RE =
  /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2}))?$/;

export function parseSafeDate(dateInput: string | Date): Date {
  if (dateInput instanceof Date) {
    if (Number.isNaN(dateInput.getTime())) {
      throw new Error("Invalid Date instance");
    }
    return dateInput;
  }

  const trimmed = dateInput.trim();
  const match = STRICT_ISO_8601_RE.exec(trimmed);
  if (!match) {
    throw new Error(`Invalid ISO 8601 date: ${dateInput}`);
  }

  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);

  // Verify calendar validity without silent rollover (setUTCFullYear avoids 00xx -> 19xx mapping)
  const calendarCheck = new Date(0);
  calendarCheck.setUTCFullYear(year, month - 1, day);
  if (
    calendarCheck.getUTCFullYear() !== year ||
    calendarCheck.getUTCMonth() !== month - 1 ||
    calendarCheck.getUTCDate() !== day
  ) {
    throw new Error(`Invalid calendar date: ${dateInput}`);
  }

  // Validate time bounds if time component is present
  if (match[4] !== undefined) {
    const hour = Number(match[4]);
    const minute = Number(match[5]);
    const second = Number(match[6]);
    if (hour > 23 || minute > 59 || second > 59) {
      throw new Error(`Invalid ISO 8601 time: ${dateInput}`);
    }
  }

  // Date-only strings parse as UTC midnight deterministically
  const isoString = match[4] !== undefined ? trimmed : `${trimmed}T00:00:00.000Z`;
  const parsed = new Date(isoString);
  if (Number.isNaN(parsed.getTime())) {
    throw new Error(`Unparseable ISO 8601 date: ${dateInput}`);
  }
  return parsed;
}
```

---

## 3. Windows & Cross-Platform Filesystem Defense

### A. Normalized Path Generation
```ts
import path from "node:path";

export function toNormalizedPath(...segments: string[]): string {
  // Resolves on host OS, then explicitly normalizes backslashes to forward slashes
  return path.resolve(...segments).replace(/\\/g, "/");
}
```

### B. Windows File Locking (`EBUSY` / `EPERM` / `EACCES` / `ENOTEMPTY`) Retry Helper
```ts
import fs from "node:fs/promises";

const TRANSIENT_FS_ERRORS = new Set(["EBUSY", "EPERM", "EACCES", "ENOTEMPTY"]);

export async function safeDeleteWithRetry(targetPath: string, retries = 5, delayMs = 150): Promise<void> {
  for (let attempt = 1; attempt <= retries; attempt++) {
    try {
      await fs.rm(targetPath, { recursive: true, force: true });
      return;
    } catch (err: unknown) {
      const code = (err as { code?: string })?.code;
      if (code && TRANSIENT_FS_ERRORS.has(code) && attempt < retries) {
        // Exponential backoff with randomized jitter for Windows indexer/AV file handle release
        const jitter = Math.floor(Math.random() * 50);
        await new Promise((resolve) => setTimeout(resolve, delayMs * Math.pow(2, attempt - 1) + jitter));
        continue;
      }
      throw err;
    }
  }
}
```

### C. Reserved Device Filename Sanitization
Windows prohibits files named `CON`, `PRN`, `AUX`, `NUL`, `COM1-9`, `LPT1-9`:
```ts
const WINDOWS_RESERVED_NAMES = new Set([
  "CON", "PRN", "AUX", "NUL",
  "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
  "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"
]);

export function sanitizeFilename(filename: string): string {
  // Replace control chars and Windows/POSIX illegal filename characters first, then strip trailing dots/spaces
  const cleaned = filename
    .replace(/[\x00-\x1f<>:"/\\|?*]/g, "_")
    .replace(/[. ]+$/, "")
    .trim();
  if (!cleaned || cleaned === "." || cleaned === "..") {
    return "file";
  }
  // Windows treats ANY extension after a reserved stem (e.g. CON.tar.gz or nul .txt) as reserved
  const firstDotIdx = cleaned.indexOf(".");
  const stem = (firstDotIdx === -1 ? cleaned : cleaned.slice(0, firstDotIdx)).trim().toUpperCase();
  if (WINDOWS_RESERVED_NAMES.has(stem)) {
    return `safe_${cleaned}`;
  }
  return cleaned;
}
```

---

## 4. Database, Concurrency & Financial Math

### A. Eliminating N+1 Queries (Eager Loading Pattern)
```ts
// Bad: 1 query for users + N queries for orders inside loop
const users = await db.users.findMany();
const orders = await Promise.all(users.map(u => db.orders.findMany({ where: { userId: u.id } })));

// Good: 1 optimized single round-trip query via eager loading
const usersWithOrders = await db.users.findMany({
  include: {
    orders: true
  }
});
```

### B. Transaction Deadlock Retry Loop with Jitter
```ts
export async function executeTransactionWithRetry<T>(
  txOperation: () => Promise<T>,
  maxRetries = 3,
  baseDelayMs = 100
): Promise<T> {
  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    try {
      return await txOperation();
    } catch (error: any) {
      // P2034: Prisma write conflict or deadlock; 40P01: Postgres deadlock detected
      const isDeadlock = error.code === "P2034" || error.code === "40P01";
      if (isDeadlock && attempt < maxRetries) {
        const jitter = Math.random() * 50;
        const delay = baseDelayMs * Math.pow(2, attempt - 1) + jitter;
        await new Promise((resolve) => setTimeout(resolve, delay));
        continue;
      }
      throw error;
    }
  }
  throw new Error("Transaction failed after maximum retries");
}
```

### C. Financial Decimal Precision (Exact String-Parsed Integer Cents & Basis Points)
Never multiply floats by `100` (`1.005 * 100 === 100.49999999999999`, which rounds to `100` instead of `101`!). Parse decimal strings directly into integer cents and compute discounts in integer basis points (`10000` bps = `100.00%`):
```ts
const DECIMAL_RE = /^([+-])?(?:(\d+)(?:\.(\d*))?|\.(\d+))$/;

export const MonetaryMath = {
  // Parse decimal string (preferred) or finite number to exact integer cents (half-up)
  toCents(amount: string | number): number {
    let raw: string;
    if (typeof amount === "number") {
      if (!Number.isFinite(amount)) {
        throw new Error(`Invalid monetary amount: ${amount}`);
      }
      const str = String(amount);
      raw = /[eE]/.test(str) && Math.abs(amount) < 1 ? amount.toFixed(12) : str;
    } else {
      raw = amount;
    }
    const trimmed = raw.trim();
    const match = DECIMAL_RE.exec(trimmed);
    if (!match) {
      throw new Error(`Invalid monetary amount: ${amount}`);
    }

    const sign = match[1] === "-" ? -1 : 1;
    const wholeStr = match[2] ?? "0";
    const fracStr = match[3] ?? match[4] ?? "";
    const paddedFrac = (fracStr + "000").slice(0, 3);
    const centsDigit = Number(paddedFrac.slice(0, 2));
    const roundDigit = Number(paddedFrac[2]);

    const baseCents = Number(wholeStr) * 100 + centsDigit + (roundDigit >= 5 ? 1 : 0);
    if (!Number.isSafeInteger(baseCents)) {
      throw new Error(`Monetary amount exceeds safe integer range: ${amount}`);
    }
    return baseCents === 0 ? 0 : sign * baseCents;
  },

  toDollarsString(cents: number): string {
    if (!Number.isSafeInteger(cents)) throw new Error("Cents must be a safe integer");
    const sign = cents < 0 ? "-" : "";
    const abs = Math.abs(cents);
    const whole = Math.floor(abs / 100);
    const frac = String(abs % 100).padStart(2, "0");
    return `${sign}${whole}.${frac}`;
  },

  add(centsA: number, centsB: number): number {
    if (!Number.isSafeInteger(centsA) || !Number.isSafeInteger(centsB)) {
      throw new Error("Cents operands must be safe integers");
    }
    const sum = centsA + centsB;
    if (!Number.isSafeInteger(sum)) {
      throw new Error("Cents addition exceeds safe integer range");
    }
    return sum;
  },

  // Apply discount in integer basis points (e.g. 1500 bps = 15.00%) with BigInt half-up rounding
  applyDiscountBps(cents: number, discountBps: number): number {
    if (!Number.isSafeInteger(cents) || !Number.isSafeInteger(discountBps)) {
      throw new Error("Cents and basis points must be safe integers");
    }
    if (discountBps < 0 || discountBps > 10000) {
      throw new Error("discountBps must be between 0 and 10000");
    }
    const numerator = BigInt(cents) * BigInt(10000 - discountBps);
    const sign = numerator < 0n ? -1n : 1n;
    const absNum = numerator < 0n ? -numerator : numerator;
    const rounded = Number(sign * ((absNum + 5000n) / 10000n));
    if (!Number.isSafeInteger(rounded)) {
      throw new Error("Discounted cents exceeds safe integer range");
    }
    return rounded;
  },

  format(cents: number, currency = "USD", locale = "en-US"): string {
    if (!Number.isSafeInteger(cents)) throw new Error("Cents must be a safe integer");
    return new Intl.NumberFormat(locale, { style: "currency", currency }).format(cents / 100);
  }
};
```

### D. Process Crash Containment & Graceful Drain (Re-entrant-Safe + Signal Handling)
Guard against concurrent shutdown invocations, register `SIGTERM` and `SIGINT`, and enforce an `.unref()` deadline timer so hung sockets never wedge process exit:
```ts
export function registerProcessErrorGuards(
  onShutdown: () => Promise<void>,
  drainTimeoutMs = 10_000
) {
  let isShuttingDown = false;

  const shutdown = async (signal: string, exitCode: number) => {
    if (isShuttingDown) return;
    isShuttingDown = true;
    console.error(`Received ${signal}. Draining connections and shutting down.`);

    const forceTimer = setTimeout(() => {
      console.error("Graceful drain timed out. Forcing exit.");
      process.exit(exitCode === 0 ? 1 : exitCode);
    }, drainTimeoutMs);
    forceTimer.unref();

    try {
      await onShutdown();
      clearTimeout(forceTimer);
      process.exit(exitCode);
    } catch (err) {
      console.error("Error during shutdown drain:", err);
      clearTimeout(forceTimer);
      process.exit(1);
    }
  };

  process.on("SIGTERM", () => void shutdown("SIGTERM", 0));
  process.on("SIGINT", () => void shutdown("SIGINT", 0));
  process.on("unhandledRejection", (reason) => {
    console.error("Unhandled Promise Rejection:", reason);
    void shutdown("unhandledRejection", 1);
  });
  process.on("uncaughtException", (error) => {
    console.error("Uncaught Exception:", error);
    void shutdown("uncaughtException", 1);
  });
}
```

---

## 5. Real-User Production Edge Cases

Defend against everyday user actions that break vibe-coded apps in production:

- **Email Case & Whitespace Normalization**: Always run `email.trim().toLowerCase()` before both registration/storage and login/lookup (`User@example.com` must match `user@example.com`).
- **Real Names with Apostrophes & Unicode**: Never break on `O'Neill`, `D'Angelo`, or accented characters; enforce parameterized queries everywhere.
- **iPhone HEIC/HEIF Photo Uploads**: Desktop browsers (Chrome/Firefox) cannot render `.heic` / `.heif` images. Convert HEIC/HEIF uploads server-side (or via client WASM) to JPEG/WebP while preserving EXIF orientation.
- **UTC Storage, Local Display**: Store all dates, bookings, and timestamps in UTC (`toISOString()`), and render them in the user's local timezone via `Intl.DateTimeFormat` or explicit timezone selection.
- **Webhook-First Payment Fulfillment**: Never create orders or grant entitlements only on the client `/success` redirect (users lose signal or close tabs right after paying). Fulfill orders exclusively inside verified, idempotent server-side Stripe webhooks (`checkout.session.completed` / `payment_intent.succeeded`).
- **Transactional Email Deliverability & Apple Private Relay**: Send auth/password-reset emails from a verified custom domain with valid **SPF, DKIM, and DMARC** DNS records, and register your sending domain in **Apple Developer -> Sign in with Apple -> Email Sources** so `@privaterelay.appleid.com` addresses actually receive mail.
- **In-App Account Deletion**: Always provide an accessible `Settings -> Account -> Delete Account` flow (required by Apple App Store Guideline 5.1.1(v) and GDPR).
- **Traffic Spike Readiness**: Combine serverless DB connection pooling, response caching for public reads, and basic load testing before launch so concurrent bursts don't trigger `FATAL: sorry, too many clients already`.
- **Scrollable Drawers Under Smooth Scroll (`<dialog>` + Lenis)**: Never leave `<dialog>` drawers with implicit flex sizing or active global smooth-scroll (`Lenis`) wheel listeners while open. Set `dialog[open] { display: flex; flex-direction: column; overflow: hidden; }` with explicit bounded height (`h-dvh` / `max-h-[88dvh]`), give the scroll body `flex-1 min-h-0 overflow-y-auto overscroll-contain` + `data-lenis-prevent`, destroy/skip Lenis while paused, and verify real `mouseWheel` `scrollTop > 0` in browser automation.
