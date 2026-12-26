# Web UI, CSS Cascade & Motion Engineering

Load this module alongside [craft-design](../../craft-design/SKILL.md) whenever building or auditing web interfaces, CSS design systems, modals/drawers, animations (CSS/WAAPI/GSAP/Framer Motion), Lenis smooth scroll, or View Transitions.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **AI Slop Visual Clichés**:
   - Unicode emojis in UI/copy, purple/indigo gradients (`#8B5CF6`/`#6366F1`), gradient text clips (`bg-clip-text text-transparent`), floating announcement pills, decorative `01/02/03` step badges, 3 identical cards in a row, nested cards inside cards, mindless Inter font monotony, and generic copy ("Unlock the power of...", "Seamlessly...").
2. **CSS Containing Block Breaking `position: fixed`**:
   - Placing `position: fixed` sticky headers, mobile bottom CTAs, or modals inside ANY ancestor with `transform`, `filter`, `perspective`, `backdrop-filter`, `will-change: transform`, or `contain: layout|paint`. The browser re-anchors `fixed` relative to that ancestor instead of the viewport, clipping or misaligning the control.
3. **Unlayered CSS Override Chaos & Viewport-Only Media Queries**:
   - Mixing unlayered global resets or inline overrides against Tailwind v4 `@layer` rules causes unpredictable specificity wins; using `@media (min-width: ...)` on reusable cards breaks when those cards live inside narrow sidebars instead of full-width grids.
4. **WAAPI `commitStyles()` & `fill: 'forwards'` Memory/Style Leaks**:
   - Leaving `fill: 'forwards'` or `animation.commitStyles()` active without cancelling finished animations locks inline styles and accumulates live `Animation` objects on the element, blocking subsequent hover/state CSS rules and leaking memory.
5. **React 18/19 StrictMode Double-Mount Animation Ghosts**:
   - Creating GSAP tweens or `ScrollTrigger` instances in bare `useEffect` without `gsap.context()` / `useGSAP()` cleanup leaks duplicate timelines, broken pin spacers, and frozen opacity states during StrictMode double-invocation.
6. **Lenis + `<dialog>` Scroll Trap**:
   - Native `<dialog>` top-layer modals fail to scroll when `Lenis` intercepts wheel events globally or when `dialog[open]` lacks explicit `display: flex; flex-direction: column; overflow: hidden` + `flex-1 min-h-0 overflow-y-auto overscroll-contain` + `data-lenis-prevent`.
7. **Screen Reader & Focus Traps (`aria-hidden` Without `inert`, Late `aria-live`)**:
   - Putting `aria-hidden="true"` on background content while leaving buttons keyboard-tabbable breaks screen-reader/keyboard parity; mounting an `aria-live` node already populated with text misses the initial announcement on several AT engines.
8. **Vacuum Pop & Sluggish Motion**:
   - Animating modals from `scale(0)`, animating `width`/`height`/`top`/`left`, using `ease-in` on entrances, exceeding `300ms` for everyday micro-interactions, or leaving animations running under `prefers-reduced-motion: reduce`.

---

## 2. Production Code Guardrails & Reference Snippets

### A. Tailwind v4 `@layer`, Container Queries & Reduced Motion Baseline
```css
@import "tailwindcss";

@layer base {
  /* Disable non-essential UI motion globally when user opts out */
  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
      animation-duration: 0.01ms !important;
      animation-iteration-count: 1 !important;
      transition-duration: 0.01ms !important;
      scroll-behavior: auto !important;
    }
  }
}

/* Container queries decouple reusable components from viewport width */
.ledger-panel {
  container-type: inline-size;
  container-name: ledger;
}

@container ledger (min-width: 520px) {
  .ledger-row {
    display: grid;
    grid-template-columns: 1fr auto auto;
    gap: 1rem;
  }
}
```

