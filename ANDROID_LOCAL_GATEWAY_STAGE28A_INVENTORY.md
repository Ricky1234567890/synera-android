# SYNERA 0.4.1 Android — Stage 28A dependency inventory

This inventory is based on the Stage 27 source archive, especially `src-tauri/runtime/main.js`, `src-tauri/runtime/engine.js`, `src-tauri/runtime/compat.js`, the gateway modules, and the Android Kotlin host.

| Capability | Desktop implementation dependency | Android assessment |
|---|---|---|
| Chat send | `chat:send` handler; live roster, room state, send queues, attachment resolver, provider/browser sessions | Not portable as-is; requires an Android member/provider runtime |
| DM | Native DM manager and member session state | Requires a new Android-compatible DM adapter |
| Group routing | Existing JS routing and room modules | Routing logic is portable JS, but requires a real Android roster and send adapter |
| Provider calls | Existing member send queue/session/browser integration | Provider-specific transport and credential storage must be ported; no active provider session is included in the APK |
| Events | Desktop event hub and IPC event publishing | JS event semantics are portable; Android lifecycle/persistence/reconnect need a native host |
| Attachments | Desktop attachment resolver and local file paths | Requires Android Storage Access Framework/content URI support and app-private persistence |
| Project workspace | Electron app paths, folder picker, Node filesystem | Must be replaced with Android SAF and scoped storage |
| Browser automation | Electron native browser / desktop browser sessions | Not available in Android WebView shell; needs a distinct mobile design or explicit unsupported status |
| Terminal / process execution | Node `child_process`, Windows process environment | Must remain unsupported; do not expose arbitrary shell through the Android gateway |
| Git | Desktop Git host and installed Git executable | Separate Android implementation required; not part of first chat milestone |
| Native preview / photo / QA | `require('electron').native(...)` host operations | No equivalent native bridge is currently supplied |

## Recommended first functional slice

Do not attempt full feature parity in one release. The smallest useful, testable first slice is:

1. Android-owned provider configuration (provider type, base URL, model, secret) stored using Keystore-backed encryption.
2. A local Android runtime coordinator with a narrow, explicit API.
3. A real provider-backed single conversation request and response.
4. Persistent conversation history and cancellation/timeout handling.
5. Only after that works: member roster, DM, then group routing.

This slice deliberately does not pretend to preserve the desktop member/browser session semantics. Existing multi-member Muse behavior must be ported as a real adapter before it is advertised as available.

## Acceptance gates

- No placeholder endpoint or fake token.
- No mock success for provider calls.
- Provider secrets never appear in logs, source, or APK resources.
- The app can start and stop its local runtime without a foreground UI race.
- A real provider response is verified on the physical device.
- Unsupported desktop-only features return explicit, user-readable errors.

## Baseline verification
The Stage 27 Android gateway test command was run against the source archive in the working environment: **76 tests passed, 0 failed**. These tests verify the existing remote-gateway boundary and renderer contracts; they do not prove an on-device Gateway exists or that AI chat works.
