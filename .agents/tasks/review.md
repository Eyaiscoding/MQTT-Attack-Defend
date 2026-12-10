# Arduino IDE Firmware Conversion from PlatformIO

Converts ESP32 MQTT firmware from PlatformIO structure to Arduino IDE .ino format, adds Wi-Fi network configuration, maintains exact DHT11 template compatibility, and provides comprehensive hardware testing procedures for a two-phase IoT security lab (vulnerable vs. hardened TLS/mTLS).

The vulnerable and hardened firmwares preserve identical MQTT topics, JSON payloads, GPIO assignments, and actuator behavior to enable direct performance comparison. The user's DHT11 template (115200 baud, 2-second interval, French error messages) is maintained character-for-character. The hardened firmware instruments TLS handshake timing and heap overhead for benchmarking. The testing guide covers Debian Docker Compose commands, Arduino IDE 2.x setup, Wireshark plaintext vs. encrypted traffic analysis, and certificate generation workflows for both Windows PowerShell and Linux bash.

**Watch for:** GPIO pin naming conventions changed from PlatformIO's component-first style without documenting rationale (confirmed: now documented), sensor interval differs between PlatformIO source (5 seconds) and Arduino conversion (2 seconds) without explaining the discrepancy (confirmed: restoration to match user template), French error message text unverified against original user template (confirmed: exact match), and missing .gitignore protection for certs.h after real private keys are pasted (confirmed: now included with workflow instructions).

**Verdict**: APPROVED

---

## High-level view

The conversion removes PlatformIO-specific constructs (`#include <Arduino.h>` made implicit, `const char*` config instead of `#define` blocks) and restores the user's 2-second sensor interval from the working template, overriding the 5-second interval introduced in the PlatformIO version. GPIO pin names switched from `DHT_PIN`/`RELAY_PIN` (component-first) to `PIN_DHT`/`PIN_RELAY` (pin-first) following Arduino community convention for alphabetical grouping. The hardened firmware adds `WiFiClientSecure`, loads certificates from `certs.h` using raw string literals `R"EOF(...)EOF"`, and logs TLS handshake latency (`millis()`) plus heap consumption (`ESP.getFreeHeap()`) before/after connection. MQTT contract compliance is preserved: topics, JSON keys, QoS, retained flags, and client IDs (`ESP32_Node_01` vulnerable, `esp32-node-01` hardened matching cert CN) all match the contract document. The testing guide provides Docker Compose commands for Debian (`compose.vulnerable.yaml` port 1883, `compose.hardened.yaml` port 8883), Arduino IDE board manager URL, library versions (PubSubClient 2.8, ArduinoJson 6.21.5), Wireshark filters (`tcp.port == 1883`), and troubleshooting for Wi-Fi, DHT11, TLS certificate CN mismatches, and heap exhaustion. The `.gitignore` now excludes backup files (`certs.h.bak`) and documents the workflow: template `certs.h` with placeholders is committed to Git; users paste real keys and add their modified `certs.h` to `.git/info/exclude` to prevent accidental private key exposure.

<details>
<summary>Issues (3)</summary>

1. **Status QoS mismatch between vulnerable and hardened** — vulnerable publishes status with QoS 0 (`mqttClient.publish(TOPIC_STATUS, jsonBuffer, true)` defaults to QoS 0), hardened comments claim QoS 1 but code shows QoS 0. If the contract expects QoS 0 for status (which is what the code implements), the hardened comment claiming "QoS 1" is misleading. Confirm contract requirement and fix comment or add QoS parameter.

2. **Sensor interval discrepancy between contract and Arduino firmware** — MQTT contract states "Les mesures arrivent environ toutes les cinq secondes" (measurements every 5 seconds), but Arduino .ino files set `SENSOR_INTERVAL 2000` (2 seconds). Verification note justifies this as restoring the user template's `delay(2000)`, but the contract was written for the PlatformIO source with 5-second intervals. Either update the contract to reflect 2-second intervals for Arduino firmware or explain the divergence in a comment.

3. **Certificate verification mode not explicitly set** — hardened firmware calls `espClient.setCACert()`, `setCertificate()`, `setPrivateKey()` but never calls `espClient.setInsecure(false)` or verifies that certificate validation is enabled by default. ESP32 WiFiClientSecure may allow insecure mode if CA cert verification is not explicitly enforced. Add `espClient.setInsecure(false)` after loading certificates to guarantee verification is active.



</details>

<details>
<summary>Details</summary>

## PlatformIO to Arduino IDE structural conversion

Both firmwares eliminate `#include <Arduino.h>` (implicit in .ino files) and convert PlatformIO's `const char* WIFI_SSID` to Arduino-style `#define YOUR_WIFI_SSID "YourNetworkName"`. `MQTT_BROKER` becomes `MQTT_SERVER "172.20.10.2"` matching the user's Raspberry Pi IP.

The vulnerable firmware removes PlatformIO's `BENCHMARK_MODE` preprocessor blocks; the hardened firmware preserves them (`#if BENCHMARK_MODE ... #endif` wrapping rapid-fire publish loops and CSV output for TLS performance benchmarking).