### B. Native `<dialog>` + `@starting-style` + Lenis Scroll Isolation
```css
dialog[open] {
  display: flex;
  flex-direction: column;
  max-height: 88dvh;
  overflow: hidden;
  overscroll-behavior: contain;
  opacity: 1;
  transform: scale(1);
  transition:
    opacity 200ms cubic-bezier(0.16, 1, 0.3, 1),
    transform 200ms cubic-bezier(0.16, 1, 0.3, 1),
    display 200ms allow-discrete,
    overlay 200ms allow-discrete;
}

@starting-style {
  dialog[open] {
    opacity: 0;
    transform: scale(0.95); /* Never scale(0) */
  }
}
```
```tsx
// Scrollable dialog body inside modal; pause Lenis whenever modal is open
<dialog ref={dialogRef} className="w-full max-w-lg rounded-xl bg-zinc-950 border border-zinc-800 p-0">
  <header className="px-6 py-4 border-b border-zinc-800 shrink-0">Settings</header>
  <div data-lenis-prevent className="flex-1 min-h-0 overflow-y-auto overscroll-contain p-6">
    {/* Scrollable content */}
  </div>
</dialog>
```

### C. WAAPI `commitStyles()` Safe Cleanup & View Transitions Lifecycle
```ts
// Safe WAAPI one-shot transition without retained animation lock/leak
export async function animateAndCommit(el: HTMLElement, keyframes: Keyframe[], options: KeyframeAnimationOptions) {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const anim = el.animate(keyframes, { ...options, fill: "forwards" });
  try {
    await anim.finished;
    if (el.isConnected) {
      anim.commitStyles();
    }
  } finally {
    anim.cancel(); // Releases retained animation effect so CSS rules/GC stay clean
  }
}

// View Transitions API with cleanup and reduced-motion guard
export function runViewTransition(updateDom: () => void, transitionEl?: HTMLElement, name?: string) {
  if (
    !("startViewTransition" in document) ||
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  ) {
    updateDom();
    return;
  }
  if (transitionEl && name) transitionEl.style.viewTransitionName = name;
  const vt = document.startViewTransition(() => updateDom());
  vt.finished
    .catch(() => {
      // Ignore skipped/aborted transition rejections so no unhandledRejection fires
    })
    .finally(() => {
      if (transitionEl) transitionEl.style.viewTransitionName = "";
    });
}
```

### D. React `useGSAP` / `gsap.context()` Cleanup + `inert` + Live Region
```tsx
import { useEffect, useRef } from "react";
import gsap from "gsap";

// Prefer @gsap/react's official useGSAP({ scope: containerRef }) when available;
// otherwise wrap gsap.context() with ref-stabilized setup and revert on unmount:
export function useSafeGsapScope(scopeRef: React.RefObject<HTMLElement | null>, setup: () => void) {
  const setupRef = useRef(setup);
  useEffect(() => {
    setupRef.current = setup;
  }, [setup]);

  useEffect(() => {
    if (!scopeRef.current || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const ctx = gsap.context(() => setupRef.current(), scopeRef);
    return () => ctx.revert(); // Reverts inline styles & ScrollTriggers cleanly in StrictMode
  }, [scopeRef]);
}
```
- **Background Focus Isolation**: Set `appRoot.inert = isModalOpen` (standard HTML `inert`) on the main container when custom overlays open so focus, click, and AT trees stay strictly inside the dialog.
- **Empty-Mounted `aria-live`**: Render `<div role="status" aria-live="polite" className="sr-only">{statusMessage}</div>` empty on initial mount, then update `statusMessage` asynchronously after user actions.

### E. Color Hierarchy, Precision Motion & Design Engineering Glossary
- **60 / 30 / 10 Rule**: 60% tinted-neutral canvas (`#09090b` or tinted paper), 30% secondary structural surface (OKLCH tinted neutrals), 10% single accent strictly for primary CTAs and active focus.
- **Anti-Clutter**: Main screens show concise summary cards routing 1:1 to dedicated scrollable detail views; consolidate inline toggles/settings into one notched Gear icon.
- **20 Precision Motion Rules**: Entrances `ease-out` (`150-250ms`), on-screen moves `ease-in-out` (`<=300ms`), exits ~20% shorter than entrances, popovers originate from trigger `transform-origin` at `scale(0.95)`, list staggers `30ms`, `scale(0.97)` tactile press (`100-150ms`), overlap outgoing/incoming crossfades, zero everyday bounce, direct 1:1 drag without tweening.
- **25 Design Engineering Terms**: *Kerning*, *Tracking*, *Leading*, *x-height*, *Measure* (`max-w-[65ch]`), *Widows/Orphans* (`text-wrap: balance` / `pretty`), *Tabular Numerals* (`tabular-nums`), *Optical Center*, *Safe Area* (`env(safe-area-inset-*)`), *Affordance*, *Skeleton Screen*, *Empty State*, *Origin-Aware Animation*, *Interruptible Animation*, *Shared Element Transition*, *Stagger*, *Ease-Out*, *Spring Damping*, *Haptic Tick*, *Touch Target / Hit Slop*, *Containing Block*, *Container Query*, *Combobox*, *Progressive Disclosure*, *Focal Hierarchy*.

