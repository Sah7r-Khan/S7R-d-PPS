<p align="center">
  <img src="assets/logo/logo-full.svg" alt="S7R-d [PPS] logo" width="720">
</p>

<h1 align="center">S7R-d [PPS]</h1>

<p align="center">
  <strong>Phone • PC • Screen Control Center</strong><br>
  A Python desktop toolkit for Android device management over ADB.
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#documentation">Documentation</a> •
  <a href="#development">Development</a>
</p>

## Features

- Discover and inspect connected Android devices through ADB
- Capture device screenshots
- Run shell commands through the desktop interface
- Explore device files
- Start and stop PC-side audio capture with multiple fallback modes
- View basic device telemetry
- Download and manage ADB tools through the Environment tab
- Explore Premium and firmware workflows against the included mock server

> [!IMPORTANT]
> The bundled mock Premium server is for local testing only. It does not flash firmware or replace official manufacturer repair tools.

## Requirements

- Windows, macOS, or Linux
- Python 3.10+
- ADB available in `PATH`, or the in-app Environment tools
- An Android device with USB debugging enabled

## Quick Start

```bash
git clone https://github.com/Sah7r-Khan/S7R-d-PPS.git
cd S7R-d-PPS
python -m venv .venv
```

Activate the environment:

- Windows: `.venv\Scripts\activate`
- macOS/Linux: `source .venv/bin/activate`

Install and run:

```bash
python -m pip install -r requirements.txt
python -m src.app
```

The mock Premium service is optional:

```bash
cd mock_server
flask --app app.py run
```

## Project Structure

```text
src/
  app.py                 Application entry point
  core/                  ADB, configuration, and logging
  audio/                 PC audio bridge
  premium/               Premium API client
  ui/                    Tkinter interface
mock_server/             Safe local Premium API
assets/                  Branding and icons
docs/                    Installation and project guides
tests/                   pytest test suite
scripts/                 Setup and automation helpers
```

## Documentation

- [Installation guide](docs/INSTALL.md)
- [User guide](docs/USER_GUIDE.md)
- [Developer guide](docs/DEVELOPER_GUIDE.md)
- [Architecture](ARCHITECTURE.md)
- [Contributing](docs/CONTRIBUTING.md)
- [Security](docs/SECURITY.md)
- [Changelog](docs/CHANGELOG.md)

## Development

The primary development branch is `development`.

```bash
git switch development
python -m venv .venv
python -m pip install -r requirements.txt
pytest tests/
```

See [DEVELOPMENT.md](DEVELOPMENT.md) for branch and contribution conventions.

## Safety

This project is a control and testing toolkit. Only use device operations on hardware you own or are authorized to manage. Firmware operations must be performed only through trusted, official, and appropriate tooling.

## License

Released under the [MIT License](LICENSE).