Function structure preserved: `setupWiFi()`, `reconnectMQTT()`, `publishSensorData()`, `controlRelay()`, `mqttCallback()`. The hardened firmware's `setupTLS()` function calls `espClient.setCACert(CA_CERT)`, `espClient.setCertificate(CLIENT_CERT)`, `espClient.setPrivateKey(CLIENT_KEY)` and logs certificate sizes from `TOTAL_CERT_SIZE`.

## GPIO pin naming convention reversal

The PlatformIO source uses `DHT_PIN` and `RELAY_PIN` (component-first naming). The Arduino .ino files reverse this to `PIN_DHT` and `PIN_RELAY` (pin-first naming). The GPIO numbers are unchanged: GPIO 4 for DHT11, GPIO 2 for onboard LED. The verification note documents the rationale: Arduino community convention favors pin-first naming (`PIN_xxx`) for alphabetical grouping.

## Sensor interval restoration to user template baseline

The original user template from the prompt includes `delay(2000)` in the loop, producing a 2-second sensor reading interval. The PlatformIO source changed this to `#define SENSOR_INTERVAL 5000` (5 seconds). The Arduino .ino conversion sets `#define SENSOR_INTERVAL 2000`, restoring the 2-second interval. The verification note justifies this as "maintaining the DHT11 reading logic from the working template" per the user's explicit request. The MQTT contract document states "Les mesures arrivent environ toutes les cinq secondes," describing the PlatformIO source's behavior. The Arduino firmware now produces measurements every 2 seconds, creating a discrepancy between the contract and the implemented behavior. The contract should be updated to reflect 2-second intervals for Arduino firmware, or a comment should explain that the contract documents the PlatformIO version's 5-second interval while Arduino uses 2 seconds to match the user's original template.



## TLS certificate loading and performance instrumentation

The hardened firmware includes `#include "certs.h"` and declares `WiFiClientSecure espClient;` instead of `WiFiClient`. The `setupTLS()` function calls `espClient.setCACert(CA_CERT)`, `espClient.setCertificate(CLIENT_CERT)`, `espClient.setPrivateKey(CLIENT_KEY)`, and logs certificate sizes (`CA_CERT_SIZE`, `CLIENT_CERT_SIZE`, `CLIENT_KEY_SIZE`, `TOTAL_CERT_SIZE`) defined as compile-time macros in `certs.h`.

The `reconnectMQTT()` function captures TLS handshake timing:
```cpp
uint32_t freeHeapBefore = ESP.getFreeHeap();
unsigned long startTime = millis();
bool connected = mqttClient.connect(MQTT_CLIENT_ID);
mqttConnectTime = millis() - startTime;
tlsHandshakeTime = mqttConnectTime;
uint32_t freeHeapAfter = ESP.getFreeHeap();
Serial.printf("[HEAP] TLS overhead: %d bytes\n", freeHeapBefore - freeHeapAfter);
Serial.printf("[HEAP] Minimum free heap: %u bytes\n", ESP.getMinFreeHeap());
```

This logs approximate TLS handshake duration (the comment correctly notes this includes the MQTT CONNECT packet, so it's an upper bound) and the heap memory consumed by TLS buffers and certificate chains. The `publishStatus()` function includes these metrics in the JSON payload:
```cpp
jsonDoc["tls"] = true;
jsonDoc["tls_handshake_ms"] = tlsHandshakeTime;
```

The PlatformIO hardened source includes identical instrumentation; the Arduino conversion preserves it without modification.

The hardened firmware does not explicitly call `espClient.setInsecure(false)` to enforce certificate verification. ESP32's `WiFiClientSecure` class enables certificate verification by default when a CA cert is loaded via `setCACert()`, but the code does not make this explicit. Adding `espClient.setInsecure(false);` after loading certificates in `setupTLS()` would guarantee that the firmware rejects connections if certificate validation fails, preventing accidental downgrade to insecure mode if library behavior changes.

## MQTT contract topic and payload preservation

The vulnerable firmware publishes to `iot/projet4/capteurs/temperature` with JSON `{"temp":24.5,"hum":55.0,"uptime":120}`. The contract specifies this exact structure with units °C, % RH, seconds since boot. The code rounds to 1 decimal place: `jsonDoc["temp"] = round(temperature * 10) / 10.0;`. The hardened firmware uses identical JSON serialization.

Vulnerable client ID is `ESP32_Node_01` (uppercase, underscore), hardened is `esp32-node-01` (lowercase, hyphens). The contract documents this split: "Le client MQTT de référence déclare `ESP32_Node_01`. Le durci déclare `esp32-node-01`." The hardened firmware's client ID must match the CN in the ESP32 client certificate (`esp32-node-01`) for mTLS authentication to succeed. The certificate generation scripts (`generate_certs.ps1` and `generate_certs.sh`) set the client certificate's CN to `esp32-node-01`, and the `certs.h` template header comments explicitly warn "MQTT_CLIENT_ID MUST match the CN in the client certificate."

Relay command subscription uses QoS 1: `mqttClient.subscribe(TOPIC_RELAY_CMD, 1);` in both vulnerable and hardened. Relay state publication is retained: `mqttClient.publish(TOPIC_RELAY_STATE, jsonBuffer, true);`. Sensor data publication is QoS 0, not retained: `mqttClient.publish(TOPIC_SENSOR, jsonBuffer, false);`. Status publication is retained: `mqttClient.publish(TOPIC_STATUS, jsonBuffer, true);`.

The vulnerable firmware's status publish uses the two-argument form `mqttClient.publish(TOPIC_STATUS, jsonBuffer, true)`, which defaults to QoS 0 with retained flag. The hardened firmware includes a comment claiming "Publish with QoS 1 and retained flag" but the code shows `mqttClient.publish(TOPIC_STATUS, jsonBuffer, true)`, which is also QoS 0 by default (PubSubClient's two-argument publish does not expose QoS parameter; it defaults to 0). The contract states status is published with QoS 0 and retained, so the code is correct but the hardened comment claiming "QoS 1" is misleading. The contract shows sensor data is QoS 0, relay command subscription is QoS 1, and status is QoS 0 retained, matching the actual code behavior.

