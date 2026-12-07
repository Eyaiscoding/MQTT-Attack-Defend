# Contrat MQTT issu des firmwares

Les deux cibles PlatformIO `esp32dev` emploient Arduino, PubSubClient 2.8, ArduinoJson 6.21, DHT et le support Wi-Fi ESP32. PubSubClient utilise MQTT 3.1.1 par défaut. Le firmware de référence utilise `WiFiClient`. Le firmware durci utilise `WiFiClientSecure` avec CA, certificat et clé client. Tous deux ont `192.168.1.100` comme adresse d’exemple.

| Topic | Producteur → consommateur | Payload et unité | QoS publié | Retenu |
| --- | --- | --- | --- | --- |
| `iot/projet4/capteurs/temperature` | ESP32 → dashboard | `{"temp":24.5,"hum":55.0,"uptime":120}`, °C, % HR, secondes depuis démarrage | 0 | Non |
| `iot/projet4/status` | ESP32 → dashboard | `state:"online"`, `ip`, `rssi`, `heap`, `uptime`, `client_id` et, en mode durci, `tls` et `tls_handshake_ms` | 0 | Oui |
| `iot/projet4/actionneurs/relais` | dashboard → ESP32 | Texte `ON` / `OFF`. Le firmware accepte aussi `1` / `0` et normalise casse et espaces. | Dashboard 0, abonnement ESP32 demande 1 | Non |
| `iot/projet4/actionneurs/relais/state` | ESP32 → dashboard | `{"relay":"ON","timestamp":125}`. Le champ `timestamp` est un temps depuis démarrage, calculé avec `millis()/1000`. | 0 | Oui |

Les mesures arrivent environ toutes les cinq secondes hors mode benchmark et hors erreur du DHT11. Elles sont arrondies à une décimale dans le firmware. L’annonce est émise dans `setup()`, après la première connexion. Aucune dernière volonté MQTT n’est configurée pour annoncer la perte du nœud. Le tableau de bord utilise donc les mesures récentes pour estimer sa disponibilité et étiquette les états retenus comme tels.

Au démarrage, le GPIO 2 est initialisé à LOW. Les commandes valides modifient le GPIO selon un modèle actif HIGH et déclenchent la publication d’état. Un retour JSON décrit l’état logique. L’absence de retour dans le délai peut aussi correspondre à la perte d’un message QoS 0. Le tableau de bord ne réémet pas les demandes expirées.

Le client MQTT de référence déclare `ESP32_Node_01`. Le durci déclare `esp32-node-01`. Le broker tire l’identité ACL du **CN du certificat**, indépendamment du client ID MQTT. Les CN attendus sont `esp32-node-01` et `dashboard-01`. Les ACL utilisent quatre topics exacts. Le simulateur garde le même rôle de certificat dans une PKI locale séparée et s’annonce comme `esp32-simulated`. La télémétrie est synthétique. Les firmwares et les interfaces MQTT restent compatibles.
