---
trigger: glob
globs: "**/*.tsx, **/*.jsx, **/*.css, **/*.html, **/*.vue, **/*.svelte"
description: Omnia Anti-AI UI, CSS cascade, motion physics, CWV, and accessibility rules.
---

# Omnia Frontend, UI, Motion & Accessibility Rules

1. **Zero-Tolerance Visual Bans**: 100% Unicode emoji ban in UI/copy/SVG fallbacks; zero purple/indigo gradients (`#8B5CF6`/`#6366F1`), gradient text clips, floating pills, nested bordered card boxes, Inter-only monotony, or AI marketing fluff (microcopy <8 words).
2. **Color & Layout**: 60% tinted neutral canvas, 30% secondary structural surface, 10% single primary accent strictly for CTAs/focus. Consolidate settings into one notched gear icon; route overview cards 1:1 to dedicated scrollable views; `tabular-nums` for changing values; `CLS = 0` geometry-matched skeletons.
3. **Ergonomics, Forms & CWV**: `>=48x48dp` (`44x44pt`) touch targets; thumb-zone primary CTAs; `100dvh`; `>=16px` mobile input font; blur-deferred validation with live error clearing; auto-advance/auto-submit OTP; `scheduler.yield()` for `INP <= 200ms`; zero `unload` listeners (preserve BFcache).
4. **Motion & CSS**: Micro-interactions `<300ms` (`150-250ms`), `ease-out`, enter from `scale(0.93-0.95)` (never `scale(0)`), GPU-only `transform`/`opacity`, `active:scale-[0.97]`. Keep `position: fixed` outside transformed/filtered ancestors. Clean up `useGSAP`/`ctx.revert()`, WAAPI `commitStyles()` + `cancel()`, and `<dialog>` + Lenis scroll isolation (`data-lenis-prevent`, `overscroll-behavior: contain`).
5. **Accessibility & i18n**: Honor `prefers-reduced-motion: reduce`; use `inert` on background when modals open; mount `aria-live` empty before updating; guard CJK IME Enter (`e.nativeEvent.isComposing || e.keyCode === 229`); use `Intl.Segmenter`, ICU MessageFormat, CSS logical properties (`ms-*`/`me-*`/`start-*`), and `<bdi>`.
6. **Deep References**: Load `skills/craft-design/SKILL.md`, `skills/omnia/modules/web-ui-motion.md`, `skills/omnia/modules/accessibility-i18n-architecture.md`, and `skills/omnia/modules/conversion-compliance.md`.
