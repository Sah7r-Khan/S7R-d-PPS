# S7R-d [PPS] Architecture Overview

S7R-d [PPS] is a modular Python desktop application for managing Android devices over ADB, with optional audio bridging and Premium firmware/repair services.

```mermaid
flowchart TB
    User([Operator])

    subgraph Desktop[Desktop Application - Python / Tkinter]
        App[src/app.py<br/>Application entry point]
        Splash[src/ui/splash_screen.py]
        MainWindow[src/ui/main_window.py<br/>Control Center]

        subgraph Core[Core services]
            Config[src/core/config.py<br/>Configuration]
            Logger[src/core/logger.py<br/>Logging]
            ADB[src/core/adb.py<br/>ADB device operations]
        end

        subgraph Features[Feature modules]
            Audio[src/audio/bridge.py<br/>Audio bridge]
            Premium[src/premium/client.py<br/>Premium API client]
        end
    end

    subgraph External[External systems]
        Android[Android device]
        Mock[Mock Premium server<br/>mock_server / Flask]
        Firmware[Firmware / repair services]
    end

    Assets[assets<br/>Icons and branding]
    Scripts[scripts and s7r_d_project.ps1<br/>Setup and automation]
    Tests[tests / pytest]

    User --> App
    App --> Splash
    App --> MainWindow

    MainWindow --> Config
    MainWindow --> Logger
    MainWindow --> ADB
    MainWindow --> Audio
    MainWindow --> Premium

    ADB -->|ADB commands| Android
    Audio -->|Capture and forwarding| Android

    Premium -->|HTTP / mock API| Mock
    Mock -.->|Development data| Firmware

    Assets --> App
    Assets --> MainWindow
    Scripts -.-> Desktop
    Tests -.-> Desktop

    classDef desktop fill:#1f2937,stroke:#60a5fa,color:#fff
    classDef external fill:#fff7ed,stroke:#f97316,color:#111
    classDef support fill:#f3f4f6,stroke:#6b7280,color:#111

    class App,Splash,MainWindow,Config,Logger,ADB,Audio,Premium desktop
    class Android,Mock,Firmware external
    class Assets,Scripts,Tests support
```

## Component Responsibilities

- **Application entry point:** starts the Tkinter desktop application and splash sequence.
- **Main window:** provides the central UI for device and tool operations.
- **ADB module:** discovers devices and executes Android device commands.
- **Core configuration and logging:** centralize runtime settings and diagnostics.
- **Audio bridge:** connects desktop audio workflows to Android device audio operations.
- **Premium client:** communicates with the optional Premium service; the included Flask server is intended for testing only.
- **Assets and scripts:** provide branding and setup/automation support.
- **Tests:** validate application behavior and supporting modules.

## External Integrations

- **Android devices:** controlled through the Android Debug Bridge (ADB).
- **Mock Premium server:** provides safe local development behavior for Premium workflows.
- **Firmware/repair services:** represented as downstream integrations for approved Premium workflows; firmware flashing must not be performed against the mock server.