### F. Hero Art Direction (6-Step Craft Pass) & Scroll-Triggered Storytelling
- **6-Step Hero Art Direction** (for landing/editorial heroes):
  1. **Remove Redundant Eyebrow Badges**: Delete pills above headlines that repeat metadata already displayed in the hero (`Opening March` when `Opens 05.03` sits below).
  2. **Break Imagery Out of Cards**: Pull hero visuals out of rounded boxed containers so they span full hero height edge-to-edge.
  3. **Depth Layering & Scene-Matched Lighting**: Layer oversized display typography behind foreground subject cutouts/masks when appropriate, matching edge/rim glow direction from the image itself rather than floating box shadows.
  4. **Display + Body Contrast & Reading Path**: Pair one expressive display typeface for the headline with a calm, legible body face so the eye follows `Visual -> Message -> Metadata/Details`.
  5. **Strict 12-Column Grid Alignment**: Snap headlines, body copy, CTAs, and metadata edges onto the same 12-column structural grid.
  6. **Single-Accent Focal Echo**: Echo the single primary CTA accent color inside a natural focal highlight of the hero visual (e.g., visor/edge light) to draw the eye from subject directly to the CTA.
- **Scroll-Triggered Storytelling (`gsap.registerPlugin(ScrollTrigger)`)**:
  - Replace static "PDF-style" scrolling or fire-once page-load animations with purposeful scroll-linked storytelling (progressive reveals, element assembly, spatial movement across sections).
  - Read official `GSAP` / `ScrollTrigger` docs (or `greensock/gsap-skills`: `gsap-core`, `gsap-scrolltrigger`, `gsap-react`) and inspect target components before authoring timelines.
  - Always ship a lightweight/static fallback for **both** `prefers-reduced-motion: reduce` **and** low-end mobile devices.
  - **4-Point Scroll QA**: Verify (1) accurate `start`/`end` trigger timing, (2) smooth mobile touch scroll performance, (3) zero scroll-hijacking or browsing obstruction, and (4) motion aids comprehension rather than distracting.
- **Scroll-Scrubbed Product Showcases (Apple / Hardware / Luxury Launches)**:
  - For exploded-view hardware or cinematic 3D product reveals, drive a **compressed WebP/AVIF frame sequence on a DPR-capped `<canvas>`** inside a pinned sticky container (`ScrollTrigger` `scrub` mapping `progress 0..1` -> frame index) instead of stuttering keyframe-seeking `<video>` elements.
  - Paint frame `0` immediately as the static LCP hero fallback (and show keyframe stills under `prefers-reduced-motion: reduce`).
  - Pair exploded/macro frames with **hairline technical callout leader lines** and bottom **`tabular-nums` spec strips** separated by hairline top dividers (no chunky card boxes).
  - For luxury/editorial launches, contrast a tight sans/serif headline with an italic accent line in the single brand accent echoed naturally in the product's rim lighting.

### G. Interactive Showcase, Navigation & Product Storytelling Patterns
Standard patterns for **Next.js + TypeScript + GSAP + WebGL** showcase builds, editorial brand sites, and cinematic product-menu experiences:
- **Flagship Interactive Stack**: Pair **Next.js + TypeScript** with **GSAP** (`ScrollTrigger`/timelines) and **WebGL** for flagship portfolios, editorial launches, and interactive product storytelling. Use lightweight CSS/WAAPI stacks for CRUD apps and dashboards.
- **Navigation, Polarity & Transitions**:
  - Centered translucent floating pill nav with a sliding active-section indicator, theme toggle, and one primary CTA.
  - Layered topographic contour lines or fine paper-grain texture for tactile depth; wave/layered transitions bridging light-to-dark polarity bands.
  - Oversized viewport-scale typographic scroll-wipe dividers (e.g., giant `WORK` zooming past into the next band).
