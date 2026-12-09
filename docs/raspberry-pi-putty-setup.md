# Raspberry Pi Setup via PuTTY (SSH)

## Prerequisites
- PuTTY connected to Raspberry Pi 4 Model B at <YOUR_PI_IP>
- SSH access with sudo privileges
- Internet connection on Raspberry Pi
- **Note:** Fresh Raspberry Pi OS install will receive a new DHCP IP. Check with `hostname -I` on the Pi, or use `raspberrypi.local` if mDNS is available on your network.

## 1. Initial System Check

```bash
# Check OS version
cat /etc/os-release

# Check if Docker is installed
docker --version
docker compose version

# Check current directory
pwd
```

## 2. Install Docker (if not already installed)

```bash
# Update system
sudo apt-get update
sudo apt-get upgrade -y

# Install Docker using official convenience script
# Compatible with Raspberry Pi OS 64-bit (aarch64, Bookworm) on Pi 4
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Add your user to docker group (replace 'pi' with your username if different)
sudo usermod -aG docker $USER

# Activate group membership (or logout/login)
newgrp docker

# Verify installation
docker --version
docker compose version
```

**Note:** The Raspberry Pi 4 Model B has slightly lower CPU throughput than the Pi 5, but TLS handshake and MQTT broker performance for a single ESP32 node is virtually unaffected.

## 3. Clone/Pull Project Repository

If you haven't cloned the project yet:

```bash
# Navigate to home directory
cd ~

# Clone repository
git clone https://github.com/Eyaiscoding/MQTT-Attack-Defend.git
cd MQTT-Attack-Defend
```

If repository already exists:

```bash
cd ~/MQTT-Attack-Defend
git pull origin main
```

## 4. Generate Certificates (For Phase 2 - Hardened)

```bash
# Navigate to PKI directory
cd ~/MQTT-Attack-Defend/pki

# Make script executable
chmod +x generate_certs.sh

# Generate certificates
./generate_certs.sh

# Verify certificates were created
ls -la certs/
```

Expected output: `ca.crt`, `ca.key`, `server.crt`, `server.key`, `esp32-node-01.crt`, `esp32-node-01.key`

## 5. Start Vulnerable Broker (Phase 1)

```bash
# Navigate to project root
cd ~/MQTT-Attack-Defend

# Start vulnerable broker and dashboard
docker compose -f compose.vulnerable.yaml up -d

# Check containers are running
docker ps

# View logs
docker logs mqtt-broker-vulnerable
docker logs dashboard
```

Expected containers:
- `mqtt-broker-vulnerable` (Mosquitto on port 1883)
- `dashboard` (Flask dashboard on port 5000)

## 6. Test Broker is Running

```bash
# Install mosquitto clients (if not installed)
sudo apt-get install -y mosquitto-clients

# Subscribe to sensor topic (this will wait for messages)
mosquitto_sub -h localhost -t "iot/projet4/capteurs/temperature" -v

# In another PuTTY session, publish test message
mosquitto_pub -h localhost -t "iot/projet4/capteurs/temperature" -m '{"temp":25.0,"hum":60.0,"uptime":10}'
```

Press `Ctrl+C` to stop subscribing.

## 7. Start Hardened Broker (Phase 2)

```bash
# Stop vulnerable broker first
docker compose -f compose.vulnerable.yaml down

# Start hardened broker with TLS
docker compose -f compose.hardened.yaml up -d

# Check containers
docker ps

# View logs
docker logs mqtt-broker-hardened
docker logs dashboard
```

Expected containers:
- `mqtt-broker-hardened` (Mosquitto on port 8883 with TLS)
- `dashboard` (Flask dashboard on port 5000)

## 8. Test Hardened Broker (with TLS)

```bash
# Test without authentication (should fail)
mosquitto_sub -h localhost -p 8883 -t "iot/projet4/capteurs/temperature"

# Test with CA certificate (read-only test, no client cert)
mosquitto_sub -h localhost -p 8883 \
  --cafile ~/MQTT-Attack-Defend/pki/certs/ca.crt \
  -t "iot/projet4/capteurs/temperature" \
  -v

# Test with full mTLS (as ESP32 client)
mosquitto_pub -h localhost -p 8883 \
  --cafile ~/MQTT-Attack-Defend/pki/certs/ca.crt \
  --cert ~/MQTT-Attack-Defend/pki/certs/esp32-node-01.crt \
  --key ~/MQTT-Attack-Defend/pki/certs/esp32-node-01.key \
  -t "iot/projet4/capteurs/temperature" \
  -m '{"temp":26.5,"hum":58.0,"uptime":20}'
```

## 9. Access Dashboard

**From your Windows PC:**
- Open browser: `http://<YOUR_PI_IP>:5000`
- Dashboard shows real-time sensor data and relay control
- **Note:** Replace `<YOUR_PI_IP>` with your Raspberry Pi 4's actual IP address (from `hostname -I`)

**Check dashboard status via SSH:**
```bash
# View dashboard logs
docker logs dashboard -f

# Press Ctrl+C to stop viewing logs
```

## 10. Monitor MQTT Traffic

