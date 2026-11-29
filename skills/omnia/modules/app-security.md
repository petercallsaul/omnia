# Application Security, Auth & Privacy Engineering

Load this module alongside [vibe-security](../../vibe-security/SKILL.md) whenever designing or reviewing auth flows, API endpoints, database access, file uploads, SSRF-prone URL fetchers, cryptographic checks, CI supply chains, or privacy/DSAR erasure.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Edge / Middleware-Only Auth Bypass (Next.js CVE-2025-29927 Pattern)**:
   - Treating Next.js `middleware.ts` or an API gateway header as the sole authentication check allows internal/subrequest header spoofing (`x-middleware-subrequest`) or misrouted paths to hit handlers unauthenticated.
   - **Rule**: Defense-in-depth at the **Data Access Layer (DAL)** — every Server Action, Route Handler, and service query independently verifies the authenticated session and ownership right where data is read or mutated.
2. **OWASP Top 10:2025 Blind Spots (Including A01 SSRF & A10 Exceptional Conditions)**:
   - Failing open when a cache, rate limiter, webhook verifier, or auth lookup throws an exception (**A10:2025 Mishandling of Exceptional Conditions**), or validating a URL string syntactically without blocking private IPs/DNS rebinding (**A01:2025 Broken Access Control** absorbing SSRF) and **AWS IMDSv1** (`169.254.169.254` unauthenticated metadata).
3. **OWASP API Security Top 10 (2023) Violations**:
   - Missing BOLA/IDOR ownership predicates, BFLA (ordinary users calling admin endpoints), BOPLA/Mass Assignment (returning or binding unallowed model fields), and Unrestricted Resource Consumption (no pagination caps, timeouts, or rate limits).
4. **JWT & OAuth 2.1 Vulnerabilities**:
   - Allowing `alg: none`, asymmetric-to-symmetric HMAC key confusion (`RS256` public key verified as `HS256` secret), skipping `iss`/`aud`/`exp` checks, deploying legacy OAuth implicit/password grants, omitting **PKCE `S256`**, skipping `state` CSRF binding, or rotating refresh tokens non-atomically without reuse-detection family revocation.
5. **Non-Constant-Time Secret Comparisons**:
   - Comparing API keys, HMAC tags, or OTPs with `===` / `==` leaks byte-prefix timing side channels.
6. **Prototype Pollution, ReDoS & HTTP Request Smuggling (`CL.TE`)**:
   - Recursively merging untrusted JSON objects into `target` (`__proto__`, `constructor.prototype`), evaluating catastrophic backtracking regexes `(a+)+` on unbounded user strings, or allowing ambiguous `Content-Length` + `Transfer-Encoding` headers between mismatched proxy/origin servers.
7. **Supply-Chain Compromise & PII Oversharing**:
   - Running arbitrary `postinstall` lifecycle scripts from unvetted npm packages, pinning GitHub Actions to mutable tags (`@v4`) instead of 40-char commit SHAs, returning `SELECT *` ORM rows to clients, or deleting a primary `users` row while leaving orphaned PII in object storage, search indexes, Redis caches, and third-party processors.

---

## 2. Production Code Guardrails & Reference Snippets

### A. Data Access Layer (DAL) Session + Ownership Gate
Never rely solely on middleware for auth; verify session + tenant/owner inside every DAL call:
```ts
export async function getInvoiceForUser(invoiceId: string) {
  const session = await verifySession(); // Reads signed httpOnly cookie + checks DB revocation
  if (!session) {
    throw new UnauthorizedError("Authentication required");
  }

  const [invoice] = await db
    .select({
      id: invoices.id,
      amountCents: invoices.amountCents,
      status: invoices.status,
      createdAt: invoices.createdAt
      // Strict DTO allowlist: never return internal notes, tokens, or foreign keys blindly
    })
    .from(invoices)
    .where(and(eq(invoices.id, invoiceId), eq(invoices.userId, session.userId)))
    .limit(1);

  if (!invoice) throw new NotFoundError("Invoice not found");
  return invoice;
}
```

