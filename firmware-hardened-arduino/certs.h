/**
 * @file certs.h
 * @brief TLS/SSL Certificate Template for ESP32 Hardened Firmware - Arduino IDE
 * 
 * @project SUP'COM MIT Project 4: MQTT Attack & Defense
 * @author Eya
 * @date November 2026
 * @phase Phase 2 (Hardened)
 * 
 * @description
 * This file contains X.509 certificates and private keys for embedding
 * into the ESP32 firmware for mutual TLS (mTLS) authentication with the
 * Mosquitto broker.
 * 
 * @security
 * ⚠️ IMPORTANT SECURITY NOTES:
 * 1. This template contains PLACEHOLDERS only - safe to commit to Git
 * 2. Replace placeholders with actual certificate content from pki/certs/
 * 3. After pasting REAL private keys, protect your modified file:
 *      echo "firmware-hardened-arduino/certs.h" >> .git/info/exclude
 *    This prevents accidentally committing your private key in future commits
 * 4. See firmware-hardened-arduino/.gitignore for detailed security instructions
 * 5. Backup files (certs.h.bak) are auto-excluded by .gitignore
 * 
 * @usage
 * STEP 1: Generate PKI certificates
 *    Windows (PowerShell):
 *      cd pki
 *      .\generate_certs.ps1
 * 
 *    Linux/Raspberry Pi (Bash):
 *      cd pki
 *      ./generate_certs.sh
 * 
 * STEP 2: Paste certificate content into this file
 *    - Replace CA_CERT with content of: pki/certs/ca.crt
 *    - Replace CLIENT_CERT with content of: pki/certs/esp32-client.crt
 *    - Replace CLIENT_KEY with content of: pki/certs/esp32-client.key
 * 
 * STEP 3: Verify the certificates
 *    - CA_CERT should start with -----BEGIN CERTIFICATE-----
 *    - CLIENT_CERT should start with -----BEGIN CERTIFICATE-----
 *    - CLIENT_KEY should start with -----BEGIN PRIVATE KEY-----
 *    - Each should end with the corresponding -----END ... -----
 * 
 * STEP 4: Upload firmware-hardened.ino to ESP32
 * 
 * @memory
 * Certificates are stored in PROGMEM (Flash memory) to preserve RAM.
 * Total size: ~3-5 KB for CA + client cert + client key (RSA 2048-bit)
 */

#ifndef CERTS_H
#define CERTS_H

#include <pgmspace.h>  // PROGMEM support for ESP32

// ============================================================================
// ROOT CERTIFICATE AUTHORITY (CA)
// ============================================================================
// 
// Copy the ENTIRE content of pki/certs/ca.crt here, including:
// -----BEGIN CERTIFICATE-----
// [base64 encoded certificate data]
// -----END CERTIFICATE-----
//
// This CA certificate is used to verify the Mosquitto broker's server
// certificate during the TLS handshake.
//
// INSTRUCTIONS:
// 1. Open pki/certs/ca.crt in a text editor
// 2. Copy ALL lines (including BEGIN and END markers)
// 3. Paste between the R"EOF( and )EOF" delimiters below
// 4. Keep the existing format - do not add or remove newlines

const char CA_CERT[] PROGMEM = R"EOF(
-----BEGIN CERTIFICATE-----
MIIFazCCA1OgAwIBAgIUXXXXXXXXXXXXXXXXXXXXXXXXXXXwDQYJKoZIhvcNAQEL
BQAwRTELMAkGA1UEBhMCVE4xDjAMBgNVBAgMBVR1bmlzMQ8wDQYDVQQHDAZBcmlh
bmExEDAOBgNVBAoMB1NVUENPTTETMBEGA1UECwwKSW9ULVNlY3VyaXR5MB4XDTI2
... [PLACEHOLDER - Replace this entire section with actual ca.crt content] ...
... [Keep all base64-encoded certificate data] ...
... [Do not remove the BEGIN CERTIFICATE and END CERTIFICATE lines] ...
-----END CERTIFICATE-----
)EOF";

