# Intégration ESP32 et Raspberry Pi

Répartition pour la séance. Eya vérifie le câblage, les deux firmwares et la PKI finale. Malak prépare le Pi, démarre le broker et le tableau de bord, puis relève les journaux et les captures. Faire les deux modes successivement sur le réseau isolé du TP.

Les deux modes Compose ont fonctionné sur Windows avec le simulateur. Le premier démarrage sur le Pi et la recette avec l’ESP32 physique restent à faire. [Recette Docker](test-results.md)

## Avant le premier démarrage

- [ ] Réserver l’IP du Pi sur le Wi-Fi du TP. Le dépôt utilise `192.168.1.100` comme exemple. Utiliser l’IP réelle dans `LAB_BIND_IP` sur le Pi et dans `MQTT_BROKER` du firmware. Un nom DNS est possible si l’ESP32 le résout et que le SAN du certificat le couvre.
- [ ] Vérifier l’heure du Pi et celle utilisée par l’ESP32 pour TLS. Dans les deux firmwares, régler localement `WIFI_SSID` et `WIFI_PASSWORD`. Laisser `BENCHMARK_MODE=0` pendant la démo fonctionnelle. Garder les identifiants Wi-Fi et les clés hors de Git.
- [ ] Vérifier le DHT11 sur GPIO 4 et la LED ou le relais sur GPIO 2. Le code commande un niveau haut pour ON. Confirmer le câblage, les niveaux et le comportement de l’actionneur avec Eya avant de l’alimenter.

| Emplacement | Fichiers à remettre par canal privé | Identité à vérifier |
| --- | --- | --- |
| Pi, `.local/hardware-pki/` | `ca.crt`, `server.crt`, `server.key`, `dashboard-client.crt`, `dashboard-client.key` | SAN serveur couvrant l’adresse du firmware et `mqtt.projet4.local` pour le dashboard. CN client `dashboard-01` |
| ESP32, `firmware-hardened/src/certs.h` | Incorporer `ca.crt`, `esp32-client.crt`, `esp32-client.key` d’après `certs.h.example` | CN client `esp32-node-01`. Le `MQTT_CLIENT_ID` durci est déjà réglé à `esp32-node-01` |
| Garde d’Eya | `ca.key` conservée hors ligne | L’autorité finale signe les trois certificats de feuille |

Sur le Pi, depuis le dépôt, préparer les droits une fois les fichiers reçus. Remplacer l’IP d’exemple par celle du Pi.

```bash
docker version
docker compose version
export LAB_BIND_IP=192.168.1.100
export DEVICE_SOURCE=hardware
export MQTT_CERT_DIR=./.local/hardware-pki
python3 tools/prepare_lab.py
sudo chgrp 1883 .local/operator-password "$MQTT_CERT_DIR"/*.key "$MQTT_CERT_DIR"/*.crt
chmod 0640 .local/operator-password "$MQTT_CERT_DIR"/*.key "$MQTT_CERT_DIR"/*.crt
openssl x509 -in "$MQTT_CERT_DIR/server.crt" -noout -subject -dates -ext subjectAltName
openssl x509 -in "$MQTT_CERT_DIR/dashboard-client.crt" -noout -subject -ext extendedKeyUsage
openssl verify -x509_strict -purpose sslserver -verify_hostname mqtt.projet4.local \
  -CAfile "$MQTT_CERT_DIR/ca.crt" "$MQTT_CERT_DIR/server.crt"
openssl verify -x509_strict -purpose sslclient \
  -CAfile "$MQTT_CERT_DIR/ca.crt" "$MQTT_CERT_DIR/dashboard-client.crt"
```

Si le firmware utilise l’IP du Pi, vérifier aussi le SAN IP. Pour un nom DNS, utiliser `-verify_hostname` avec le nom réellement configuré. Sur le poste d’Eya, vérifier le certificat ESP32 avec `openssl x509 -in esp32-client.crt -noout -subject -ext extendedKeyUsage` puis `openssl verify -x509_strict -purpose sslclient -CAfile ca.crt esp32-client.crt`.

```bash
openssl verify -x509_strict -purpose sslserver -verify_ip "$LAB_BIND_IP" \
  -CAfile "$MQTT_CERT_DIR/ca.crt" "$MQTT_CERT_DIR/server.crt"
```

## Recette physique sur le Pi