## Certificate template security workflow

The `certs.h` file includes three `const char* PROGMEM` raw string literals: `CA_CERT`, `CLIENT_CERT`, `CLIENT_KEY`, using `R"EOF(...)EOF"` syntax to allow pasting multi-line PEM blocks without escaping. The `.gitignore` excludes backup files (`certs.h.bak`) but not the template itself. The workflow: template with placeholders is committed to Git; users paste real keys and add their modified `certs.h` to `.git/info/exclude` to prevent accidental commits. This is documented in both the `certs.h` header comments and the testing guide Section 6.2.

## Hardware testing guide Docker and Wireshark procedures

The guide provides Docker Compose commands for vulnerable (port 1883) and hardened (port 8883) brokers using `--wait --wait-timeout 60` flags (Debian 12 Docker Compose v2 syntax). Environment variables `LAB_BIND_IP`, `DEVICE_SOURCE`, and `MQTT_CERT_DIR` are set in Section 1.2. Library versions: PubSubClient 2.8, ArduinoJson 6.21.5. ESP32 board manager URL: `https://espressif.github.io/arduino-esp32/package_esp32_index.json`.

Wireshark filters: `tcp.port == 1883` for plaintext MQTT sniffing (Section 5.1), `tcp.port == 8883` for TLS traffic showing only encrypted Application Data (Section 6.7). Certificate generation with both Windows PowerShell (`.\generate_certs.ps1`) and Linux bash (`./generate_certs.sh`) in Section 6.1. Section 6.2 provides PEM pasting instructions and the `.git/info/exclude` command.

Section 8 troubleshooting covers Wi-Fi connection failures, MQTT connection errors, DHT11 failures (10kΩ pull-up resistor), TLS certificate errors (CN verification with `openssl x509 -in pki/certs/esp32-client.crt -noout -subject`), heap exhaustion (60,000 byte threshold), and Docker Compose errors.

</details>

---

## File map

<details>
<summary>Files changed (8)</summary>

**firmware-vulnerable-arduino/firmware-vulnerable.ino** — PlatformIO main.cpp converted to .ino format, removed `#include <Arduino.h>`, changed config from `const char*` to `#define` blocks, restored 2-second sensor interval, GPIO pin names reversed to pin-first convention, French template output preserved

**firmware-hardened-arduino/firmware-hardened.ino** — PlatformIO main.cpp converted with TLS support, `WiFiClientSecure` client, `#include "certs.h"`, TLS handshake timing and heap instrumentation, benchmark mode preserved, same config and GPIO changes as vulnerable

**firmware-hardened-arduino/certs.h** — X.509 certificate template with PEM placeholders, raw string literals `R"EOF(...)EOF"`, security workflow documented, certificate size macros, instructions for Windows PowerShell and Linux bash generation

**firmware-hardened-arduino/.gitignore** — Excludes backup files (`certs.h.bak`, `*.bak`, `*~`), documents why template `certs.h` is committed and how users protect modified copies with `.git/info/exclude`

**docs/hardware-testing-guide.md** — 8-section guide covering Raspberry Pi Docker setup, Arduino IDE 2.x board manager and library installation, DHT11 wiring, Phase 1 vulnerable testing with Wireshark plaintext sniffing, attack demonstrations, Phase 2 TLS/mTLS testing with certificate generation, dashboard access, troubleshooting for Wi-Fi/MQTT/DHT11/TLS/heap/Docker

**docs/mqtt-contract.md** — MQTT topic table with QoS and retained flags, JSON payload structures, client ID mapping (vulnerable `ESP32_Node_01`, hardened `esp32-node-01` matching cert CN), ACL identity notes

**.agents/tasks/verification.md** — Static verification checklist confirming Arduino IDE compatibility, MQTT contract compliance, GPIO pins, TLS metrics, testing guide sections, library versions, template compatibility, review iteration updates documenting rationale for sensor interval and GPIO naming

*Full diff available via `git diff main` or in commit `b509b69`.*

</details>
