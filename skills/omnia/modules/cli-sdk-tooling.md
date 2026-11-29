# CLI Engineering (`clig.dev`) & Node.js / TypeScript SDK Packaging

Load this module whenever building command-line tools, developer binaries, automation scripts, or publishing npm/TypeScript libraries and SDKs.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **Corrupting `stdout` Pipes With Human Logs & ANSI Color Codes**:
   - Printing spinners, progress bars, debug warnings, or colored banners to `stdout` breaks downstream pipelines (`mycli list --json | jq .`). Checking only `stdout.isTTY` when coloring `stderr` (or vice versa) breaks redirected output!
2. **Blocking Scripts With Surprise Interactive Prompts & Secret CLI Args**:
   - Prompting `Enter password:` when `stdin` is piped/non-TTY (CI/CD hangs forever!), or accepting `--api-key=secret` as a CLI flag (which immediately leaks in `ps aux`, `/proc/*/cmdline`, and shell history!).
3. **Ignoring `NO_COLOR`, `TERM=dumb` & Slow Startup Latency**:
   - Emitting escape sequences when `NO_COLOR` is set or `TERM=dumb` pollutes CI logs; importing giant client SDKs eagerly at top-level causes `mycli --help` to take 800ms instead of `<100ms`.
4. **Swallowing `Ctrl-C` (`SIGINT`) in Hung Cleanup**:
   - Catching `SIGINT` and awaiting an unbounded network teardown forces frustrated users to `kill -9` the process.
5. **Broken `package.json` `"exports"` Order & Dual-Package Singleton Hazard**:
   - Putting `"default"` before `"types"` / `"import"` / `"require"` in `package.json` `"exports"` prevents TypeScript and ESM/CJS resolvers from ever matching the specific condition! Shipping separate CJS and ESM entrypoints that each initialize a stateful registry/class breaks `instanceof` and creates split-brain singletons when one dependency tree loads both formats!

---

## 2. Production Code Guardrails & Reference Snippets

### A. `clig.dev` Streams, TTY Independence, Color & Scripting Flags
- **Stream Separation**: Primary machine/requested data -> **`stdout`**. Diagnostics, spinners, progress, prompts, warnings, errors -> **`stderr`**.
- **Standard Scripting Flags**: Support `--json` (machine-readable newline/JSON output), `--plain` (line-oriented TSV/plain), `--no-color`, `--no-input` (fail loudly instead of prompting), `-q`/`--quiet`, `-v`/`--verbose`, `-h`/`--help`, `--version`.
- **Exit Codes**: `0` success, `1` runtime/operational error, `2` invalid CLI flags/usage, plus documented non-zero domain codes.
- **Configuration Precedence (Highest -> Lowest)**:
  `CLI Flags` > `Environment Variables` > `Project Local Config (./.toolrc)` > `User Global Config (~/.config/tool/)` > `Built-in Defaults`.

```ts
// Independent stdout / stderr color + TTY detection honoring NO_COLOR and TERM=dumb
export function supportsColor(stream: NodeJS.WriteStream): boolean {
  if (process.argv.includes("--no-color")) return false;
  if ("NO_COLOR" in process.env && process.env.NO_COLOR !== "") return false;
  if (process.env.FORCE_COLOR && process.env.FORCE_COLOR !== "0") return true;
  if (process.env.TERM === "dumb") return false;
  return Boolean(stream.isTTY);
}

// Secret & prompt handling: NEVER take secrets via CLI positional/flag args
export async function readSecretOrFail(envKey: string, noInput: boolean): Promise<string> {
  const fromEnv = process.env[envKey];
  if (fromEnv) return fromEnv;
  if (noInput || !process.stdin.isTTY || !process.stderr.isTTY) {
    throw new Error(`Missing ${envKey}. Pass via environment variable or --token-stdin in non-interactive mode.`);
  }
  return await promptEchoOffOnStderr(`Enter ${envKey}: `);
}
```

### B. `<100ms` Initial Feedback & Two-Stage `SIGINT` Handling
- Lazy-load heavy subcommand handlers (`await import("./commands/deploy.js")`) inside the matched command branch so `--help` and arg validation complete in `<100ms`; emit an initial status line to `stderr` within `100ms` before slow network/disk work.
- **Double `Ctrl-C` Pattern**:
  ```ts
  let sigintCount = 0;
  process.on("SIGINT", () => {
    sigintCount++;
    if (sigintCount >= 2) {
      process.stderr.write("\nForce exiting.\n");
      process.exit(130);
    }
    process.stderr.write("\nCancelling cleanly... (press Ctrl-C again to force quit)\n");
    void runBoundedCleanup(3000).finally(() => process.exit(130));
  });
  ```

### C. Node.js `package.json` `"exports"` Ordering & Dual-Package Safety
```json
{
  "name": "@acme/sdk",
  "version": "1.0.0",
  "type": "module",
  "sideEffects": false,
  "exports": {
    ".": {
      "types": "./dist/index.d.ts",
      "import": "./dist/index.js",
      "default": "./dist/index.js"
    }
  }
}
```
- **Ordering Rule**: ALWAYS place `"types"` first (or inside each condition `{ "import": { "types": "...", "default": "..." } }`), specific conditions next, and **`"default"` strictly LAST**.
- **Dual-Package Hazard**: Prefer shipping pure **ESM** (`"type": "module"`) for modern Node 20.19+/22+ (which supports `require(esm)` natively), OR if dual CJS+ESM is required, store shared registries/symbols on `globalThis[Symbol.for("@acme/sdk.state.v1")]` or delegate stateful classes to a single shared CJS/ESM module so `instanceof` and singletons never split!

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **Clean Pipes**: Data goes strictly to `stdout`; logs/spinners/prompts go strictly to `stderr`; `--json`, `--plain`, `--no-color`, and `--no-input` supported.
- [ ] **Color & TTY Accuracy**: `stdout` and `stderr` detect `isTTY` independently; `NO_COLOR`, `FORCE_COLOR`, and `TERM=dumb` respected.
- [ ] **Interactive & Secret Safety**: Prompts require `stdin.isTTY && !noInput`; secrets never read from CLI flags (only env, `--*-stdin`, or echo-off TTY prompt).
- [ ] **Snappy Startup & Ctrl-C**: Heavy imports lazy-loaded (`<100ms` startup); first `SIGINT` runs bounded cleanup, second `SIGINT` exits `130` immediately.
- [ ] **SDK Packaging**: `"exports"` puts `"types"` before `"import"`/`"require"` and `"default"` strictly last; zero dual-package singleton/state split; `"sideEffects": false` accurate.

---

## 4. Verification & Ecosystem Tools

- **CLI UX & Piped Testing**: Pipe tests (`cli cmd --json | node -e "JSON.parse(...)"`), `NO_COLOR=1` and `TERM=dumb` assertions, closed-stdin non-TTY test (`< /dev/null`).
- **Node Package Validation**: `publint` (catches `"exports"` ordering and missing files!), `@arethetypeswrong/cli` (`attw` — verifies ESM/CJS/NodeNext/bundler TypeScript resolution!).
- **Reference Standards**: Command Line Interface Guidelines (`clig.dev`), `no-color.org`, Node.js Dual CommonJS/ES Module Packages docs.
