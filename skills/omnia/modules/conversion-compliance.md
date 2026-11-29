# Production Conversion, Email Deliverability & Legal Compliance

Load this module whenever building checkout/billing flows, subscription recovery, transactional/marketing emails, marketing landing pages, SEO metadata, or regulatory accessibility and privacy compliance.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Broken 3DS / SCA Subscription Recovery (`invoice.payment_action_required`)**:
   - Treating every Stripe renewal failure as a silent decline or cancelling immediately without handling European/UK PSD2 Strong Customer Authentication (`invoice.payment_action_required`) drops paying subscribers unnecessarily.
2. **BFcache Eviction & Poor Core Web Vitals (p75)**:
   - Attaching `unload` listeners, sending `Cache-Control: no-store` on marketing/navigation HTML, or leaving open WebSockets/IndexedDB transactions on `pagehide` breaks Back/Forward Cache (`bfcache`), inflating LCP and INP at p75.
3. **Transactional & Bulk Email Landing in Spam (2024+ Gmail/Yahoo Enforcement)**:
   - Sending without aligned **SPF + >=1024-bit (prefer 2048-bit) DKIM + DMARC**, omitting **DKIM-signed RFC 8058 one-click `List-Unsubscribe-Post`** on marketing/list emails, or forgetting **Apple Developer Email Sources** registration (silently blackholing `@privaterelay.appleid.com` resets/receipts).
4. **Regulatory Accessibility Non-Compliance (EAA June 28, 2025 / ADA Title II / WCAG 2.2 AA)**:
   - Missing the WCAG 2.2 AA additions: sticky footers obscuring focused keyboard elements (**2.4.11**), drag-only sliders without button alternatives (**2.5.7**), cramped `<24x24px` interactive targets (**2.5.8**), re-asking previously entered checkout info (**3.3.7**), or blocking password paste/managers on login (**3.3.8**).
5. **Client-Side Order Fulfillment & Unbounded Double Charges**:
   - Granting entitlements on `/checkout/success` redirect instead of idempotent webhooks, or allowing double-clicks to dispatch two charges without an `Idempotency-Key`.
6. **Fabricated Social Proof & Missing Legal Disclosures**:
   - Invented metrics ("10,000+ users"), AI hype slogans, surprise fees at checkout, missing Privacy/Terms/Refund pages, or pre-ticked marketing consent checkboxes.

---

## 2. Production Code Guardrails & Reference Snippets

### A. Stripe 3DS / SCA Payment Action Required & Dunning Flow
Handle `invoice.payment_action_required` and `invoice.payment_failed` cleanly inside verified idempotent webhooks:
```ts
export async function handleStripeInvoiceWebhook(event: Stripe.Event) {
  switch (event.type) {
    case "invoice.payment_action_required": {
      const invoice = event.data.object as Stripe.Invoice;
      const actionUrl = invoice.hosted_invoice_url;
      // Keep subscription in grace / past_due; notify customer with direct 3DS completion link
      await markSubscriptionPastDueWithGrace(invoice.subscription as string);
      if (invoice.customer_email && actionUrl) {
        await sendDunningActionEmail({
          to: invoice.customer_email,
          confirmPaymentUrl: actionUrl,
          attemptCount: invoice.attempt_count
        });
      }
      break;
    }
    case "invoice.paid": {
      const invoice = event.data.object as Stripe.Invoice;
      await restoreSubscriptionActive(invoice.subscription as string);
      break;
    }
  }
}
```
- **Checkout Hygiene**: Pass deterministic `idempotencyKey` (`checkout:${cartId}:${attemptNonce}`) on PaymentIntent/Session creation, disable submit buttons immediately on click, show total pricing/taxes/shipping before payment entry, and allow **guest checkout + deferred account creation**.

### B. Core Web Vitals p75 & BFcache Preservation
Targets at the **75th percentile (p75)** of real user traffic:
- **LCP <= 2.5s**: Preload hero `<img>` (`fetchpriority="high"`), inline critical CSS, never lazy-load above-the-fold LCP images.
- **INP <= 200ms**: Yield long tasks (>50ms) with `scheduler.yield()`, defer non-critical third-party scripts.
- **CLS <= 0.1**: Explicit `width`/`height` or `aspect-ratio` on media/ads/embeds, geometry-matched skeletons.
- **BFcache Hygiene**:
  ```ts
  // Never register window.addEventListener("unload", ...) — it permanently disables BFcache!
  window.addEventListener("pagehide", () => {
    // Close live channels/sockets so the page stays BFcache-eligible
    ws?.close();
    broadcastChannel?.close();
  });

  window.addEventListener("pageshow", (event) => {
    if (event.persisted) {
      reconnectChannels();
      refreshStaleSessionStatus();
    }
  });
  ```

