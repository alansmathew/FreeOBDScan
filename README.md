# FreeOBDScan

<p align="center">
  <strong>Professional OBD-II Vehicle Scanner</strong><br>
  <em>Terminal-based diagnostic tool — scan, clear, monitor, and explore your vehicle in real time.</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.7%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.7+">
  <img src="https://img.shields.io/badge/Platform-macOS%20%7C%20Linux%20%7C%20Windows-blue?style=for-the-badge" alt="Platform">
  <img src="https://img.shields.io/badge/Status-Stable-green?style=for-the-badge" alt="Status">
  <img src="https://img.shields.io/github/license/alansmathew/FreeOBDScan?style=for-the-badge" alt="License">
</p>

---

## Overview

FreeOBDScan is a fully interactive, arrow-key navigated command-line OBD-II diagnostic tool built in Python. Connect to your vehicle via an ELM327 Bluetooth/USB adapter and access professional-grade diagnostics — no paid software required.

```
  ____   ___  _____        _____  ____   ___  _____        _____  ____   ___
 / ___| / _ \|  ___|      / ____|/ __ \ / _ \|  ___|      / ____|/ __ \ / _ \
| |  _ | | | | |__ _____| (___ | |  | | | | | |__ _____| (___ | |  | | | | |
| |_| || |_| |  _| |_____\___ \| |  | | |_| |  _| |_____\___ \| |  | | |_| |
 \____| \___/|_|            |___/|_|/_|\\___/|_|            |___/ \_\_\_\\___/
```

## Features

### Diagnostic Trouble Codes
- **Scan** stored, pending, and freeze frame DTCs
- **Clear** DTCs with a robust 4-step escalation strategy for stubborn adapters
- **Readiness monitor** status & Check Engine Light (MIL) diagnostics
- **DTC Lookup** — built-in database of fault code definitions

### Live Sensor Data
- **40+ OBD-II PIDs** across 7 sensor groups:
  - Engine RPM, Speed, Load
  - Coolant, Intake, Ambient Temps
  - Fuel system, Trim, Level, Rate
  - MAF, MAP, Throttle Position
  - Timing Advance, O2 Sensors
  - Electrical — Battery Voltage, Control Module Voltage
  - Odometer
- **Real-time dashboard** with multi-gauge view refreshing every 0.5 seconds

### Vehicle Information
- **VIN** (Vehicle Identification Number)
- **Calibration ID** and Verification Numbers (CVN)
- **OBD Compliance Standard** detection
- **Fuel Type** identification
- **Supported Commands** enumeration (discover what your ECU can do)

### On-Board Monitors
- Individual monitor views: O2 Sensors, Catalyst, EGR, VVT, Misfire
- Summary view of all available monitors

### ELM327 Adapter Info
- Firmware version, adapter voltage, protocol details, connection status

## Quick Start

### Prerequisites
- **Python 3.7+**
- An **ELM327** OBD-II adapter (Bluetooth or USB)
- `python-obd` library

### Installation

```bash
# Clone the repository
git clone https://github.com/alansmathew/FreeOBDScan.git
cd FreeOBDScan

# Install dependencies
pip install python-obd

# Run the scanner
python obd_scanner.py
```

### Pair Your Adapter (Bluetooth)

| Platform | Steps |
|----------|-------|
| **macOS** | System Preferences → Bluetooth → Pair your ELM327 |
| **Linux** | `bluetoothctl` → `scan on` → `pair XX:XX:XX:XX:XX:XX` |
| **Windows** | Settings → Devices → Add Bluetooth or other device |

## Usage

Navigate the menu using your **arrow keys**:

| Key | Action |
|-----|--------|
| ↑ / ↓ | Move selection |
| Enter | Select / Confirm |
| Esc | Back / Cancel |

### Example Session

```
1. Connect to vehicle
2. Scan DTCs
3. View Live Data
4. Clear Fault Codes
5. Vehicle Info
6. Monitor Tests
7. Adapter Info
8. Disconnect
```

## Connection Options

| Mode | Description |
|------|-------------|
| **Auto** | Automatically detects connected ELM327 adapter |
| **Port Scan** | Scans all available serial ports |
| **Manual** | Enter a custom serial port path |

## Technical Details

- **Single-file architecture** — all logic in one portable Python script
- **Cross-platform** — works on macOS, Linux, and Windows
- **No TUI dependencies** — terminal rendering via ANSI escape codes
- **Graceful cleanup** — signal handlers ensure adapter disconnection on exit
- **Safe querying** — all queries are wrapped in exception handling

## Supported Protocols

| Protocol | Description |
|----------|-------------|
| CAN (ISO 15765) | 11-bit & 29-bit IDs |
| ISO 9141-2 | Legacy protocol |
| ISO 14230 (KWP2000) | Key Word Protocol |
| SAE J1850 | PWM & VPW variants |

## Requirements

```
python >= 3.7
python-obd >= 0.7
```

## Roadmap

- [ ] Session logging and history
- [ ] CSV / JSON data export
- [ ] Custom PID definitions
- [ ] Multi-vehicle profiles
- [ ] Graph-based live data visualization
- [ ] Packaging as a CLI tool (`pip install freeobdscan`)

## Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.

```bash
# Fork & clone
git clone https://github.com/YOUR_USERNAME/FreeOBDScan.git

# Create a branch
git checkout -b feature/your-feature

# Commit and push
git commit -m "Add your feature"
git push origin feature/your-feature

# Open a Pull Request
```

## Disclaimer

> This tool is provided **as-is** for educational and diagnostic purposes. Always consult a qualified mechanic for vehicle repairs. The authors are not responsible for any damage to your vehicle or adapter.

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

<p align="center">
  Built with ❤️ by <a href="https://github.com/alansmathew">alansmathew</a>
</p>
