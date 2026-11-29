# Mobile Native (iOS / Android) & Desktop (Electron / Tauri) Engineering

Load this module whenever building native iOS (Swift/SwiftUI), Android (Kotlin/Compose), React Native/Expo, Electron, or Tauri applications, handling secure local storage, app links, release builds, or cross-platform installers.

---

## 1. Top Fatal Failure Modes & Anti-Patterns

1. **iOS Keychain Persisting After App Uninstall**:
   - Unlike `UserDefaults` and app sandbox files, **iOS Keychain items survive app uninstall and reinstall**! A user who deletes the app and reinstalls expects a clean logged-out state, yet silently inherits stale auth tokens from the previous installation.
2. **Missing iOS `PrivacyInfo.xcprivacy` & Swift Concurrency Leaks**:
   - App Store Connect rejects builds using Required Reason APIs (`UserDefaults`, file timestamps, disk space, boot time) — or bundling third-party SDKs that use them — without declared reasons in `PrivacyInfo.xcprivacy`. Updating UI off `@MainActor` or omitting `[weak self]` / `Task.isCancelled` leaks memory and crashes UIKit/SwiftUI state.
3. **Android Process Death Crashes & Deprecated `EncryptedSharedPreferences`**:
   - Relying on in-memory singletons or `ViewModel` fields without `SavedStateHandle` causes silent `NullPointerException` / blank screens when Android kills backgrounded apps under memory pressure. Using deprecated Jetpack Security `EncryptedSharedPreferences` instead of **Jetpack DataStore + Google Tink AEAD** creates migration and keystore lock risks.
4. **R8 Minification Stripping DTOs & Wrong `assetlinks.json` Key**:
   - Skipping R8/ProGuard testing on release APKs breaks Gson/Moshi/Kotlin reflection models in production (`release` only!). Putting the local **upload key** SHA-256 instead of the **Google Play App Signing** SHA-256 fingerprint into `/.well-known/assetlinks.json` breaks Android App Links verification for 100% of Play Store users!
5. **Electron RCE Via Disabled Sandbox / Unrestricted `shell.openExternal`**:
   - Setting `nodeIntegration: true` or `contextIsolation: false`, exposing raw `ipcRenderer` to web contents, or calling `shell.openExternal(unvalidatedUrl)` (allowing `file://`, `smb://`, `ms-msdt:`, or custom OS handlers) turns any XSS into immediate local OS Remote Code Execution!
6. **Over-Broad Tauri v2 Capabilities, Unsigned Binaries & Windows `MAX_PATH`**:
   - Granting wildcard filesystem/shell permissions in Tauri `capabilities/*.json`, shipping unsigned/unnotarized macOS `.app` or Windows `.exe` installers (triggering Gatekeeper / SmartScreen blocks), or exceeding Windows 260-character `MAX_PATH` during nested build/unpack operations.

---

## 2. Production Code Guardrails & Reference Snippets

### A. iOS Keychain Uninstall Reconciliation, `PrivacyInfo.xcprivacy` & Swift Concurrency
```swift
import Foundation
import Security

enum LaunchStateReconciler {
    private static let hasLaunchedBeforeKey = "app.has_launched_before_v1"

    /// Call once at app startup BEFORE reading Keychain auth tokens.
    /// UserDefaults is wiped on uninstall; Keychain is not.
    static func clearKeychainIfFreshInstall(clearAllKeychainItems: () -> Void) {
        let defaults = UserDefaults.standard
        if !defaults.bool(forKey: hasLaunchedBeforeKey) {
            clearAllKeychainItems()
            defaults.set(true, forKey: hasLaunchedBeforeKey)
        }
    }
}

@MainActor
final class ProfileViewModel: ObservableObject {
    @Published var state: String = "idle"
    private var loadTask: Task<Void, Never>?

    func refresh() {
        loadTask?.cancel()
        loadTask = Task { [weak self] in
            guard let self else { return }
            try? await Task.sleep(for: .milliseconds(50))
            guard !Task.isCancelled else { return }
            self.state = "loaded"
        }
    }
    deinit { loadTask?.cancel() }
}
```
- **Privacy Manifest**: Include `PrivacyInfo.xcprivacy` declaring every Required Reason API category (e.g. `NSPrivacyAccessedAPITypeReasons` `CA92.1` for `UserDefaults`) and verify third-party SPM/CocoaPods SDK manifests.

