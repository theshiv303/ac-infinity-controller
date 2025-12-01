# AC Infinity Controller - Windows GUI

A modern Windows desktop application for controlling AC Infinity devices. This application supports both **Wi-Fi connected AI Controllers** and **Bluetooth connected Controller 69 Pro** devices.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Platform](https://img.shields.io/badge/Platform-Windows_Only-lightgrey.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

> ⚡ **Note:** This project was vibe coded with **Claude 4.5 Opus (High)** using **Cursor** to explore what's possible with AI-assisted development. It was created as an experiment and is provided as-is without ongoing maintenance.

## Features

- 🌐 **Wi-Fi Connection** - Connect to AI Controllers using your AC Infinity account
- 🔵 **Bluetooth Connection** - Direct connection to Controller 69 Pro devices
- 📊 **Real-time Monitoring** - View temperature, humidity, VPD, and device speed/intensity
- 🎚️ **Device Control** - Adjust fan speeds or light intensity from 0-10
- 🔄 **Mode Selection** - Switch between Off, On, Auto, Timer, Cycle, Schedule, and VPD modes
- 💾 **Secure Credentials** - Optionally save login credentials to Windows Credential Manager
- 📍 **Port Status** - Visual indicators showing power state (Running/Standby/Off) for each port
- 🌙 **Modern Dark UI** - Clean, modern interface with AC Infinity branding colors

## Platform Support

⚠️ **Windows Only** - This application is currently designed and tested only for Windows 10/11. It uses Windows-specific features like Windows Credential Manager for secure credential storage.

## Supported Devices

### Wi-Fi (via AC Infinity Account)
- Controller AI+ (CTR89Q)
- Outlet Controller AI (AC-ADA4)
- Outlet Controller AI+ (AC-ADA8)
- Controller 69 Pro (CTR69P) - when connected to Wi-Fi
- Controller 69 Pro+ (CTR69Q)

### Bluetooth (Direct Connection)
- Controller 69 Pro (CTR69P)

## Installation

### Option 1: Download Pre-built Executable (Easiest)

1. Go to the [Releases](https://github.com/theshiv303/ac-infinity-controller/releases) page
2. Download `AC-Infinity-Controller.exe` from the latest release
3. Run the executable - no Python installation required!

### Option 2: Run from Source

#### Prerequisites
- Python 3.10 or higher
- Windows 10/11
- Bluetooth adapter (for Bluetooth connections)

#### Setup

1. Clone or download this repository:
```bash
git clone https://github.com/theshiv303/ac-infinity-controller.git
cd ac-infinity-controller
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the application:
```bash
python main.py
```

## Usage

### Connecting via Wi-Fi

1. Click the **📶 Wi-Fi Login** button in the header
2. Enter your AC Infinity account email and password
3. Optionally check "Remember me" to save credentials securely
4. Your controllers will appear in the sidebar

### Connecting via Bluetooth

1. Ensure your Controller 69 Pro is in pairing mode (hold Bluetooth button until flashing)
2. Click the **🔵 Bluetooth** button to scan for devices
3. Discovered devices will appear in the sidebar

### Controlling Devices

1. Select a controller from the sidebar
2. Choose the device port (Port 1-8 depending on controller)
3. View the port status indicator (Running/Standby/Off)
4. Use the slider to adjust speed or intensity
5. Select an operating mode from the mode buttons

## Project Structure

```
AC Infinity/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── README.md              # This file
└── src/
    ├── api/
    │   ├── __init__.py
    │   ├── constants.py    # API constants and enums
    │   ├── wifi_client.py  # Wi-Fi API client
    │   └── bluetooth_client.py  # Bluetooth client
    ├── gui/
    │   ├── __init__.py
    │   ├── app.py          # Main application window
    │   ├── components.py   # Reusable UI components
    │   └── theme.py        # Colors, fonts, styling
    └── utils/
        └── credentials.py  # Windows Credential Manager integration
```

## API Reference

This application uses two communication methods:

### Wi-Fi API
The Wi-Fi API communicates with AC Infinity's cloud servers (`acinfinityserver.com`). This is the same API used by the official AC Infinity mobile app.

**Endpoints used:**
- `/api/user/appUserLogin` - Authentication
- `/api/user/devInfoListAll` - Get all controllers
- `/api/dev/getdevModeSettingList` - Get device settings
- `/api/dev/addDevMode` - Update device settings
- `/api/dev/modeAndSetting` - Update AI controller settings

### Bluetooth Protocol
The Bluetooth protocol uses BLE (Bluetooth Low Energy) with custom GATT characteristics:
- Read UUID: `70d51002-2c7f-4e75-ae8a-d758951ce4e0`
- Write UUID: `70d51001-2c7f-4e75-ae8a-d758951ce4e0`

## Building Releases

This project uses GitHub Actions to automatically build Windows executables. To create a new release:

```bash
git tag v1.0.0 or git tag -a v1.0.0 -m "Release version 1.0.0"
git push origin v1.0.0
```

This will trigger a build and create a new Release with the `.exe` file attached.

## Acknowledgments

- [jquast/acinf](https://github.com/jquast/acinf) - Original Bluetooth protocol reverse engineering
- [dalinicus/homeassistant-acinfinity](https://github.com/dalinicus/homeassistant-acinfinity) - Wi-Fi API documentation
- [keithah/homebridge-acinfinity](https://github.com/keithah/homebridge-acinfinity) - Additional API insights

## Disclaimer

This software is not affiliated with AC Infinity. AC Infinity is a trademark of AC Infinity Inc. This software is provided "as is" without warranty of any kind. Use at your own risk.

This is an experimental project created to explore AI-assisted development and is not actively maintained.

## License

MIT License - See LICENSE file for details.
