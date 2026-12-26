# Accessibility (WCAG 2.2 AA), Internationalization & Clean Architecture

Load this module whenever building interactive UI components, keyboard shortcuts/forms, multilingual/RTL/CJK interfaces, string/character manipulation, or domain modeling & folder architecture.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **CJK IME Composition `Enter` Bug**:
   - Submitting forms, chat inputs, or search bars on `onKeyDown` when `e.key === "Enter"` breaks Japanese, Chinese, and Korean users! Pressing `Enter` while an IME candidate window is open is meant to **confirm the character conversion**, NOT submit half-converted Latin/kana text!
2. **Broken String Slicing & Length Counting (UTF-16 Code Units vs Graphemes)**:
   - Using `str.slice(0, 10)` or `str.length` on user names, accents, or multi-codepoint glyphs cuts surrogate pairs or combining marks in half, rendering broken replacement diamonds (U+FFFD) or corrupting truncated previews.
3. **Turkish `I`/`ı` Locale Casing Bug**:
   - Running locale-sensitive `.toUpperCase()` / `.toLowerCase()` on machine tokens (SQL keywords, HTTP headers, enum keys, MIME types) under a `tr-TR` system/browser locale converts `"i".toUpperCase()` into `"İ"` (`U+0130`) and `"I".toLowerCase()` into `"ı"` (`U+0131`), silently breaking equality checks and parsers!
4. **Hardcoded Left/Right CSS & Mirrored Non-Directional Icons in RTL**:
   - Using `ml-4`, `pr-6`, `left-0`, `text-left` breaks Arabic/Hebrew/Persian layouts; omitting `<bdi>` causes mixed LTR usernames/phone numbers inside RTL sentences to scramble punctuation; blindly mirroring clocks, checkmarks, or media playback controls confuses RTL users.
5. **Boolean Soup & Shotgun Validation Architecture**:
   - Representing async/domain state as `{ isLoading: boolean, isError: boolean, data: T | null }` permits impossible combinations (`isLoading && isError && data`); validating inputs ad-hoc across nested controllers lets unvalidated primitives leak deep into business logic.

---

## 2. Production Code Guardrails & Reference Snippets

### A. CJK IME Composition Guard + Unicode Grapheme Segmentation + Turkish Isolation
```tsx
// 1. IME-safe Enter handler (guards both isComposing and legacy WebKit/Safari keyCode === 229)
function handleInputKeyDown(e: React.KeyboardEvent<HTMLInputElement | HTMLTextAreaElement>) {
  if (e.nativeEvent.isComposing || e.keyCode === 229) {
    return; // Ignore Enter while IME composition is active
  }
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    submitMessage();
  }
}
```
```ts
// 2. Grapheme-safe length & truncation using Intl.Segmenter
const graphemeSegmenter = new Intl.Segmenter(undefined, { granularity: "grapheme" });

export function graphemeLength(text: string): number {
  let count = 0;
  for (const _ of graphemeSegmenter.segment(text)) count++;
  return count;
}

export function truncateGraphemes(text: string, maxChars: number): string {
  const segments: string[] = [];
  for (const { segment } of graphemeSegmenter.segment(text)) {
    if (segments.length >= maxChars) break;
    segments.push(segment);
  }
  return segments.join("");
}

// 3. Locale-neutral ASCII normalization for protocol/enum tokens (immune to Turkish I/i trap)
export function asciiLower(token: string): string {
  return token.toLocaleLowerCase("en-US");
}
```