### B. Android `SavedStateHandle`, DataStore + Google Tink, R8 & Play Signing
```kotlin
// 1. Survive Android OS process death via SavedStateHandle
class CheckoutViewModel(private val savedState: SavedStateHandle) : ViewModel() {
    val draftEmail: StateFlow<String> = savedState.getStateFlow("draft_email", "")
    fun onEmailChanged(value: String) {
        savedState["draft_email"] = value
    }
}
```
```kotlin
// 2. Replace deprecated EncryptedSharedPreferences with Jetpack DataStore + Google Tink AEAD
// Initialize Tink AeadConfig.register() + AndroidKeysetManager in Application; encrypt serialized Proto/JSON bytes
// inside a custom DataStore Serializer<T> so reads/writes are non-blocking, atomic, and corruption-safe.
```
- **R8 Keep Rules**: Annotate serialized models with `@Keep` or use compile-time codegen (`kotlinx.serialization` / Moshi `ksp`) instead of runtime reflection, and test `minifyEnabled = true` release builds before publishing.
- **App Links (`assetlinks.json`)**: Copy the **App signing key certificate SHA-256** from Google Play Console (`Setup -> App signing`), NOT your local upload keystore!

### C. Hardened Electron `BrowserWindow` + Preload + URL Scheme Allowlist
```ts
import path from "node:path";
import { app, BrowserWindow, shell } from "electron";

export function createSafeWindow() {
  const win = new BrowserWindow({
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
      webSecurity: true,
      webviewTag: false
    }
  });

  win.webContents.setWindowOpenHandler(({ url }) => {
    try {
      const parsed = new URL(url);
      if (parsed.protocol === "https:") {
        void shell.openExternal(parsed.toString());
      }
    } catch {
      // Drop malformed URLs
    }
    return { action: "deny" };
  });
  return win;
}
```
- **Electron IPC & Navigation**: Enforce `will-navigate` origin allowlist; in `preload.js` use `contextBridge.exposeInMainWorld` exposing ONLY narrow typed action wrappers (never raw `ipcRenderer.send/invoke`), and validate `event.senderFrame` inside `ipcMain.handle`.

### D. Tauri v2 Capabilities, Code Signing & Windows `MAX_PATH`
- **Tauri v2 Least Privilege**: Scope `src-tauri/capabilities/default.json` explicitly to named windows (`"windows": ["main"]`) and narrow command/path scopes (never `"fs:allow-read-file"` on `$HOME/**` or arbitrary `shell:allow-execute`).
- **Signing & Notarization**: Sign macOS apps with Developer ID Application + `xcrun notarytool submit --wait` + `xcrun stapler staple`; sign Windows installers with EV/cloud-HSM Authenticode timestamped signatures.
- **Windows `MAX_PATH` (<260 chars)**: Keep build/cache/repo directory nesting shallow, sanitize archive extraction paths, and declare `<longPathAware>true</longPathAware>` in Windows application manifests when shipping native desktop tools.

---

## 3. Pre-Merge Audit Gate Checklist

- [ ] **iOS Hygiene**: Fresh-install Keychain reset via `UserDefaults` sentinel; `PrivacyInfo.xcprivacy` complete; `@MainActor` + `[weak self]` + task cancellation on async UI tasks.
- [ ] **Android Hygiene**: `SavedStateHandle` tested with "Don't keep activities" / process-death kill; DataStore + Tink AEAD (zero `EncryptedSharedPreferences`); release `minifyEnabled = true` tested; Play App Signing SHA-256 verified in `assetlinks.json`.
- [ ] **Desktop Security**: Electron `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, `https:`-only `shell.openExternal`, validated `senderFrame`; Tauri v2 capabilities strictly scoped.
- [ ] **Distribution**: Code signing, macOS notarization, Windows Authenticode, deep-link server validation, and short safe Windows file paths verified.

---

## 4. Verification & Ecosystem Tools

- **iOS**: Xcode Privacy Report export, Thread Sanitizer (TSan), `xcodebuild test`, StoreKit/TestFlight fresh-reinstall test.
- **Android**: `adb shell am kill <pkg>` (process death test), Android Studio App Links Assistant, `bundletool` release APK test.
- **Electron / Tauri**: Doyensec `electronegativity` security scanner, `cargo audit` + Tauri ACL schema validation.
- **Reference Standards**: OWASP MASVS v2, Apple Privacy Manifest Docs, Android Security Guidelines (Tink + DataStore), Electron Security Checklist.