### B. Strict SSRF & DNS-Rebinding Defense (+ IMDSv2)
Validate `https:`, strip redirects, resolve DNS once, verify the resolved IP is globally routable, and connect to that verified IP (or pin lookup) so DNS TTL=0 rebinding cannot pivot to `169.254.169.254` or RFC1918 subnets. Always enforce AWS **IMDSv2** (`HttpTokens: required`, hop limit 1) on cloud instances:
```ts
import dns from "node:dns/promises";
import { isIPv4, isIPv6 } from "node:net";

function isPrivateOrReservedIp(ip: string): boolean {
  const normalized = ip.toLowerCase().replace(/^\[|\]$/g, "").split("%")[0];
  if (normalized.startsWith("::ffff:")) {
    const mapped = normalized.slice(7);
    if (isIPv4(mapped)) {
      return isPrivateOrReservedIp(mapped);
    }
    // Decode Node/WHATWG hex IPv4-mapped suffix (e.g. "::ffff:7f00:1")
    const hexParts = mapped.split(":");
    if (hexParts.length === 2) {
      const hi = Number.parseInt(hexParts[0], 16);
      const lo = Number.parseInt(hexParts[1], 16);
      if (Number.isFinite(hi) && Number.isFinite(lo)) {
        const ipv4 = `${(hi >> 8) & 0xff}.${hi & 0xff}.${(lo >> 8) & 0xff}.${lo & 0xff}`;
        return isPrivateOrReservedIp(ipv4);
      }
    }
    return true;
  }
  if (isIPv4(normalized)) {
    const [a, b, c] = normalized.split(".").map(Number);
    return (
      a === 0 || a === 10 || a === 127 ||
      (a === 169 && b === 254) || // Link-local / Cloud IMDS
      (a === 172 && b >= 16 && b <= 31) ||
      (a === 192 && b === 168) ||
      (a === 100 && b >= 64 && b <= 127) || // CGNAT
      (a === 192 && b === 0 && (c === 0 || c === 2)) || // IETF protocol / TEST-NET-1
      (a === 198 && (b === 18 || b === 19)) || // Benchmarking
      (a === 198 && b === 51 && c === 100) || // TEST-NET-2
      (a === 203 && b === 0 && c === 113) || // TEST-NET-3
      a >= 224
    );
  }
  if (isIPv6(normalized)) {
    const firstHextet = normalized.split(":")[0] || "0";
    const firstWord = Number.parseInt(firstHextet, 16);
    const isZero = normalized === "::" || normalized === "::1" || /^0+(:0+)*(:0+)?$/.test(normalized);
    const isLinkLocal = firstWord >= 0xfe80 && firstWord <= 0xfebf; // Full fe80::/10 range
    const isUniqueLocal = firstWord >= 0xfc00 && firstWord <= 0xfdff; // Full fc00::/7 range
    const isMulticast = (firstWord & 0xff00) === 0xff00; // ff00::/8
    const isDocPrefix = normalized.startsWith("2001:db8:") || normalized.startsWith("2001:0db8:");
    return isZero || isLinkLocal || isUniqueLocal || isMulticast || isDocPrefix;
  }
  return true;
}

export async function assertSafeOutboundUrl(rawUrl: string): Promise<{ url: URL; address: string; family: 4 | 6 }> {
  const url = new URL(rawUrl);
  if (url.protocol !== "https:" || url.username || url.password) {
    throw new Error("Blocked non-HTTPS or credentialed URL");
  }
  const hostname = url.hostname.toLowerCase().replace(/^\[|\]$/g, "").replace(/\.+$/, "");
  if (!hostname || hostname === "localhost" || hostname.endsWith(".localhost") || hostname.endsWith(".local") || hostname.endsWith(".internal")) {
    throw new Error("Blocked internal or localhost hostname");
  }
  const records = await dns.lookup(hostname, { all: true, verbatim: true });
  if (records.length === 0 || records.some((r) => isPrivateOrReservedIp(r.address))) {
    throw new Error("Blocked private/loopback/metadata DNS resolution");
  }
  return { url, address: records[0].address, family: records[0].family as 4 | 6 };
}

// Pin the resolved IP on the outbound socket (prevents TTL=0 DNS rebinding between check & fetch)
// With undici: new Agent({ connect: { lookup: (_host, _opts, cb) => cb(null, address, family) } })
// Call fetch(url, { dispatcher: pinnedAgent, redirect: "manual" }) with manual redirect re-validation!
```