// ============================================================================
// ESP32 CLIENT CERTIFICATE
// ============================================================================
//
// Copy the ENTIRE content of pki/certs/esp32-client.crt here.
//
// This certificate identifies the ESP32 node to the Mosquitto broker.
// The Common Name (CN) in this certificate is "esp32-node-01" and is used
// by Mosquitto for Access Control List (ACL) mapping when
// use_identity_as_username is enabled.
//
// IMPORTANT: The CN "esp32-node-01" MUST match the MQTT_CLIENT_ID in
// firmware-hardened.ino for authentication to succeed.
//
// INSTRUCTIONS:
// 1. Open pki/certs/esp32-client.crt in a text editor
// 2. Copy ALL lines (including BEGIN and END markers)
// 3. Paste between the R"EOF( and )EOF" delimiters below

const char CLIENT_CERT[] PROGMEM = R"EOF(
-----BEGIN CERTIFICATE-----
MIIDXTCCAkWgAwIBAgIUYYYYYYYYYYYYYYYYYYYYYYYYYYYwDQYJKoZIhvcNAQEL
BQAwRTELMAkGA1UEBhMCVE4xDjAMBgNVBAgMBVR1bmlzMQ8wDQYDVQQHDAZBcmlh
bmExEDAOBgNVBAoMB1NVUENPTTETMBEGA1UECwwKSW9ULVNlY3VyaXR5MB4XDTI2
... [PLACEHOLDER - Replace this entire section with actual esp32-client.crt content] ...
... [Keep all base64-encoded certificate data] ...
... [Do not remove the BEGIN CERTIFICATE and END CERTIFICATE lines] ...
-----END CERTIFICATE-----
)EOF";

// ============================================================================
// ESP32 CLIENT PRIVATE KEY
// ============================================================================
//
// ⚠️ EXTREMELY SENSITIVE - HANDLE WITH CARE ⚠️
//
// Copy the ENTIRE content of pki/certs/esp32-client.key here.
//
// This is the PRIVATE KEY corresponding to the client certificate above.
// It MUST be kept SECRET and NEVER shared or committed to version control.
//
// Security considerations:
// - This key is embedded in firmware flash memory
// - ESP32 Flash Encryption can be enabled for production to protect this key
// - Secure Boot can prevent unauthorized firmware modifications
// - For maximum security in production, consider using ESP32's Secure Element
//   or external crypto chip (ATECC608A)
//
// INSTRUCTIONS:
// 1. Open pki/certs/esp32-client.key in a text editor
// 2. Copy ALL lines (including BEGIN and END markers)
// 3. Paste between the R"EOF( and )EOF" delimiters below
// 4. NEVER commit this file to Git after pasting real key

const char CLIENT_KEY[] PROGMEM = R"EOF(
-----BEGIN PRIVATE KEY-----
MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQDZZZZZZZZZZZZZ
ZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZ
... [PLACEHOLDER - Replace this entire section with actual esp32-client.key content] ...
... [Keep all base64-encoded private key data] ...
... [Do not remove the BEGIN PRIVATE KEY and END PRIVATE KEY lines] ...
-----END PRIVATE KEY-----
)EOF";

// ============================================================================
// CERTIFICATE SIZES (for reference and diagnostics)
// ============================================================================

// Sizes computed at compile time (minus null terminator)
#define CA_CERT_SIZE (sizeof(CA_CERT) - 1)
#define CLIENT_CERT_SIZE (sizeof(CLIENT_CERT) - 1)
#define CLIENT_KEY_SIZE (sizeof(CLIENT_KEY) - 1)

// Total certificate storage in Flash (PROGMEM)
#define TOTAL_CERT_SIZE (CA_CERT_SIZE + CLIENT_CERT_SIZE + CLIENT_KEY_SIZE)

// ============================================================================
// VERIFICATION CHECKLIST
// ============================================================================
//
// Before uploading firmware, verify:
// □ All three certificates have been pasted (CA_CERT, CLIENT_CERT, CLIENT_KEY)
// □ Each certificate includes BEGIN and END markers
// □ No extra quotes, brackets, or characters added
// □ CLIENT_CERT CN matches MQTT_CLIENT_ID in firmware-hardened.ino ("esp32-node-01")
// □ Certificates were generated with pki/generate_certs.ps1 or .sh
// □ Broker is configured with the same CA cert (pki/certs/ca.crt)
// □ This file is NOT committed to Git with real private keys
//
// ============================================================================

#endif // CERTS_H