### B. RTL Logical Properties, BiDi `<bdi>`, Icon Mirroring & ICU MessageFormat
- **CSS Logical Properties**: ALWAYS use `ms-*`, `me-*`, `ps-*`, `pe-*`, `start-*`, `end-*`, `text-start`, `border-s` (or CSS `margin-inline-start`, `padding-inline-end`, `inset-inline-start`) instead of `left`/`right`/`ml`/`mr`.
- **BiDi Isolation**: Wrap user-generated strings (`username`, email, filenames, prices) embedded inside localized sentences with `<bdi>{userValue}</bdi>` so RTL/LTR runs never flip trailing punctuation. For Arabic phone numbers (`+966 ...`), emails, and Latin URLs/brands in static markup, use a reusable `.ltr { direction: ltr; unicode-bidi: isolate; }` class so digits and `+` signs never scramble.
- **Arabic Editorial Font Pairing**: For Arabic-first editorial and brand sites, pair an expressive display face (e.g., `El Messiri`) with a clean, legible body face (`IBM Plex Sans Arabic`) rather than falling back to system default fonts.
- **Icon Mirroring Rules**:
  - **Mirror in RTL** (`rtl:scale-x-[-1]`): directional navigation arrows (`<-`, `->`), back/forward chevrons, text-alignment icons, progress bars advancing right-to-left.
  - **NEVER mirror in RTL**: clocks, circular refresh arrows, checkmarks, media play/pause/fast-forward (universal media convention), brand logos.
- **ICU MessageFormat**: Always use ICU plurals (`{count, plural, =0 {No items} one {# item} other {# items}}`) via `react-intl` / `next-intl` / `i18next-icu` so languages with `zero/one/two/few/many/other` CLDR plural rules (Arabic, Polish, Russian) format accurately.

### C. Accessibility Structural Patterns (WCAG 2.2 AA)
- **Landmarks & Headings**: Single `<h1>` per page, strictly sequential `h1 -> h2 -> h3`, native `<button type="button">` / `<a href>` (never `<div onClick>`), restore focus to the trigger element when a modal/drawer closes.
- **Composite Widgets**: Tabs, menus, and listboxes implement WAI-ARIA Authoring Practices keyboard navigation (`Arrow` keys + roving `tabindex="0"` / `"-1"`, `Escape` to close).

### D. Clean Architecture: Parse-Don't-Validate, Discriminated Unions & Vertical Slices
```ts
// 1. Parse-Don't-Validate: brand validated values at boundary so inner domain cannot accept raw unparsed strings
declare const EmailBrand: unique symbol;
export type ValidEmail = string & { readonly [EmailBrand]: true };

export function parseValidEmail(raw: string): ValidEmail {
  const normalized = raw.trim().toLowerCase();
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalized) || normalized.length > 254) {
    throw new ValidationError("Invalid email");
  }
  return normalized as ValidEmail;
}

// 2. Discriminated Union makes impossible UI/domain states unrepresentable
export type AsyncState<T> =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "error"; message: string; retryable: boolean }
  | { status: "ready"; data: T };
```
- **Vertical Slice Architecture**: Group code by feature capability (`features/create-invoice/{handler.ts, schema.ts, sql.ts, handler.test.ts}`) rather than sprawling horizontal layers (`controllers/`, `services/`, `repositories/`), reducing cross-file coupling and blast radius.

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **CJK IME Safe**: Every Enter-to-submit or keyboard shortcut checks `e.nativeEvent.isComposing || e.keyCode === 229`.
- [ ] **Unicode & Locale Safe**: String counting/truncation uses `Intl.Segmenter({ granularity: "grapheme" })`; internal identifiers use `"en-US"` / ASCII casing (no Turkish `I`/`ı` failure); localized strings use ICU MessageFormat.
- [ ] **RTL & BiDi**: Zero physical `left`/`right` spacing properties (`ms-*`/`me-*`/`start-*` used); mixed-direction user tokens wrapped in `<bdi>`; directional arrows mirrored while clocks/checkmarks/media controls stay unmirrored.
- [ ] **WCAG 2.2 AA**: Semantic landmarks, sequential headings, focus restoration on modal close, roving `tabindex` on composite widgets.
- [ ] **Domain Safety**: Boundary parsers return branded/strong types (Parse-Don't-Validate); state modeled as discriminated unions; features organized in cohesive vertical slices.

---

## 4. Verification & Ecosystem Tools

- **a11y Testing**: `@axe-core/playwright`, Storybook a11y addon, VoiceOver/NVDA manual keyboard audit.
- **i18n & RTL Testing**: Playwright with `locale: "tr-TR"`, `"ja-JP"` IME `compositionstart`/`compositionend` tests, `"ar-EG"` `dir="rtl"` screenshot diffing, `formatjs` / ICU linter.
- **Type Safety**: TypeScript `strict: true`, `exhaustive` switch checks (`never` helper), Zod/Valibot boundary parsing.
