# S7R-d[PPS] â€” Phone â€¢ PC â€¢ Screen Control Center

S7R-d[PPS] is a cross-platform desktop application for managing Android devices (ADB) with advanced telemetry, screen mirroring, audio capture, file management, firmware/permissions tooling, and an optional Premium Tools service for firmware/repair workflows.

This repository contains:
- A modular Python/Tkinter desktop client (src/)
- Mock Premium server (mock_server/) for safe testing
- Assets and branding (assets/)
- Documentation (docs/)
- CI workflows (.github/)

Important
- The default development branch is `development`. Do NOT push to `main` or `stable` directly.
- The mock Premium server is for testing only; it does not perform real firmware flashing.

Quickstart (local)
1. Create and activate a Python virtual environment:
   - python3 -m venv .venv
   - source .venv/bin/activate  (Windows: .venv\Scripts\activate)

2. Install dependencies:
   - pip install -r requirements.txt

3. Run mock premium server (optional):
   - cd mock_server
   - FLASK_APP=app.py FLASK_ENV=development flask run

4. Start the app:
   - python -m src.app

See docs/INSTALL.md for full instructions.

License: MIT
Author: Sah7r-Khan