### C. Email Authentication & RFC 8058 One-Click Unsubscribe
- **DNS Records**:
  - **SPF**: `v=spf1 include:_spf.yourprovider.com -all` (or `~all`, <=10 DNS lookups).
  - **DKIM**: >=1024-bit RSA (2048-bit recommended) signing both `From` and unsubscribe headers.
  - **DMARC**: `_dmarc.example.com TXT "v=DMARC1; p=quarantine; rua=mailto:dmarc@example.com; adkim=s; aspf=s"` (`From:` domain MUST align with SPF/DKIM).
  - **BIMI**: Optional SVG Tiny PS logo + VMC certificate once DMARC `p=quarantine`/`reject` is enforced.
  - **Apple Private Relay**: Register sending domain + sender addresses in Apple Developer Portal -> Certificates, Identifiers & Profiles -> Configure Sign in with Apple for Email Communication.
- **RFC 8058 Headers (Marketing / List Mail)**:
  ```text
  List-Unsubscribe: <https://example.com/unsubscribe?token=signed_opaque_token>
  List-Unsubscribe-Post: List-Unsubscribe=One-Click
  ```
  Handle `POST https://example.com/unsubscribe` directly without requiring login or extra confirmation steps, and include those headers in the **DKIM `h=` signature**!

### D. WCAG 2.2 AA & EAA / ADA Title II Legal Compliance
- **2.4.11 Focus Not Obscured (Minimum)**: Ensure sticky headers/footers include `scroll-padding-top` / `scroll-padding-bottom` so keyboard-focused elements are never hidden behind fixed chrome.
- **2.5.7 Dragging Movements**: Every draggable slider/reorder/map interaction also provides single-pointer click/tap buttons (`+`/`-`, Move Up/Down).
- **2.5.8 Target Size (Minimum)**: >=24x24 CSS px minimum (`48x48dp` on touch per Omnia standards).
- **3.2.6 Consistent Help**: Support/contact link stays in consistent relative page position across views.
- **3.3.7 Redundant Entry**: Auto-populate previously entered shipping/contact details within the same session.
- **3.3.8 Accessible Authentication**: NEVER disable paste (`onPaste`) on password/OTP fields or force cognitive CAPTCHAs without accessible alternatives (support passkeys, password managers, magic links).

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Checkout & Dunning**: Guest checkout supported; upfront total pricing displayed; idempotent payment mutations; `invoice.payment_action_required` 3DS recovery email & grace state implemented.
- [ ] **CWV p75 & BFcache**: LCP <= 2.5s, INP <= 200ms, CLS <= 0.1 targets verified; zero `unload` listeners; `pagehide`/`pageshow` cleans sockets/IDB.
- [ ] **Email Deliverability**: SPF + 2048-bit DKIM + aligned DMARC verified; RFC 8058 `List-Unsubscribe-Post` DKIM-signed; Apple Private Relay Email Sources configured.
- [ ] **WCAG 2.2 AA / EAA / ADA**: `scroll-padding-*` prevents focus obscuring, paste allowed on auth fields, dragging has click alternatives, target sizes pass.
- [ ] **Editorial & Legal**: Zero fabricated stats/testimonials; custom 404 & thank-you pages; Privacy, Terms, Refund policies linked; explicit opt-in checkboxes + cookie consent where tracking exists; unique `<title>`, `<meta name="description">`, OG, JSON-LD, `robots.txt`, `sitemap.xml`.

---

## 4. Verification & Ecosystem Tools

- **CWV & BFcache**: Chrome DevTools -> Application -> Back/forward cache tester, Lighthouse CI, PageSpeed Insights CrUX p75 field data, `web-vitals` npm package.
- **Accessibility**: `@axe-core/playwright`, Pa11y, WAVE, keyboard-only Tab/Shift+Tab traversal check.
- **Email Auth**: `dig TXT _dmarc.<domain>`, Mail-Tester / GlockApps / Google Postmaster Tools, Stripe CLI (`stripe trigger invoice.payment_action_required`).
- **SEO & Metadata**: Companion skill [seo-audit](../../seo-audit/SKILL.md) and [copywriting](../../copywriting/SKILL.md).
