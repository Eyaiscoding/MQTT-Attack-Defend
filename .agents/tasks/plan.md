# Implementation Plan: PlatformIO to Arduino IDE Firmware Conversion

This task converts two PlatformIO ESP32 firmware projects (vulnerable and hardened phases) to Arduino IDE .ino sketches with Wi-Fi integration and comprehensive hardware testing documentation.

## Context

- **Source**: PlatformIO projects in `firmware-vulnerable/src/main.cpp` and `firmware-hardened/src/main.cpp`
- **Target**: Arduino IDE sketches in `firmware-vulnerable-arduino/` and `firmware-hardened-arduino/`
- **Hardware**: ESP32 DevKit V1 + DHT11 (GPIO 4) + onboard LED (GPIO 2)
- **Network**: Raspberry Pi 4 Model B at <YOUR_PI_IP> running Mosquitto (port 1883 vulnerable, 8883 hardened)
- **MQTT Contract**: Defined in `docs/mqtt-contract.md` - must be preserved exactly

## Implementation Plan

- [ ] 1. Convert vulnerable firmware to Arduino IDE format.
      Create `firmware-vulnerable-arduino/firmware-vulnerable.ino` from `firmware-vulnerable/src/main.cpp`. Remove PlatformIO-specific includes (Arduino.h implicit in .ino). Add user configuration block at top: `#define YOUR_WIFI_SSID`, `YOUR_WIFI_PASSWORD`, `MQTT_SERVER "raspberrypi.local"` (or user's actual Pi 4 IP address - see hostname -I). Preserve all MQTT topics from mqtt-contract.md: `iot/projet4/capteurs/temperature`, `iot/projet4/status`, `iot/projet4/actionneurs/relais`, `iot/projet4/actionneurs/relais/state`. Keep GPIO defines: `DHT_PIN 4`, `RELAY_PIN 2`. Maintain client ID `ESP32_Node_01`, port 1883, Serial 115200. Port all functions: `setupWiFi()`, `reconnectMQTT()`, `mqttCallback()`, `publishSensorData()`, `publishStatus()`, `controlRelay()`, `publishRelayState()`. Preserve JSON structure using `StaticJsonDocument<200>` for sensor data (temp/hum/uptime), status (state/ip/rssi/heap/uptime/client_id), relay state (relay/timestamp).
      Files: `c:\Users\user\Desktop\Projet IOT\MQTT-Attack&Defend\firmware-vulnerable-arduino\firmware-vulnerable.ino`
      Verify: Open in Arduino IDE 2.x, select board "ESP32 Dev Module", run Sketch > Verify/Compile. Expect 0 errors. Check compilation includes WiFi, PubSubClient, DHT, ArduinoJson libraries.

- [ ] 2. Convert hardened firmware to Arduino IDE format with TLS support.
      Create `firmware-hardened-arduino/firmware-hardened.ino` from `firmware-hardened/src/main.cpp`. Add `#include <WiFiClientSecure.h>` after WiFi.h, add `#include "certs.h"`. Use same user config block as vulnerable firmware but set port 8883 and client ID `esp32-node-01` (lowercase with hyphens to match certificate CN per mqtt-contract.md). Declare `WiFiClientSecure espClient` instead of `WiFiClient`. Port `setupTLS()` function with `espClient.setCACert(CA_CERT)`, `espClient.setCertificate(CLIENT_CERT)`, `espClient.setPrivateKey(CLIENT_KEY)`, and Serial logging of certificate sizes. Port `reconnectMQTT()` with TLS handshake timing: capture `unsigned long startTime = millis()` before connect, calculate `mqttConnectTime = millis() - startTime`, log heap before/after connection (`ESP.getFreeHeap()`). Enhance `publishStatus()` to include `"tls": true` and `"tls_handshake_ms": tlsHandshakeTime` in JSON. Keep all other functions identical to vulnerable firmware. Preserve `BENCHMARK_MODE 0` and conditional CSV output.
      Files: `c:\Users\user\Desktop\Projet IOT\MQTT-Attack&Defend\firmware-hardened-arduino\firmware-hardened.ino`
      Verify: Open in Arduino IDE 2.x, select ESP32 Dev Module, run Sketch > Verify/Compile. Expect 0 errors (certs.h must exist with placeholder values). Grep sketch for `setCACert`, `setCertificate`, `setPrivateKey`, `mqttConnectTime`, `ESP.getFreeHeap()`.

- [ ] 3. Create certs.h certificate template for hardened firmware.
      Create `firmware-hardened-arduino/certs.h` based on structure from `firmware-hardened/src/certs.h.example`. Define three `const char*[] PROGMEM` constants: `CA_CERT`, `CLIENT_CERT`, `CLIENT_KEY` using raw string literals with R"EOF(...)EOF" syntax. Include PEM placeholder comments: `-----BEGIN CERTIFICATE-----` / `-----END CERTIFICATE-----` for certs, `-----BEGIN PRIVATE KEY-----` / `-----END PRIVATE KEY-----` for key. Add header comment block with paste instructions: (1) Run `c:\Users\user\Desktop\Projet IOT\MQTT-Attack&Defend\pki\generate_certs.ps1` (Windows) or `generate_certs.sh` (Pi/Linux) to generate PKI. (2) Copy content of `pki/certs/ca.crt` to `CA_CERT`. (3) Copy `pki/certs/esp32-client.crt` to `CLIENT_CERT`. (4) Copy `pki/certs/esp32-client.key` to `CLIENT_KEY`. Warn never to commit real private keys to Git. Add `#define` macros: `CA_CERT_SIZE`, `CLIENT_CERT_SIZE`, `CLIENT_KEY_SIZE`, `TOTAL_CERT_SIZE` for diagnostics (using `sizeof() - 1`).
      Files: `c:\Users\user\Desktop\Projet IOT\MQTT-Attack&Defend\firmware-hardened-arduino\certs.h`
      Verify: Check file exists and contains `CA_CERT`, `CLIENT_CERT`, `CLIENT_KEY` with PROGMEM and PEM placeholders. Grep for `generate_certs.ps1` and `generate_certs.sh` references.

- [ ] 4. Create comprehensive hardware testing guide.
      Create `docs/hardware-testing-guide.md` with 8 sections synthesizing deployment.md, hardware-checklist.md, and compose configs. **Section 1 (Raspberry Pi Docker Setup)**: Document environment variables `LAB_BIND_IP=<YOUR_PI_IP>`, `DEVICE_SOURCE=hardware`, `MQTT_CERT_DIR=./.local/hardware-pki`. Commands for Phase 1: `docker compose -f compose.yaml -f compose.vulnerable.yaml up -d --build --wait --wait-timeout 60`, Phase 2: `docker compose -f compose.yaml -f compose.hardened.yaml up -d --build --wait --wait-timeout 60`. **Section 2 (Arduino IDE Setup)**: ESP32 board manager URL `https://espressif.github.io/arduino-esp32/package_esp32_index.json`. Install board support "ESP32 by Espressif Systems". Install libraries via Library Manager: PubSubClient 2.8, ArduinoJson 6.21.5, DHT sensor library by Adafruit, Adafruit Unified Sensor. **Section 3 (Wiring Verification)**: DHT11 VCC→3V3, DATA→GPIO 4 (with 10kΩ pull-up to 3.3V recommended), GND→GND. Onboard LED on GPIO 2 (no external relay needed per user request). Confirm USB connection. **Section 4 (Phase 1 Testing)**: Edit `YOUR_WIFI_SSID`, `YOUR_WIFI_PASSWORD`, `MQTT_SERVER` in firmware-vulnerable.ino. Upload via Arduino IDE. Open Serial Monitor at 115200 baud. Verify `[WIFI] Connected`, `[MQTT] Connected` on port 1883, `[DHT11]` readings every 5 seconds. Access dashboard at `http://<YOUR_PI_IP>:8000`, login as `operator` with password from `.local/operator-password`. Test ON/OFF commands, observe GPIO 2 LED and Serial `[RELAY]` logs. **Section 5 (Attack Demonstrations)**: Wireshark capture filter `tcp.port==1883` shows plaintext JSON. Unauthorized publish: `mosquitto_pub -h <YOUR_PI_IP> -p 1883 -t iot/projet4/actionneurs/relais -m ON` (succeeds without auth). Wildcard subscription: `mosquitto_sub -h <YOUR_PI_IP> -p 1883 -t '#'` (sees all traffic). MitM concept (ARP spoofing, payload modification - demo on isolated lab network only). **Section 6 (Phase 2 TLS/mTLS Testing)**: Paste certificates into certs.h per instructions. Stop Phase 1: `docker compose -f compose.yaml -f compose.vulnerable.yaml down`. Start Phase 2: `docker compose -f compose.yaml -f compose.hardened.yaml up -d --build --wait`. Upload firmware-hardened.ino. Verify Serial shows `[TLS] Handshake successful`, `[MQTT] Connected` on port 8883, TLS handshake ~700-1500ms, heap overhead ~40-60KB. Test dashboard commands. Wireshark on `tcp.port==8883` shows encrypted Application Data. Unauthorized `mosquitto_pub` without certs fails. **Section 7 (Dashboard Access)**: URL `http://<YOUR_PI_IP>:8000`, login `operator`. Explain temperature/humidity display, relay control buttons, last reported state indicator, Mode: Vulnerable vs Hardened label. **Section 8 (Troubleshooting)**: No Wi-Fi - check credentials, Serial RSSI. No MQTT - check broker IP, port (1883 vs 8883), `docker ps`, broker logs. No sensor data - verify DHT11 wiring, pull-up resistor, Serial error messages. Relay not working - check GPIO 2 LED visible, dashboard shows recent telemetry (<16s), Serial relay state published. TLS errors - verify cert CN matches client ID, clock sync, CA cert matches between broker and ESP32, SAN covers broker IP/hostname, use `openssl verify` commands from hardware-checklist.md.
      Files: `c:\Users\user\Desktop\Projet IOT\MQTT-Attack&Defend\docs\hardware-testing-guide.md`
      Verify: Check file exists with 8 sections. Grep for `PubSubClient`, `ArduinoJson`, `<YOUR_PI_IP>`, `1883`, `8883`, `GPIO 4`, `GPIO 2`. Validate markdown renders correctly in VSCode preview.

## Cross-Feature Integration

After all features complete, perform integration verification:

1. **Compilation check**: Both sketches compile without errors in Arduino IDE for ESP32 board.
2. **MQTT contract validation**: Grep both .ino files for exact topic strings from mqtt-contract.md.
3. **Configuration consistency**: Both sketches use identical user config block format, same GPIO pins, same Serial baud.
4. **Documentation completeness**: hardware-testing-guide.md references both firmware directories and covers full Phase 1→Phase 2 workflow.
5. **Certificate template**: certs.h includes clear instructions and matches certs.h.example structure.

## Success Criteria

- Both Arduino IDE sketches compile successfully
- MQTT topics and JSON payloads match mqtt-contract.md exactly
- GPIO assignments preserved: DHT11 on GPIO 4, LED on GPIO 2
- User configuration blocks present with YOUR_WIFI_SSID/PASSWORD and MQTT_SERVER placeholders
- TLS metrics logged in hardened firmware (handshake time, heap usage)
- certs.h template ready with paste instructions referencing pki/generate_certs scripts
- hardware-testing-guide.md provides complete Phase 1 and Phase 2 testing procedures with Docker commands, Arduino IDE setup, wiring diagram, attack demonstrations, and troubleshooting

## Notes

- PlatformIO projects remain unchanged - only new Arduino sketches created
- No physical hardware testing during implementation - compilation and code structure validation only
- Real integration requires Raspberry Pi Docker stack (broker + dashboard) which is NOT started during coding
- Client ID case matters: `ESP32_Node_01` for vulnerable (convention), `esp32-node-01` for hardened (matches cert CN requirement)
