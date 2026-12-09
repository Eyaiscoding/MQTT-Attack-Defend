# Hardware Testing Guide

**SUP'COM MIT Project 4: MQTT Attack & Defense**  
Complete testing workflow for ESP32 + Raspberry Pi 4 Model B integration

---

## Table of Contents

1. [Raspberry Pi 4 Model B Docker Setup](#1-raspberry-pi-4-model-b-docker-setup)
2. [Arduino IDE Setup](#2-arduino-ide-setup)
3. [Hardware Wiring Verification](#3-hardware-wiring-verification)
4. [Phase 1: Vulnerable Testing](#4-phase-1-vulnerable-testing)
5. [Attack Demonstrations](#5-attack-demonstrations)
6. [Phase 2: Hardened TLS/mTLS Testing](#6-phase-2-hardened-tlsmtls-testing)
7. [Dashboard Access](#7-dashboard-access)
8. [Troubleshooting](#8-troubleshooting)

---

## 1. Raspberry Pi 4 Model B Docker Setup

### 1.1 Initial Environment Setup

**Note:** Fresh Raspberry Pi OS install will receive a new DHCP IP. Check with `hostname -I` on the Pi, or use `raspberrypi.local` if mDNS is available on your network.

SSH into your Raspberry Pi 4 Model B (via PuTTY or terminal):

```bash
# Find your Pi 4's IP address first (run on the Pi directly or check your router)
hostname -I

# Then connect via SSH (replace <YOUR_PI_IP> with actual IP)
ssh pi@<YOUR_PI_IP>
# Or try mDNS (if your network supports it):
ssh pi@raspberrypi.local
```

Navigate to the project directory:

```bash
cd ~/MQTT-Attack-Defend  # Or your project path
```

### 1.2 Configure Environment Variables

Set the required environment variables for hardware mode:

```bash
# IMPORTANT: Replace with your Raspberry Pi 4's actual IP address
# Find it with: hostname -I
export LAB_BIND_IP=<YOUR_PI_IP>  # e.g., 192.168.1.145 or use raspberrypi.local
export DEVICE_SOURCE=hardware
export MQTT_CERT_DIR=./.local/hardware-pki
```

**Optional**: Add these to `~/.bashrc` for persistence:

```bash
# Replace <YOUR_PI_IP> with your actual Pi 4's IP address
echo 'export LAB_BIND_IP=<YOUR_PI_IP>' >> ~/.bashrc
echo 'export DEVICE_SOURCE=hardware' >> ~/.bashrc
echo 'export MQTT_CERT_DIR=./.local/hardware-pki' >> ~/.bashrc
source ~/.bashrc
```

### 1.3 Install Docker and Docker Compose (if not installed)

Check if Docker is installed:

```bash
docker --version
docker compose version
```

If not installed, install Docker (compatible with Raspberry Pi OS 64-bit Bookworm on Pi 4):

```bash
# Update package list
sudo apt update

# Install Docker using official convenience script
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Add your user to docker group (avoid sudo)
sudo usermod -aG docker $USER

# Log out and back in, then verify
docker --version
```

**Note:** The Raspberry Pi 4 Model B has slightly lower CPU throughput than the Pi 5, but TLS handshake and MQTT broker performance for a single ESP32 node is virtually unaffected.

### 1.4 Phase 1: Start Vulnerable Broker

Start the vulnerable MQTT broker (port 1883, no TLS, no authentication):

```bash
docker compose -f compose.yaml -f compose.vulnerable.yaml up -d --build --wait --wait-timeout 60
```

Verify containers are running:

```bash
docker ps
```

Expected output should show containers:
- `mosquitto` (port 1883)
- `dashboard` (port 8000)

Check broker logs:

```bash
docker logs mosquitto
```

Expected: `mosquitto version X.X.X running` and listening on port `1883`.

### 1.5 Phase 2: Start Hardened Broker (later)

**Stop Phase 1 first** before starting Phase 2:

```bash
docker compose -f compose.yaml -f compose.vulnerable.yaml down
```

Start the hardened MQTT broker (port 8883, TLS + mTLS + ACLs):

```bash
docker compose -f compose.yaml -f compose.hardened.yaml up -d --build --wait --wait-timeout 60
```

Verify:

```bash
docker ps
docker logs mosquitto
```

Expected: Mosquitto listening on port `8883` with TLS enabled.

---

## 2. Arduino IDE Setup

### 2.1 Install Arduino IDE 2.x

Download and install Arduino IDE 2.x from:  
[https://www.arduino.cc/en/software](https://www.arduino.cc/en/software)

### 2.2 Add ESP32 Board Support

1. Open Arduino IDE
2. Go to **File → Preferences**
3. In "Additional Boards Manager URLs", add:

```
https://espressif.github.io/arduino-esp32/package_esp32_index.json
```

4. Click **OK**
5. Go to **Tools → Board → Boards Manager**
6. Search for `ESP32`
7. Install **"ESP32 by Espressif Systems"** (latest version, e.g., 2.0.x or 3.0.x)

### 2.3 Install Required Libraries

Go to **Tools → Manage Libraries** and install:

| Library | Version | Purpose |
|---------|---------|---------|
| **PubSubClient** | 2.8 | MQTT client |
| **ArduinoJson** | 6.21.5 | JSON serialization |
| **DHT sensor library** | by Adafruit | DHT11 sensor support |
| **Adafruit Unified Sensor** | by Adafruit | Required by DHT library |

**Installation steps for each library:**
1. Click **Tools → Manage Libraries**
2. Search for the library name
3. Select the correct version
4. Click **Install**

### 2.4 Select ESP32 Board

1. Connect ESP32 to your computer via USB
2. In Arduino IDE, go to **Tools → Board → ESP32 Arduino**
3. Select **"ESP32 Dev Module"**
4. Go to **Tools → Port**
5. Select the COM port for your ESP32 (e.g., `COM3` on Windows, `/dev/ttyUSB0` on Linux)

---

## 3. Hardware Wiring Verification

### 3.1 DHT11 Temperature & Humidity Sensor

| DHT11 Pin | ESP32 Pin | Notes |
|-----------|-----------|-------|
| **VCC** | **3V3** | Power (3.3V) |
| **DATA** | **GPIO 4** | Data signal (10kΩ pull-up to 3.3V recommended) |
| **GND** | **GND** | Ground |

**Pull-up Resistor:** A 10kΩ resistor between DATA (GPIO 4) and 3.3V is recommended for stable readings. Some DHT11 modules have built-in pull-up resistors.

### 3.2 Onboard LED (Relay Control)

The ESP32 DevKit V1 has a built-in LED on **GPIO 2**. No external wiring needed.

- **GPIO 2 HIGH** → LED ON
- **GPIO 2 LOW** → LED OFF

### 3.3 USB Programming Connection

Connect ESP32 to your computer via **USB micro cable** for:
- Firmware upload
- Serial Monitor debugging (115200 baud)

### 3.4 Wiring Diagram Summary

```
ESP32 DevKit V1
┌─────────────────────┐
│                     │
│  3V3 ────────── VCC (DHT11)
│  GPIO 4 ──────── DATA (DHT11)
│  GND ────────── GND (DHT11)
│                     │
│  GPIO 2 (Onboard LED)
│                     │
│  USB ───────── Computer (programming)
└─────────────────────┘
```

**Note:** No external relay module is used in this project. We use the onboard LED on GPIO 2 for visual confirmation of relay commands.

---

## 4. Phase 1: Vulnerable Testing

### 4.1 Configure Firmware

1. Open `firmware-vulnerable-arduino/firmware-vulnerable.ino` in Arduino IDE
2. Edit the configuration section at the top:

```cpp
// Wi-Fi Credentials
#define YOUR_WIFI_SSID "YourActualWiFiName"
#define YOUR_WIFI_PASSWORD "YourActualWiFiPassword"

// MQTT Broker Configuration (Raspberry Pi)
// IMPORTANT: Replace with your Raspberry Pi 4's actual IP address.
// On the Pi, run: hostname -I
// Or use mDNS: "raspberrypi.local" (may not work on all networks)
#define MQTT_SERVER "raspberrypi.local"  // or your Pi 4's IP address
```

Replace:
- `YOUR_WIFI_SSID` with your Wi-Fi network name
- `YOUR_WIFI_PASSWORD` with your Wi-Fi password
- Confirm `MQTT_SERVER` matches your Raspberry Pi 4's IP address (from `hostname -I`)

### 4.2 Upload Firmware to ESP32

1. Connect ESP32 to computer via USB
2. Select correct board and port (Tools → Board → ESP32 Dev Module, Tools → Port)
3. Click **Upload** button (or Sketch → Upload)
4. Wait for compilation and upload to complete

### 4.3 Verify Operation via Serial Monitor

1. Open **Tools → Serial Monitor**
2. Set baud rate to **115200**
3. Press **RST button** on ESP32 to restart

**Expected Serial Output:**

```
========================================
ESP32 MQTT IoT Node - Phase 1 (Vulnerable)
SUP'COM Project 4: Attack & Defense
========================================

[GPIO] Relay pin initialized (GPIO 2)
[DHT11] Sensor initialized (GPIO 4)
[WIFI] Connecting to SSID: YourWiFi
..
[WIFI] Connected in 2345 ms
[WIFI] IP Address: <YOUR_PI_NETWORK>.XXX
[WIFI] Signal Strength (RSSI): -45 dBm
[MQTT] Broker configured: <YOUR_PI_IP>:1883
[MQTT] Attempting connection to <YOUR_PI_IP>:1883...
[MQTT] Connected in 234 ms
[MQTT] Client ID: ESP32_Node_01
[MQTT] Subscribed to: iot/projet4/actionneurs/relais (QoS 1)
[HEAP] Free heap memory: 234567 bytes
[STATUS] Publishing node status...
[SYSTEM] Initialization complete. Entering main loop...

--- Sensor Reading Cycle ---
[DHT11] Temperature: 24.5°C
[DHT11] Humidity: 55.0%
Temperature : 24.5 C | Humidite : 55.0 %
[PUBLISH] Topic: iot/projet4/capteurs/temperature
[PUBLISH] Payload: {"temp":24.5,"hum":55.0,"uptime":5}
[PUBLISH] Publish time: 12 ms
[PUBLISH] ✓ Success
[HEAP] Free heap: 234567 bytes
--- End Sensor Cycle ---
```

**Key indicators:**
- `[WIFI] Connected` → Wi-Fi connection successful
- `[MQTT] Connected` → MQTT broker connection successful (port 1883)
- `[DHT11] Temperature: X.X°C` → Sensor readings every 2 seconds
- `[PUBLISH] ✓ Success` → Data published to broker

### 4.4 Test Relay Control

#### Method 1: Via MQTT Command Line (from Raspberry Pi)

SSH into the Raspberry Pi and run:

```bash
# Replace <YOUR_PI_IP> with your actual Pi 4's IP address
mosquitto_pub -h <YOUR_PI_IP> -p 1883 -t iot/projet4/actionneurs/relais -m "ON"
```

**Expected:**
- ESP32 Serial Monitor shows: `[RELAY] Command: Turn ON`
- GPIO 2 LED turns **ON** (visible on ESP32 board)
- Relay state published: `{"relay":"ON","timestamp":...}`

Turn OFF:

```bash
mosquitto_pub -h <YOUR_PI_IP> -p 1883 -t iot/projet4/actionneurs/relais -m "OFF"
```

**Expected:**
- LED turns **OFF**
- Serial Monitor: `[RELAY] Command: Turn OFF`

#### Method 2: Via Dashboard (see Section 7)

Access dashboard at `http://<YOUR_PI_IP>:8000` and click ON/OFF buttons.

### 4.5 Verify MQTT Topics

Subscribe to all topics on the Raspberry Pi to see MQTT traffic:

```bash
mosquitto_sub -h <YOUR_PI_IP> -p 1883 -t '#' -v
```

**Expected output:**

```
iot/projet4/capteurs/temperature {"temp":24.5,"hum":55.0,"uptime":5}
iot/projet4/status {"state":"online","ip":"<YOUR_PI_NETWORK>.XXX","rssi":-45,"heap":234567,"uptime":5,"client_id":"ESP32_Node_01"}
iot/projet4/actionneurs/relais ON
iot/projet4/actionneurs/relais/state {"relay":"ON","timestamp":10}
```

---

## 5. Attack Demonstrations

⚠️ **WARNING:** Perform these tests ONLY on your isolated lab network. Do not perform attacks on production networks or networks you do not own.

### 5.1 Wireshark: Plaintext MQTT Sniffing

**Objective:** Demonstrate that Phase 1 MQTT traffic is unencrypted and visible in Wireshark.

**On Raspberry Pi or Windows PC on same network:**

1. Install Wireshark:
   ```bash
   sudo apt install wireshark  # Raspberry Pi
   # Or download from wireshark.org for Windows
   ```

2. Start capture on the network interface (e.g., `eth0` or `wlan0`)

3. Apply display filter:
   ```
   tcp.port == 1883
   ```

4. Observe MQTT packets:
   - **CONNECT** packet with client ID `ESP32_Node_01`
   - **PUBLISH** packets with **plaintext JSON payloads**:
     - `{"temp":24.5,"hum":55.0,"uptime":...}`
   - **SUBSCRIBE** packet to `iot/projet4/actionneurs/relais`

**Key Finding:** All MQTT data (topics, payloads, client IDs) is visible in cleartext.

### 5.2 Unauthorized Publish (No Authentication)

**Objective:** Demonstrate that any client can publish without authentication.

From Raspberry Pi:

```bash
mosquitto_pub -h <YOUR_PI_IP> -p 1883 -t iot/projet4/actionneurs/relais -m "ON"
```

**Result:** Command succeeds without requiring username/password. LED toggles.

**Security Issue:** No access control. Any device on the network can control actuators or inject fake sensor data.

### 5.3 Wildcard Subscription (No Authorization)

**Objective:** Demonstrate that any client can subscribe to all topics.

From Raspberry Pi:

```bash
mosquitto_sub -h <YOUR_PI_IP> -p 1883 -t '#' -v
```

**Result:** All MQTT traffic from all clients is visible.

**Security Issue:** No topic-level authorization. Sensitive data (temperature, status) exposed to any network client.

### 5.4 MITM (Man-in-the-Middle) Attack Concept

**Tools:** ARP spoofing (e.g., `arpspoof`, `ettercap`), packet modification tools

**Attack Flow:**
1. Attacker positions themselves between ESP32 and broker via ARP spoofing
2. Intercepts MQTT PUBLISH packets with sensor data
3. Modifies payload (e.g., changes temperature from 24°C to 50°C)
4. Forwards modified packet to broker
5. Dashboard displays fake data

**Demonstration:**
- Conceptual only (do not execute unless on isolated test network)
- In Wireshark, show that MQTT packets are plaintext and could be modified
- Explain that Phase 2 TLS prevents this by encrypting and authenticating packets

---

## 6. Phase 2: Hardened TLS/mTLS Testing

### 6.1 Generate PKI Certificates

**On Raspberry Pi (Linux/Bash):**

```bash
cd pki
./generate_certs.sh
```

**On Windows (PowerShell):**

```powershell
cd pki
.\generate_certs.ps1
```

**Output:** Certificates generated in `pki/certs/`:
- `ca.crt` → CA certificate
- `server.crt` / `server.key` → Broker server certificate
- `esp32-client.crt` / `esp32-client.key` → ESP32 client certificate
- `dashboard-client.crt` / `dashboard-client.key` → Dashboard client certificate

### 6.2 Paste Certificates into certs.h

1. Open `firmware-hardened-arduino/certs.h` in a text editor
2. Open `pki/certs/ca.crt` and **copy entire content** (including `-----BEGIN CERTIFICATE-----` and `-----END CERTIFICATE-----`)
3. Paste into `CA_CERT` section in `certs.h`, replacing placeholder:

```cpp
const char CA_CERT[] PROGMEM = R"EOF(
-----BEGIN CERTIFICATE-----
MIIFazCCA1OgAwIBAgIUXXXXXXXXXXXXXXXXXXXXXXXXXXXwDQYJKoZIhvcNAQEL
... [paste actual ca.crt content here] ...
-----END CERTIFICATE-----
)EOF";
```

4. Repeat for `CLIENT_CERT` (paste `esp32-client.crt`) and `CLIENT_KEY` (paste `esp32-client.key`)

**Important:** Keep exact format - do not add or remove newlines or quotes.

**Security step:** After pasting real private keys, protect your modified file from accidental commits:

```bash
# Exclude certs.h locally without affecting the repository .gitignore
echo "firmware-hardened-arduino/certs.h" >> .git/info/exclude
```

This prevents accidentally committing your ESP32 private key when making future changes to the firmware.

### 6.3 Stop Phase 1 and Start Phase 2 Broker

On Raspberry Pi:

```bash
# Stop Phase 1
docker compose -f compose.yaml -f compose.vulnerable.yaml down

# Start Phase 2
docker compose -f compose.yaml -f compose.hardened.yaml up -d --build --wait --wait-timeout 60
```

Verify:

```bash
docker ps
docker logs mosquitto
```

Expected: Mosquitto listening on port `8883` with TLS.

### 6.4 Configure and Upload Hardened Firmware

1. Open `firmware-hardened-arduino/firmware-hardened.ino` in Arduino IDE
2. Edit configuration (same as Phase 1):

```cpp
#define YOUR_WIFI_SSID "YourActualWiFiName"
#define YOUR_WIFI_PASSWORD "YourActualWiFiPassword"

// IMPORTANT: Replace with your Raspberry Pi 4's actual IP address.
// On the Pi, run: hostname -I
// Or use mDNS: "raspberrypi.local" (may not work on all networks)
#define MQTT_SERVER "raspberrypi.local"  // or your Pi 4's IP address
```

3. Verify `certs.h` is in the same directory and contains actual certificates
4. Click **Upload** to flash firmware to ESP32

### 6.5 Verify TLS Operation via Serial Monitor

Open Serial Monitor (115200 baud). Expected output:

```
========================================
ESP32 MQTT IoT Node - Phase 2 (Hardened)
SUP'COM Project 4: Attack & Defense
TLS/mTLS Enabled - Port 8883
========================================

[GPIO] Relay pin initialized (GPIO 2)
[DHT11] Sensor initialized (GPIO 4)
[WIFI] Connected in 2345 ms
[TLS] Configuring TLS/SSL client with certificates...
[TLS] ✓ CA certificate loaded (verify broker identity)
[TLS] ✓ Client certificate loaded (authenticate ESP32)
[TLS] ✓ Client private key loaded
[TLS] Certificate storage in Flash (PROGMEM): 4567 bytes
[TLS]   - CA cert: 1234 bytes
[TLS]   - Client cert: 1234 bytes
[TLS]   - Client key: 2099 bytes
[TLS] TLS client configured successfully

[MQTT] Broker configured: <YOUR_PI_IP>:8883 (TLS enabled)
[MQTT] Attempting TLS connection to <YOUR_PI_IP>:8883...
[MQTT] Client ID (CN): esp32-node-01
[HEAP] Free heap before TLS connection: 234567 bytes
[MQTT] ✓ Connected in 1234 ms (includes TLS handshake)
[MQTT] Client authenticated as: esp32-node-01
[TLS] Handshake successful:
[TLS]   - Protocol: TLS 1.2 (or higher)
[TLS]   - Cipher: Hardware-accelerated AES
[TLS]   - Server certificate: VERIFIED
[TLS]   - Client certificate: AUTHENTICATED
[MQTT] Subscribed to: iot/projet4/actionneurs/relais (QoS 1)
[HEAP] Free heap after TLS connection: 194567 bytes
[HEAP] TLS overhead: 40000 bytes
[HEAP] Minimum free heap: 194567 bytes
```

**Key indicators:**
- `[TLS] ✓ CA certificate loaded` → Certificates loaded successfully
- `[MQTT] ✓ Connected in XXXX ms` → TLS handshake successful (~700-1500 ms)
- `[TLS] Server certificate: VERIFIED` → Broker identity verified
- `[TLS] Client certificate: AUTHENTICATED` → ESP32 authenticated via mTLS
- `[HEAP] TLS overhead: ~40000 bytes` → TLS memory cost (~40-60 KB)

**Note:** The Raspberry Pi 4 Model B has slightly lower CPU throughput than the Pi 5, but TLS handshake times remain nearly identical (~700-1500ms) for this workload.

### 6.6 Test Relay Control (Phase 2)

**Method 1: Via Dashboard** (easiest, see Section 7)

**Method 2: Via MQTT Command Line with Certificates**

This requires the dashboard client certificate:

```bash
mosquitto_pub -h <YOUR_PI_IP> -p 8883 \
  --cafile pki/certs/ca.crt \
  --cert pki/certs/dashboard-client.crt \
  --key pki/certs/dashboard-client.key \
  -t iot/projet4/actionneurs/relais -m "ON"
```

**Without certificates (should FAIL):**

```bash
mosquitto_pub -h <YOUR_PI_IP> -p 8883 -t iot/projet4/actionneurs/relais -m "ON"
```

Expected error: `Connection refused` or `SSL handshake failed`.

**Security Improvement:** Only clients with valid certificates can connect.

### 6.7 Wireshark: Encrypted MQTT Traffic

Apply display filter:

```
tcp.port == 8883
```

**Observed:**
- TLS handshake packets (Client Hello, Server Hello, Certificate Exchange)
- **Application Data** packets (encrypted)
- **No plaintext JSON payloads visible**

**Key Finding:** MQTT topic names and payloads are encrypted. Attackers cannot read sensor data or inject commands.

### 6.8 Verify ACL Restrictions (Advanced)

**Test 1: ESP32 cannot publish to dashboard topics**

Modify `publishSensorData()` in `firmware-hardened.ino` to publish to an unauthorized topic:

```cpp
mqttClient.publish("iot/projet4/unauthorized/test", "HACKED");
```

**Expected:** Publish fails or broker rejects (check Mosquitto logs).

**Test 2: ESP32 cannot subscribe to wildcard topics**

Modify `setup()` to subscribe to `#`:

```cpp
mqttClient.subscribe("#", 1);
```

**Expected:** Broker rejects subscription or ESP32 receives no unauthorized messages.

### 6.9 Performance Metrics Summary

Compare Phase 1 vs Phase 2 metrics from Serial Monitor:

| Metric | Phase 1 (Plaintext) | Phase 2 (TLS) | Overhead |
|--------|---------------------|---------------|----------|
| **MQTT Connect Time** | ~200-500 ms | ~700-1500 ms | +500-1000 ms |
| **Free Heap** | ~230-250 KB | ~190-210 KB | -40-60 KB |
| **Publish Latency** | ~10-30 ms | ~15-45 ms | +5-15 ms |

**Conclusion:** TLS adds ~500-1000 ms handshake time, ~40-60 KB RAM overhead, and ~5-15 ms per message, but provides strong security.

---

## 7. Dashboard Access

### 7.1 Access Dashboard Web Interface

Open a web browser and navigate to:

```
http://<YOUR_PI_IP>:8000
```

Replace `<YOUR_PI_IP>` with your Raspberry Pi 4's actual IP address.

### 7.2 Login Credentials

**Username:** `operator`

**Password:** Read from `.local/operator-password` file on Raspberry Pi:

```bash
cat .local/operator-password
```

Or default password (check your project documentation).

### 7.3 Dashboard Features

**Display Elements:**
- **Temperature Graph:** Real-time temperature data from `iot/projet4/capteurs/temperature`
- **Humidity Graph:** Real-time humidity data
- **Last Reported:** Timestamp of last sensor reading (should update every 2 seconds)
- **Relay Status Indicator:** Shows current relay state (ON/OFF)
- **Mode Label:** Displays "Mode: Vulnerable" (Phase 1) or "Mode: Hardened" (Phase 2)

**Control Elements:**
- **Turn ON Button:** Publishes `ON` to `iot/projet4/actionneurs/relais`
- **Turn OFF Button:** Publishes `OFF` to `iot/projet4/actionneurs/relais`

**Expected Behavior:**
1. Click **Turn ON**
2. Relay state indicator changes to **ON** (green)
3. ESP32 Serial Monitor shows: `[RELAY] Command: Turn ON`
4. GPIO 2 LED on ESP32 turns on
5. Dashboard receives confirmation via `iot/projet4/actionneurs/relais/state`

### 7.4 Verify Live Data

- Graphs should update every 2 seconds with new temperature/humidity points
- If graphs are flat or no data, check:
  - ESP32 is powered and connected to Wi-Fi
  - ESP32 Serial Monitor shows `[PUBLISH] ✓ Success`
  - Broker is running (`docker ps` on Raspberry Pi)

---

## 8. Troubleshooting

### 8.1 Wi-Fi Connection Issues

**Symptom:** Serial Monitor shows `[WIFI] Connection timeout!`

**Solutions:**
1. Verify Wi-Fi credentials in `.ino` file (SSID and password)
2. Check that ESP32 is within Wi-Fi range
3. Check Serial Monitor for RSSI value (should be > -80 dBm for good signal)
4. Try 2.4 GHz Wi-Fi (ESP32 does not support 5 GHz)
5. Restart ESP32 (press RST button)

**Debug command:**

```cpp
Serial.printf("[WIFI] Signal Strength (RSSI): %d dBm\n", WiFi.RSSI());
```

Expected: RSSI > -70 dBm for reliable connection.

### 8.2 MQTT Connection Refused

**Symptom:** `[MQTT] Connection failed, rc=-2` or `rc=-4`

**Phase 1 (Port 1883):**
1. Verify `MQTT_SERVER` matches your Pi 4's actual IP address
2. Check broker is running: `docker ps` (should show `mosquitto` container)
3. Check broker logs: `docker logs mosquitto`
4. Test broker from Raspberry Pi: `mosquitto_sub -h <YOUR_PI_IP> -p 1883 -t '#'`
5. Verify firewall allows port 1883

**Phase 2 (Port 8883 TLS):**
1. All above checks for port 8883
2. Verify certificates are pasted correctly in `certs.h`
3. Check Serial Monitor for `[TLS] ✗ TLS error code: X`
4. Verify CA cert matches between ESP32 and broker
5. Verify client certificate CN is `esp32-node-01` (matches `MQTT_CLIENT_ID`)
6. Check broker logs for TLS handshake errors

**Common error codes:**
- `rc=-4`: Timeout (broker not reachable or wrong IP)
- `rc=-3`: Connection lost
- `rc=-2`: Connection refused (broker not accepting connections)
- `rc=-1`: Disconnected

### 8.3 No Sensor Data / DHT11 Failures

**Symptom:** `[DHT11] ⚠️ Failed to read from sensor!` or `Erreur de lecture DHT11`

**Solutions:**
1. Verify wiring:
   - VCC → 3V3
   - DATA → GPIO 4
   - GND → GND
2. Add 10kΩ pull-up resistor between DATA (GPIO 4) and 3V3
3. Check DHT11 power LED (if equipped) is lit
4. Try different DHT11 module (some are defective)
5. Increase delay in `setup()` before first read:
   ```cpp
   dht.begin();
   delay(2000);  // Allow sensor to stabilize
   ```

**Debug test:** Upload a minimal DHT11 test sketch to verify sensor hardware.

### 8.4 Relay Not Responding

**Symptom:** No LED toggle when sending ON/OFF commands

**Solutions:**
1. Verify GPIO 2 LED is working (should blink during boot on some ESP32 boards)
2. Check Serial Monitor for `[RELAY] Command: Turn ON` messages
3. Verify relay state is published: `[RELAY] State published: {"relay":"ON",...}`
4. Test GPIO 2 manually:
   ```cpp
   digitalWrite(PIN_RELAY, HIGH);
   delay(1000);
   digitalWrite(PIN_RELAY, LOW);
   ```
5. If using external relay module (not in this project), check relay wiring and logic level

### 8.5 Dashboard Shows No Data

**Symptom:** Dashboard graphs are empty or "Last Reported" is very old (> 16 seconds)

**Solutions:**
1. Check ESP32 is publishing data (Serial Monitor: `[PUBLISH] ✓ Success`)
2. Verify broker is running: `docker ps`
3. Subscribe to topics on Raspberry Pi to verify data flow:
   ```bash
   mosquitto_sub -h <YOUR_PI_IP> -p 1883 -t 'iot/projet4/capteurs/temperature' -v
   # Or port 8883 with certificates for Phase 2
   ```
4. Check dashboard logs: `docker logs dashboard`
5. Refresh dashboard page (Ctrl+F5)
6. Verify dashboard environment variable `LAB_BIND_IP=<YOUR_PI_IP>` is set correctly

### 8.6 TLS Certificate Errors

**Symptom (Phase 2):** `[TLS] ✗ TLS error code: -1` or certificate verification failed

**Solutions:**
1. **Verify certificate format in certs.h:**
   - Each cert must include `-----BEGIN ...-----` and `-----END ...-----`
   - No extra quotes or characters
   - Use raw string literal `R"EOF(...)EOF"`

2. **Check certificate CN matches client ID:**
   ```bash
   openssl x509 -in pki/certs/esp32-client.crt -noout -subject
   ```
   Expected: `CN=esp32-node-01` (matches `MQTT_CLIENT_ID` in .ino)

3. **Verify CA cert matches between ESP32 and broker:**
   ```bash
   # Compare fingerprints
   openssl x509 -in pki/certs/ca.crt -noout -fingerprint
   ```

4. **Check broker is using correct server certificate:**
   ```bash
   openssl s_client -connect <YOUR_PI_IP>:8883 -CAfile pki/certs/ca.crt
   ```
   Expected: `Verify return code: 0 (ok)`

5. **Verify certificate dates are valid:**
   ```bash
   openssl x509 -in pki/certs/esp32-client.crt -noout -dates
   ```

6. **Ensure ESP32 clock is synchronized (TLS requires valid time):**
   - Add NTP time sync in firmware (optional for local testing)
   - Or ensure certificates have wide validity window (10 years default in scripts)

### 8.7 Insufficient Heap Memory

**Symptom:** `[WARNING] Low heap memory! TLS connection may fail.` or ESP32 crashes/reboots

**Solutions:**
1. Check free heap before TLS connection (should be > 60,000 bytes)
2. Reduce `StaticJsonDocument` buffer sizes if not needed
3. Disable debug Serial prints in production firmware
4. Use `ESP.getFreeHeap()` to monitor memory usage
5. Consider using external PSRAM if available on your ESP32 variant

### 8.8 Docker Compose Errors

**Symptom:** `docker compose up` fails or containers not starting

**Solutions:**
1. Check Docker is running: `sudo systemctl status docker`
2. Verify environment variables are set:
   ```bash
   echo $LAB_BIND_IP
   echo $DEVICE_SOURCE
   ```
3. Check compose file syntax: `docker compose config`
4. View detailed logs: `docker compose logs`
5. Remove old containers and rebuild:
   ```bash
   docker compose down
   docker system prune -f
   docker compose up -d --build
   ```

### 8.9 Compilation Errors in Arduino IDE

**Symptom:** Sketch does not compile, error messages in console

**Common Errors:**

**1. `certs.h: No such file or directory`**
- Solution: Ensure `certs.h` is in the same folder as `firmware-hardened.ino`

**2. `'CA_CERT' was not declared in this scope`**
- Solution: Verify `certs.h` contains all three constants: `CA_CERT`, `CLIENT_CERT`, `CLIENT_KEY`

**3. `PubSubClient.h: No such file or directory`**
- Solution: Install PubSubClient library via Library Manager

**4. `ArduinoJson.h: No such file or directory`**
- Solution: Install ArduinoJson 6.21.5 via Library Manager

**5. `'StaticJsonDocument' does not name a type`**
- Solution: Ensure ArduinoJson version is 6.x (not 5.x or 7.x)

**6. Board not found errors**
- Solution: Install ESP32 board support via Boards Manager

---

## Summary Checklist

### Phase 1 (Vulnerable) Testing
- [ ] Raspberry Pi Docker containers running (port 1883)
- [ ] Arduino IDE configured with ESP32 board and libraries
- [ ] DHT11 wired to GPIO 4, power, and ground
- [ ] Firmware uploaded and Serial Monitor shows successful connection
- [ ] Sensor data publishing every 2 seconds
- [ ] Relay control works via mosquitto_pub or dashboard
- [ ] Wireshark shows plaintext MQTT traffic
- [ ] Unauthorized publish/subscribe succeeds (demonstrates vulnerability)

### Phase 2 (Hardened) Testing
- [ ] PKI certificates generated with generate_certs.ps1 or .sh
- [ ] Certificates pasted into certs.h (CA, client cert, client key)
- [ ] Hardened broker running on port 8883
- [ ] Hardened firmware uploaded to ESP32
- [ ] Serial Monitor shows TLS handshake successful
- [ ] TLS performance metrics logged (handshake time, heap overhead)
- [ ] Relay control works via dashboard (with authentication)
- [ ] Unauthorized mosquitto_pub fails (demonstrates security)
- [ ] Wireshark shows encrypted Application Data only
- [ ] ACL restrictions verified (ESP32 limited to sensor topics)

### Documentation
- [ ] Performance comparison recorded (Phase 1 vs Phase 2)
- [ ] Screenshots captured (Serial Monitor, Wireshark, dashboard)
- [ ] Attack scenarios documented (eavesdropping, spoofing, MitM concept)
- [ ] TLS metrics recorded (RAM usage, handshake latency)

---

**End of Hardware Testing Guide**

For further assistance, refer to:
- Project repository: https://github.com/Eyaiscoding/MQTT-Attack-Defend
- Mosquitto documentation: https://mosquitto.org/documentation/
- ESP32 Arduino documentation: https://docs.espressif.com/projects/arduino-esp32/
