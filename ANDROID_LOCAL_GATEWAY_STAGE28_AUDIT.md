# SYNERA 0.4.1 Android — Stage 28: on-device gateway feasibility audit

## Decision
The selected target is **on-device gateway hosting**: the Android app owns its gateway/runtime and does not require a Windows PC, laptop, or VPS. Internet access may still be required by external AI providers.

## Verified source constraints
1. The current Android app is a WebView shell. `MainActivity` creates a `GatewayClient` that only forwards commands to a separately hosted HTTPS endpoint.
2. The desktop gateway in `src-tauri/runtime/gateway/android-gateway-server.js` is an HTTPS server. Its adapter requires an injected `invokeTrusted` callback.
3. The desktop engine creates that callback from the live Tauri/Electron-compat IPC shim. The callback is not available in the Android app.
4. The real `chat:send` handler in `src-tauri/runtime/main.js` depends on desktop-owned state: member metadata, browser sessions, send queues, attachment resolution, room state, and event publishing.
5. The Android Gradle project currently contains no embedded Node.js runtime, no Android implementation of the desktop IPC host, and no on-device provider/session engine.
6. The current TLS endpoint/token dialog is therefore a remote-host connection feature, not an on-device gateway setup.

## Security and architecture correction
Do not point the current HTTPS client at a made-up localhost URL, disable TLS validation, or create a fake success adapter. The existing gateway protocol is designed for a separate trusted host. An on-device implementation should use a private in-process Android bridge (or a loopback server with a deliberately designed local trust boundary), not pretend that a remote HTTPS server already exists.

## Work packages
### 28A — Runtime inventory and dependency graph
- Inventory the Node runtime modules used by chat, DM, group routing, provider calls, persistence, attachments, and event delivery.
- Mark each dependency as portable JS, Windows/Tauri-only, browser-session-dependent, or needing a native Android replacement.
- Establish a minimal supported feature set before writing the Android runtime.

### 28B — Android runtime host
- Choose and integrate a maintained Android-compatible Node runtime, or implement the selected subset natively.
- Add lifecycle ownership, crash recovery, app-private data paths, and a strict allowlist of callable operations.
- Do not expose shell, arbitrary filesystem, PC browser, or process-control operations.

### 28C — Provider integration
- Reuse Synera's actual provider abstractions where portable.
- Store provider credentials with Android Keystore-backed encryption.
- Never bundle credentials in the APK or source repository.
- Preserve provider error, timeout, cancellation, and rate-limit behavior.

### 28D — Local chat and events
- Replace desktop browser/member-session dependencies with Android-compatible provider/member adapters.
- Implement real chat/DM/group semantics only where the underlying member/provider behavior is available.
- Add event delivery, persistent queues, idempotency, and offline/retry tests.

### 28E — Device verification
- Build a new APK, install on a physical Android device, and test local startup, process lifecycle, network loss, credential storage, and actual provider responses.

## Current status
- Stage 27 APK is a renderer shell and remote-gateway client.
- No on-device Gateway is implemented yet.
- No AI/chat command should be reported as working until a real provider-backed request succeeds on Android.
- The first coding milestone after this audit is 28A: a source-backed dependency inventory. It is not safe to claim a full Android runtime port from the current adapter/server files alone.