1. **Référence.** Démarrer le broker et le dashboard sur le Pi avec les variables ci-dessus. Sur le poste d’Eya, téléverser le firmware de référence sur 1883, puis ouvrir le moniteur série. Sur le poste opérateur, ouvrir le tunnel SSH et afficher <http://127.0.0.1:8000/>. Se connecter avec `operator` et le fichier secret du Pi. Vérifier deux mesures, cliquer ON puis OFF et observer à la fois le retour MQTT et la LED ou le relais. Sauvegarder la capture réseau et le journal pendant cette session.

```bash
# Pi
docker compose -f compose.yaml -f compose.vulnerable.yaml up -d --build --wait --wait-timeout 60 broker dashboard
docker compose -f compose.yaml -f compose.vulnerable.yaml ps
docker compose -f compose.yaml -f compose.vulnerable.yaml logs --tail=50 broker dashboard

# Poste d’Eya, depuis la racine du dépôt
pio run -d firmware-vulnerable -t upload
pio device monitor -b 115200

# Poste opérateur, dans un terminal séparé
ssh -N -L 127.0.0.1:8000:127.0.0.1:8000 pi@192.168.1.100
```

2. **Durci.** Arrêter la référence avant le démarrage de la seconde phase. Téléverser le firmware TLS sur 8883 après préparation de `certs.h`. Confirmer les deux identités dans le journal, vérifier la télémétrie et les commandes de nouveau, puis sauvegarder la capture et le journal de cette phase. Depuis Windows, vérifier que 8883 répond et que 1883 est fermé sur l’IP du Pi.

```bash
# Pi
docker compose -f compose.yaml -f compose.vulnerable.yaml down
docker compose -f compose.yaml -f compose.hardened.yaml up -d --build --wait --wait-timeout 60 broker dashboard
docker compose -f compose.yaml -f compose.hardened.yaml ps
docker compose -f compose.yaml -f compose.hardened.yaml logs --tail=50 broker dashboard
docker compose -f compose.yaml -f compose.hardened.yaml exec -T broker netstat -lnt

# Poste d’Eya, fermer d’abord le moniteur série précédent
pio run -d firmware-hardened -t upload
pio device monitor -b 115200
```

```powershell
# Poste Windows opérateur, remplacer l’IP si nécessaire
Test-NetConnection 192.168.1.100 -Port 8883
Test-NetConnection 192.168.1.100 -Port 1883
```

3. **Perte du nœud.** Déconnecter l’ESP32 en gardant le broker actif. Observer la disparition de la télémétrie récente après environ 16 secondes et le blocage du contrôle. Reconnecter, attendre une nouvelle mesure et vérifier le retour du contrôle. Terminer avec le relais à OFF. Garder le mode durci ou arrêter les services avec `docker compose -f compose.yaml -f compose.hardened.yaml down`.

| Topic à repérer dans le journal ou la capture | Sens et contenu attendu |
| --- | --- |
| `iot/projet4/capteurs/temperature` | Capteur → dashboard. JSON `temp`, `hum`, `uptime` |
| `iot/projet4/status` | Capteur → dashboard. Annonce de présence retenue |
| `iot/projet4/actionneurs/relais` | Dashboard → ESP32. Texte ON/OFF, sans rétention |
| `iot/projet4/actionneurs/relais/state` | ESP32 → dashboard. État logique, avec temps depuis le démarrage |

**Si ça bloque.** Vérifier d’abord les journaux du Pi et du moniteur série. Sur un échec TLS, contrôler l’heure, l’adresse/SAN, la CA commune, les paires certificat/clé, les CN et les permissions. Sur une absence de mesures, vérifier le Wi-Fi, le mode, le câblage du DHT11 et le topic. Sur un retour manquant, vérifier l’abonnement de l’ESP32, la polarité et la LED physique. La [procédure complète](deployment.md) détaille les réglages du Pi.

## Repli logiciel sur Windows

Depuis Git Bash, utiliser le Mosquitto portable du poste et lancer les modes à tour de rôle. Arrêter avec Ctrl+C avant de changer de mode.

```bash
py -m pip install -r dashboard/requirements.txt
export MOSQUITTO_EXE="$(pwd -W)/.local/tools/portable-windows/mosquitto.exe"
py tools/prepare_lab.py --pki
py -m tools.run_lab vulnerable
# Après Ctrl+C
py -m tools.run_lab hardened
```

Utiliser <http://127.0.0.1:8000/>, le compte `operator` et `.local/operator-password` de Windows. Présenter explicitement le **simulateur**. Conserver les traces et vidéos du repli avec la mention « essai logiciel ». [Fichiers à remettre](evidence-inventory.md)