- **Interactive Proof & Architecture Showcases**:
  - **Embedded Live RBAC / API Matrix**: Let visitors click roles (`No token`, `Customer`, `Lawyer`, `Admin`) inside a case-study card to inspect live `200 Allowed` vs `403 Not your role` endpoint responses instead of static bullet lists.
  - **Exploded Isometric Layer Stack**: Spotlight UI -> API -> DB planes sequentially on scroll while dimming inactive layers.
  - **Sticky Stacked Case-Study Cards** for flagship work paired with compact **hover-preview ledger rows** for secondary projects and segmented block bars for compact duration/curriculum timelines.
- **Chapter-Based Culinary / Product Film Flow ("Every Scroll, a New Film")**:
  - Shift the palette mood per full-viewport section chapter (e.g., warm cream -> caramel -> espresso -> deep green) with editorial serif display + *italic* single-accent headline contrast (`Small batch, / slow coffee.`).
  - **Scroll-Exploded & Reassembled Layer Stack**: Float a hero dish/product apart vertically on scroll into hairline-labeled ingredient/part callouts, then reassemble cleanly into the finished plate/unit.
  - **Tactile Split / Break-Open Product Moments**: Split a hero object on scroll or let users tap an item (e.g., croissant/packaging) to reveal its interior, paired with a replay affordance (`Watch the pour again`).
  - **Process-Synced Timer & Layer Breakdown**: Sync a pour/assembly clip with hairline-divided `tabular-nums` ingredient/spec rows (`36 g`, `4°C`, `made daily`).
  - **Walk-In Spatial Venues**: Use scroll-driven exterior-to-interior framing for physical venues (cafes, shops, gyms, hotels) so visitors move through the space naturally.
  - **Thumb-Zone Ordering Micro-Flow**: Bottom-anchored size/variant toggle, `tabular-nums` price, full-width primary add button, and compact header order badge opening a built-in drawer — always usable without waiting on animations.
- **Kinetic Comparison, Gallery & Cursor Patterns**:
  - **Draggable Before/After Comparison Slider**: Split two aligned visuals (e.g., wireframe/sketch vs finished build) with a keyboard- and pointer-accessible vertical divider handle.
  - **Magnetic Cursor-Reactive CTA**: Apply subtle bounded pointer-attraction on primary CTAs with critically-damped spring return (disabled on touch and reduced motion).
  - **Orbiting / Spiral Media Gallery**: Arrange compact rounded thumbnails along a radial spiral framing a centered headline and primary action.
  - **Expanding Vertical Accordion Panel Strips**: Display metric- or label-tagged vertical strips that smoothly expand the active panel on hover/focus/tap while compressing siblings.
  - **ASCII / Glyph Silhouettes & Radial Particle Rings**: Pair monospace motion-frame silhouettes or cursor-dispersing particle rings with `tabular-nums` event readouts for high-impact editorial sections.
- **Low-Friction Contact & Native Progressive Enhancement**:
  - **Conversational Mad-Libs Brief Form**: Inline fill-in-the-blank sentence (`Hi [Name], I'm [name]. I need [type] within [timeline]`) with dual zero-backend dispatch (`WhatsApp` / `Email`), one-click `Copy email`, and explicit privacy reassurance (`This site keeps nothing.`).
  - **Native `<details>`/`<summary>` Accordions** with CSS-rotated `+` indicator for FAQs (zero JS required) and edge-to-edge oversized footer wordmarks.
- **Adaptation Guardrail**: Borrow the **interaction mechanics**, not cliché colors — keep the project's cohesive neutral palette (never default AI purple glow) and preserve touch + `prefers-reduced-motion` fallbacks.

