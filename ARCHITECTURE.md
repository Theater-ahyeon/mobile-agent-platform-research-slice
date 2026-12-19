# Recommended architecture

    flowchart LR
        C[Model or Agent Client] --> G[Gateway adapters]
        G --> K[Agent Kernel]
        K --> P[Local Safety Policy]
        P --> V[Observation and Action Verifier]
        V --> A[Executor Adapter]
        A --> U[uiautomator2 / UiAutomation / future Accessibility adapter]
        U --> D[Android device]
        D --> O[Observation frame]
        O --> V
        V --> T[Trace recorder]
        T --> W[Workbench and replay]
        T --> R[Markdown or HTML reports]
        Dev[Android App Toolkit] --> R
        Dev --> K

The first production seam should be the verifier and trace layer around a swappable executor adapter. The current executable adapter uses direct ADB because it keeps the vertical slice small. The executed reuse experiment uses uiautomator2 and proves that it can fill the same device-operation seam after its device APK is built.

The Android App Toolkit should consume the same observation format and report stable IDs, labels, input semantics, list semantics, scrollability and state changes. Gateway protocols, skill registry, OCR and MediaProjection can be added after the verifier and trace invariants are stable.