**Subscribe to all topics:**
```bash
# Vulnerable broker (no auth)
mosquitto_sub -h localhost -t "iot/projet4/#" -v

# Hardened broker (with CA cert)
mosquitto_sub -h localhost -p 8883 \
  --cafile ~/MQTT-Attack-Defend/pki/certs/ca.crt \
  -t "iot/projet4/#" \
  -v
```

## 11. Control Relay via Command Line

**Vulnerable broker:**
```bash
# Turn relay ON
mosquitto_pub -h localhost -t "iot/projet4/actionneurs/relais" -m "ON"

# Turn relay OFF
mosquitto_pub -h localhost -t "iot/projet4/actionneurs/relais" -m "OFF"
```

**Hardened broker (requires mTLS):**
```bash
# Turn relay ON (with authentication)
mosquitto_pub -h localhost -p 8883 \
  --cafile ~/MQTT-Attack-Defend/pki/certs/ca.crt \
  --cert ~/MQTT-Attack-Defend/pki/certs/esp32-node-01.crt \
  --key ~/MQTT-Attack-Defend/pki/certs/esp32-node-01.key \
  -t "iot/projet4/actionneurs/relais" \
  -m "ON"
```

## 12. Useful Docker Commands

```bash
# View all containers (running and stopped)
docker ps -a

# Stop all services
docker compose -f compose.vulnerable.yaml down
# or
docker compose -f compose.hardened.yaml down

# View container logs
docker logs <container-name>
docker logs <container-name> -f  # Follow mode (Ctrl+C to exit)

# Restart a specific container
docker restart mqtt-broker-vulnerable

# Remove all stopped containers
docker container prune

# Check Docker disk usage
docker system df
```

## 13. Troubleshooting

**Check if ports are in use:**
```bash
sudo netstat -tulpn | grep 1883
sudo netstat -tulpn | grep 8883
sudo netstat -tulpn | grep 5000
```

**Check broker configuration:**
```bash
# Vulnerable broker config
cat ~/MQTT-Attack-Defend/broker-vulnerable/mosquitto.conf

# Hardened broker config
cat ~/MQTT-Attack-Defend/broker-hardened/mosquitto.conf
```

**Check ACL permissions (hardened):**
```bash
cat ~/MQTT-Attack-Defend/broker-hardened/acl.conf
```

**Restart Docker service:**
```bash
sudo systemctl restart docker
```

**View system resources:**
```bash
# CPU and memory usage
htop  # or 'top' if htop not installed

# Disk space
df -h

# Docker resource usage
docker stats
```

## 14. ESP32 Certificate Preparation

After generating certificates, you need to copy them to your Windows PC for Arduino IDE:

**Display certificate contents (copy these to Arduino):**

```bash
cd ~/MQTT-Attack-Defend/pki/certs

# Display CA certificate
echo "===== CA CERTIFICATE ====="
cat ca.crt
echo ""

# Display ESP32 client certificate
echo "===== ESP32 CLIENT CERTIFICATE ====="
cat esp32-node-01.crt
echo ""

# Display ESP32 private key
echo "===== ESP32 PRIVATE KEY ====="
cat esp32-node-01.key
```

Copy the output from your PuTTY terminal and paste into `firmware-hardened-arduino/certs.h` in Arduino IDE on Windows.

## 15. Network Testing

**Check Pi's IP address:**
```bash
ip addr show
# or
hostname -I
```

**Verify ESP32 can reach Pi:**
```bash
# Check if port 1883 is accessible from network
sudo ufw status  # Check firewall
sudo ufw allow 1883/tcp  # If needed
sudo ufw allow 8883/tcp  # For hardened
sudo ufw allow 5000/tcp  # For dashboard
```

**Test from Windows (if mosquitto clients installed on Windows):**
```cmd
# Replace <YOUR_PI_IP> with your actual Pi 4's IP address
mosquitto_pub -h <YOUR_PI_IP> -t "test/topic" -m "hello from Windows"
```

## Quick Reference

| Service | Port | Protocol | Access |
|---------|------|----------|--------|
| Vulnerable MQTT | 1883 | TCP | No auth |
| Hardened MQTT | 8883 | TCP | TLS + mTLS |
| Dashboard | 5000 | HTTP | Web browser |

| File | Purpose |
|------|---------|
| `compose.vulnerable.yaml` | Phase 1 setup (port 1883) |
| `compose.hardened.yaml` | Phase 2 setup (port 8883, TLS) |
| `broker-vulnerable/mosquitto.conf` | Vulnerable broker config |
| `broker-hardened/mosquitto.conf` | Hardened broker config |
| `broker-hardened/acl.conf` | Access control rules |
| `pki/certs/` | Generated certificates |

## Next Steps

1. ✅ Raspberry Pi broker running
2. 📱 Flash ESP32 with Arduino firmware (see `docs/hardware-testing-guide.md`)
3. 🔍 Monitor MQTT traffic with `mosquitto_sub`
4. 🌐 Access dashboard at http://<YOUR_PI_IP>:5000 (replace with your Pi 4's IP)
5. 🛡️ Test attack scenarios (Phase 1) vs. security (Phase 2)
