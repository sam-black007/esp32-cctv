# ARGUS — ESP32 CCTV Surveillance System

Complete CCTV surveillance solution with multiple deployment options. Supports both **ESP32-S3 hardware** with camera and **Python** for laptop/PC.


## Contents

- [Project Options](#project-options)
- [Quick Start](#quick-start)
- [Hardware Requirements](#hardware-requirements)
- [Features](#features)
- [Arduino IDE Setup](#arduino-ide-setup)
- [Web Interface](#web-interface)
- [Configuration](#configuration)
- [Python Version Features](#python-version-features)
- [License](#license)

**At a glance:** 2 implementations (ESP32-S3 firmware + Python PC) · live `/stream` + `/status` web UI · face-recognition known-face lookup · Twilio SMS alerts (env-configured)

## Project Options

| Version | Description | Best For |
|---------|-------------|----------|
| **Arduino** | Single-file sketch, easy upload | Quick setup, beginners |
| **Python** | Face detection & recognition | Advanced features on PC |

---

## Quick Start

### ESP32-S3 (Arduino IDE)

1. Install **esp32-camera** library
2. Open `arduino/ESP32_CCTV.ino`
3. Edit WiFi & Twilio credentials
4. Upload to ESP32-S3

### Python (Laptop/PC)

```bash
cd python
pip install -r requirements.txt
python cctv_app.py
```

---

## Hardware Requirements

- **ESP32-S3-DevKitC-1** or **ESP32-S3-EYE**
- **OV2640** camera module
- **2.4GHz WiFi** network
- **Twilio account** (for SMS alerts)

### Camera Wiring

```
Camera J1 -> ESP32-S3 GPIO
Y9       -> 16
Y8       -> 17
Y7       -> 18
Y6       -> 12
Y5       -> 10
Y4       -> 8
Y3       -> 9
Y2       -> 11
SIOD     -> 4
SIOC     -> 5
XCLK     -> 15
PCLK     -> 13
VSYNC    -> 6
HREF     -> 7
```

---

## Features

- Live MJPEG video streaming
- Motion detection
- SMS alerts via Twilio
- Modern web dashboard
- Photo capture
- Status monitoring


![ARGUS system architecture](docs/assets/architecture.png)

*System diagram generated from the verified firmware/Python structure in this repo (illustration, not a screenshot).*

---

## Arduino IDE Setup

1. Add board URL: `https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json`
2. Install **esp32** board package
3. Install **esp32-camera** library
4. Select: **ESP32S3 Dev Module**
5. Enable PSRAM, Flash: 8MB

---

## Web Interface

Access at `http://<ESP32_IP>`:

| Route | Description |
|-------|-------------|
| `/` | Dashboard with live stream |
| `/stream` | Full-screen video |
| `/capture` | Download photo |
| `/status` | JSON status data |
| `/testalert` | Send test SMS |

---

## Configuration

Edit the configuration section at top of sketch:

```cpp
#define WIFI_SSID "Your_WiFi"
#define WIFI_PASSWORD "Your_Password"
#define TWILIO_ACCOUNT_SID "Your_SID"
#define TWILIO_AUTH_TOKEN "Your_Token"
#define USER_PHONE_NUMBER "+919876543210"
```

---

## Python Version Features

- Face detection using `face_recognition`
- Face recognition with known faces database
- Interactive face enrollment
- Unknown face image logging
- Environment variable configuration

---

## License

MIT License - sam-black007