### H. Persistent-Subject Chapter Deck & Consistent HUD Architecture
Standard pattern for multi-chapter dark/flagship landing decks where **visual consistency, zero jank, and fast load time** matter most:
- **Single Persistent Subject Across Chapters**: Keep one shared foreground visual/3D rig mounted across all full-viewport chapters and re-frame camera angle/pose per chapter (e.g., front hero -> pointing at radial dial -> holding device -> macro close-up framing live data -> cradling trust orb -> top-down framing pricing -> calm CTA loop) rather than loading separate heavy assets per section.
- **Locked Spatial HUD Grid**: Anchor the same 4 structural positions on every chapter so transitions feel seamless and consistent (`CLS = 0`): (1) top single-row nav with active-section dot indicator + one primary CTA, (2) left/center headline + concise copy, (3) optional bottom-left compact promise stub (`tabular-nums`/barcode-ticket motif for scannable takeaway), and (4) bottom-right circular `<  XX/YY  >` chapter pager with `BACK TO 01` loop action at the end.
- **Data-Integrated Chapter Views**: Frame concise `tabular-nums` telemetry directly against the subject — radial portfolio/progress dials, aligned monospace live ticker rows with inline SVG sparklines, and **outcome-first pricing comparisons** (e.g., `"What should $10,000 earn in a year?"` driving hairline-bordered tier columns with single circular rate badges).
- **Obsidian Canvas + Single Primary Accent**: Keep typography crisp monochrome white with hairline borders and reserve one strong primary accent exclusively for the main CTA and highlighted numeric stat (`6.2%`, `GET STARTED`).

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Zero Unicode emojis** and zero banned AI clichés (no purple slop, gradient text clips, floating pills, nested cards, fake metrics, or Inter-only default).
- [ ] **Containing block audit**: No `fixed` header/CTA/modal lives under a `transform`/`filter`/`perspective`/`contain` ancestor.
- [ ] **Reduced motion**: `prefers-reduced-motion: reduce` disables Lenis, GSAP timelines, View Transitions, and CSS transitions (`0.01ms`).
- [ ] **Cleanup verified**: All GSAP timelines use `ctx.revert()`, WAAPI calls `anim.cancel()` after `commitStyles()`, and View Transitions clear `viewTransitionName`.
- [ ] **Scroll & focus traps**: `<dialog>` scrolls smoothly under `mouseWheel` with `data-lenis-prevent`; background uses `inert`; `aria-live` mounts empty before updates.
- [ ] **Multi-viewport inspection**: Checked in Playwright/DevTools at `390x844`, `768x1024`, and `1440x900` with `>=48x48dp` touch targets and `>=4.5:1` WCAG AA contrast.
- [ ] **Hero composition**: Redundant eyebrow badge removed; hero visual pulled out of boxed card; 12-column grid edges aligned; single CTA accent echoed cleanly.
- [ ] **ScrollTrigger QA**: Scroll animations verify start/end timing, mobile smoothness, zero browsing obstruction, and reduced-motion / low-end device fallbacks.
- [ ] **Interactive Showcase & Contact Flows**: Next.js/GSAP/WebGL showcases keep cohesive palette discipline, keyboard/touch + reduced-motion fallbacks (sliders, accordions, magnetic CTAs), non-blocking ordering/navigation, and native `<details>` progressive enhancement where used.
- [ ] **Persistent Chapter Deck Consistency**: Multi-chapter showcases reuse shared hero/3D assets (no redundant per-section GLB downloads), lock persistent nav/pager/promise HUD positions (`CLS = 0`), and keep discrete `< XX/YY >` navigation alongside scroll.

---

## 4. Verification & Ecosystem Tools

- **Browser & Visual Audit**: Playwright headless multi-viewport screenshot + wheel scroll verification, Chrome DevTools Accessibility & Rendering tabs, Axe (`@axe-core/playwright`).
- **Motion & CSS Tooling**: `gsap` (`greensock/gsap-skills`: `gsap-core`, `gsap-timeline`, `gsap-scrolltrigger`, `gsap-react`, `gsap-frameworks`, `gsap-plugins`, `gsap-performance`, `gsap-utils`), `lenis`, Tailwind CSS v4 (`@tailwindcss/vite` / `@tailwindcss/postcss`), Stylelint (`stylelint-config-standard`).
- **Design Intelligence & Component Libraries**: Companion skills [craft-design](../../craft-design/SKILL.md) and [ui-ux-pro-max](../../ui-ux-pro-max/SKILL.md); external catalogs: `leonxlnx/taste-skill` (`taste-skill`/`design-taste-frontend`, `taste-copywriting`), `Motionsites-AI/claude-skill` (`motionsites-web-builder`, `cinematic-scroll-websites`, `walk-in`), `magicuidesign/magicui` (`skills/magic-ui`), `cloudai-x/threejs-skills` (18 Three.js skills), and `threeui.com` (Three.js/WebGL components & GLSL shaders).
