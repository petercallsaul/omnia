---
paths:
  - "**/*.swift"
  - "**/*.kt"
  - "**/*.java"
  - "**/*.dart"
  - "**/src-tauri/**"
  - "**/electron/**"
---

# Omnia Mobile Native & Desktop Rules

1. **iOS**: Reconcile Keychain across app uninstall via `UserDefaults` sentinel on launch; maintain `PrivacyInfo.xcprivacy` for all Required Reason APIs + third-party SDKs; isolate UI updates on `@MainActor` with `[weak self]` and `Task.isCancelled`.
2. **Android**: Preserve transient UI state across process death via `SavedStateHandle`; use Jetpack DataStore + Google Tink AEAD (replacing deprecated `EncryptedSharedPreferences`); test release R8 minified builds (`@Keep` / codegen serialization); put Play App Signing SHA-256 (not upload key) in `assetlinks.json`.
3. **Electron & Tauri**: Enforce `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, `webSecurity: true`, `webviewTag: false`, `https:`-only `shell.openExternal`, and validated `senderFrame`; scope Tauri v2 capabilities narrowly per window; sign/notarize releases; guard Windows `MAX_PATH` and reserved filenames (`CON`..`LPT9`).
4. **Deep Reference**: Load `skills/omnia/modules/mobile-desktop.md`.