### C. JWT Hardening, OAuth 2.1 PKCE, Atomic Refresh Rotation & Timing-Safe Compare
- **JWT Verification**: Pin explicit asymmetric algorithms (`algorithms: ["EdDSA", "ES256"]`), validate `issuer`, `audience`, `exp`, `nbf`, and keep access token TTL `<= 15m`.
- **OAuth 2.1**: Require **PKCE (`S256`)** for all clients (public & confidential), exact string matching on `redirect_uri`, `state` bound to `httpOnly` session cookie, and sender-constrained **DPoP** or **mTLS** for high-privilege APIs.
- **Atomic Refresh Token Rotation (Reuse Detection)**:
  ```sql
  -- Single atomic consume; 0 rows updated means either expired or ALREADY USED (stolen replay!)
  UPDATE refresh_tokens
  SET consumed_at = NOW()
  WHERE token_hash = $1 AND revoked_at IS NULL AND consumed_at IS NULL AND expires_at > NOW()
  RETURNING id, family_id, user_id;
  -- If token_hash exists with consumed_at IS NOT NULL: REVOKE ENTIRE family_id immediately!
  ```
- **Timing-Safe Comparison**:
  ```ts
  import crypto from "node:crypto";

  export function constantTimeEqual(a: string, b: string): boolean {
    // Per-call random HMAC key normalizes arbitrary lengths to fixed 32 bytes without length or precomputation leaks
    const key = crypto.randomBytes(32);
    const macA = crypto.createHmac("sha256", key).update(a).digest();
    const macB = crypto.createHmac("sha256", key).update(b).digest();
    return crypto.timingSafeEqual(macA, macB);
  }
  ```

### D. Prototype Pollution Guard, Cascade DSAR Erasure & Supply Chain
- **Safe Object Merge**: Reject `"__proto__"`, `"constructor"`, and `"prototype"` keys on untrusted recursive merges; validate schemas with `z.object(...).strict()`.
- **Cascade DSAR Erasure**: Implement a durable erasure orchestrator that deletes/anonymizes across: (1) primary SQL rows (FK cascade / tombstone), (2) private S3/R2 object prefixes, (3) search indexes, (4) Redis session/cache keys, and (5) webhook/billing processor deletion APIs, writing an immutable non-PII erasure audit receipt.
- **CI/CD & Install Hygiene**: Use `npm ci --ignore-scripts` in CI where native builds aren't needed, pin GitHub Actions to 40-char commit SHAs, enforce **OWASP MASVS v2** hardware-backed storage on mobile, and reject ambiguous `Content-Length` + `Transfer-Encoding` headers at ingress.

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **DAL Enforcement**: Auth & ownership checked inside every data handler/Server Action (never middleware alone).
- [ ] **Fail-Closed Exception Paths (OWASP A10:2025)**: Auth, rate-limit, and verification exceptions deny access rather than falling through.
- [ ] **JWT & OAuth 2.1**: Explicit asymmetric algorithm allowlist (`EdDSA`/`ES256`/`PS256`), `iss`/`aud`/`exp` verified, PKCE `S256`, atomic single-use refresh rotation with family revocation.
- [ ] **SSRF & IMDSv2**: Outbound URLs enforce `https:`, DNS-resolved non-private IP pinning, `redirect: 'manual'`, and IMDSv2 required on cloud compute.
- [ ] **Timing & Injection Safety**: Parameterized queries everywhere, `constantTimeEqual` for secrets/HMACs, safe regexes (linear-time / RE2), prototype-pollution key blocks.
- [ ] **Supply Chain & Privacy**: `--ignore-scripts` CI installs, SHA-pinned Actions, DTO PII allowlists, verified end-to-end DSAR cascade erasure.

---

## 4. Verification & Ecosystem Tools

- **SAST / Secrets / SCA**: Semgrep, `gitleaks`, `trivy`, `osv-scanner`, `npm audit`, `pip-audit`, `cargo-audit`, Dependency-Track.
- **DAST & Protocol Testing**: OWASP ZAP, `nuclei`, `jwt_tool`, `ssrf-test` against loopback mock endpoints.
- **Reference Standards**: OWASP Top 10:2025, OWASP API Security Top 10 (2023), OWASP MASVS v2, RFC 9700 (OAuth 2.0 Security Best Current Practice / OAuth 2.1), AWS IMDSv2.
