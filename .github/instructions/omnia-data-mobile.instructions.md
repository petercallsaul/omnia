---
applyTo: "**/*.swift,**/*.kt,**/*.java,**/*.dart,**/migrations/**,**/pipelines/**,**/rag/**,**/agents/**,**/src-tauri/**,**/electron/**"
---

# Omnia Data, Streaming, Financial Ledgers & AI Rules

1. **AI & RAG (OWASP LLM:2025)**: Prefer deterministic workflows over open-ended agents; enforce tenant/ACL RBAC inside retrieval queries *before* `LIMIT` (Hybrid BM25 + Dense + RRF `k=60` + cross-encoder rerank); validate tool args strictly via Pydantic/Zod; keep auth context server-injected; require HITL confirmation for destructive actions; bound agent loops; put static system/tool prefix first for KV cache hits; pin immutable model IDs; prevent ML train/eval leakage.
2. **Streaming Pipelines**: Enable `enable.idempotence=true` + `acks=all` + `isolation.level=read_committed`; use idempotent `MERGE`/`ON CONFLICT` sinks with monotonic sequence guards; `CooperativeStickyAssignor` + bounded `max.poll.records`; route poison pills to DLQ while preserving per-key ordering; follow Schema Registry transitive compatibility deploy order; use Event Time watermarks + late-data side outputs.
3. **Financial Ledgers**: Append-only double-entry journal (`sum(debits) == sum(credits)` per currency); immutable `posted` lines (undo via reversing transaction only); two-phase `pending -> posted/archived`; selective user-row `FOR UPDATE` sorted by `account_id` (avoid hot omnibus row locks); daily timezone-aligned reconciliation + clearing-account zeroing.
4. **Deep References**: Load `skills/omnia/modules/ai-ml-agents.md`, `skills/omnia/modules/data-streaming-pipelines.md`, and `skills/omnia/modules/financial-ledgers.md`.

---

# Omnia Mobile Native & Desktop Rules

1. **iOS**: Reconcile Keychain across app uninstall via `UserDefaults` sentinel on launch; maintain `PrivacyInfo.xcprivacy` for all Required Reason APIs + third-party SDKs; isolate UI updates on `@MainActor` with `[weak self]` and `Task.isCancelled`.
2. **Android**: Preserve transient UI state across process death via `SavedStateHandle`; use Jetpack DataStore + Google Tink AEAD (replacing deprecated `EncryptedSharedPreferences`); test release R8 minified builds (`@Keep` / codegen serialization); put Play App Signing SHA-256 (not upload key) in `assetlinks.json`.
3. **Electron & Tauri**: Enforce `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, `webSecurity: true`, `webviewTag: false`, `https:`-only `shell.openExternal`, and validated `senderFrame`; scope Tauri v2 capabilities narrowly per window; sign/notarize releases; guard Windows `MAX_PATH` and reserved filenames (`CON`..`LPT9`).
4. **Deep Reference**: Load `skills/omnia/modules/mobile-desktop.md`.
