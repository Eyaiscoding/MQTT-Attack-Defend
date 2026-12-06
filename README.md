# Projet 4 — Attaque et défense d’une chaîne MQTT

Projet SUP’COM, spécialisation MIT, réalisé par Eya et Malak. Un ESP32 mesure la température et l’humidité avec un DHT11. Le tableau de bord lit ces mesures et peut demander l’allumage ou l’extinction d’une LED ou d’un relais. Mosquitto achemine les messages entre les deux. Un ESP32 simulé permet d’exécuter les deux chaînes sur un seul ordinateur.

| Mode | Transport | Identité et droits | Usage |
| --- | --- | --- | --- |
| Vulnérable | MQTT sur TCP, 1883 | Connexions anonymes | Référence sur boucle locale ou réseau de TP isolé |
| Durci | MQTT sur TLS, 8883 | Certificats clients, deux profils ACL | Démonstration durcie et intégration matérielle |

## Démarrer sur Windows avec Git Bash

1. Ouvrir **Docker Desktop** avec le moteur Linux. Dans Git Bash, vérifier que `docker version` affiche les sections **Client** et **Server**, puis lancer `docker compose version`.
2. Ouvrir le dépôt dans Git Bash. Installer Python 3.11 ou ultérieur et Git for Windows. La création de la PKI locale utilise OpenSSL, généralement fourni par Git for Windows.
3. Créer le secret opérateur puis démarrer le premier mode.

```bash
export LAB_BIND_IP=127.0.0.1 DEVICE_SOURCE=simulator
py tools/prepare_lab.py
docker compose -f compose.yaml -f compose.vulnerable.yaml --profile sim up -d --build --wait --wait-timeout 60
docker compose -f compose.yaml -f compose.vulnerable.yaml --profile sim ps
docker compose -f compose.yaml -f compose.vulnerable.yaml --profile sim logs --tail=40 broker dashboard simulator
```

Ouvrir <http://127.0.0.1:8000/>. Saisir `operator` et le contenu du fichier local `.local/operator-password` dans la fenêtre d’authentification. Attendre une mesure, puis utiliser **Allumer** ou **Éteindre** et observer le retour simulé dans **Dernier état rapporté**. L’historique SQLite est conservé lors de l’arrêt.

Pour passer au mode durci, arrêter la première chaîne avant de démarrer la seconde.

```bash
docker compose -f compose.yaml -f compose.vulnerable.yaml --profile sim down
py tools/prepare_lab.py --pki
export MQTT_CERT_DIR=./.local/dev-pki
docker compose -f compose.yaml -f compose.hardened.yaml --profile sim up -d --build --wait --wait-timeout 60
docker compose -f compose.yaml -f compose.hardened.yaml --profile sim ps
docker compose -f compose.yaml -f compose.hardened.yaml --profile sim logs --tail=40 broker dashboard simulator
```

Le tableau de bord garde la même adresse HTTP et affiche **Durci** et **MQTT / mTLS**. Attendre une nouvelle mesure et vérifier à nouveau les retours ON/OFF. `ps` affiche 8883 pour le broker durci et 8000 pour le dashboard, tous deux liés à `127.0.0.1` par défaut. Les fichiers `.local/dev-pki` servent à cette démonstration logicielle. Compose conserve SQLite et le journal du broker dans deux volumes nommés. La persistance interne de Mosquitto est désactivée et son répertoire de données utilise un montage temporaire en mémoire. Arrêter avec la commande suivante pour conserver les volumes nommés.

```bash
docker compose -f compose.yaml -f compose.hardened.yaml --profile sim down
```

### Windows sans Docker

Installer [Mosquitto pour Windows](https://mosquitto.org/download/) ou utiliser un exécutable local existant. Dans Git Bash, adapter le chemin à l’installation. Ce mode lance Mosquitto, le tableau de bord et le simulateur sur la machine.

```bash
py -m pip install -r dashboard/requirements.txt
export MOSQUITTO_EXE='C:/Program Files/mosquitto/mosquitto.exe'
py -m tools.run_lab vulnerable
# Arrêter avec Ctrl+C avant de changer de mode
py -m tools.run_lab hardened
```

En cas de conflit de port avec le service Windows Mosquitto, utiliser le moteur Docker ou libérer le port dans les services Windows avant de relancer. Le journal natif se trouve sous `.local/native/<mode>/`. Si Git Bash ou OpenSSL ne démarre pas, utiliser le chemin Linux avec Bash et OpenSSL (WSL ou Pi).

### Tests

```bash
py -m unittest discover -s tests -v
MQTT_INTEGRATION=1 py -m unittest discover -s tests -v
```

La deuxième commande exige Mosquitto dans le `PATH` ou `MOSQUITTO_EXE`, OpenSSL et les dépendances Python. Elle crée des instances Mosquitto temporaires sur des ports de boucle locale. La recette Compose exécute des contrôles distincts contre les services effectivement démarrés. [Résultats et commandes de recette](docs/test-results.md)

## Raspberry Pi et ESP32

Suivre le [déploiement Raspberry Pi](docs/deployment.md) pour le réseau de TP, les certificats et les permissions. Les [instructions firmware de la phase 1](firmware-vulnerable/README.md) et de la [phase 2](firmware-hardened/README.md) couvrent PlatformIO et le montage. Coordonner avec Eya le nom ou l’adresse du broker, la CA et la configuration Wi-Fi. En matériel, démarrer en mode `DEVICE_SOURCE=hardware` sans profil `sim`.

## Lire le système

- **MQTT** transporte des messages. Un producteur publie sur un topic et les abonnés autorisés reçoivent les messages correspondants. **Mosquitto** est le broker qui gère cette distribution.
- **TLS** chiffre la communication et authentifie le serveur lorsque le client vérifie le certificat et son nom. En **mTLS**, le broker vérifie aussi le certificat du client.
- La **PKI** rassemble l’autorité de certification (CA), les certificats et le processus d’émission. L’**ACL** fixe les opérations et topics accessibles à chaque identité.
- La [carte des topics](docs/mqtt-contract.md) documente le JSON, le QoS et les messages retenus. L’[architecture](docs/architecture.md) suit les messages jusqu’au navigateur et à SQLite.

## Documents du projet

| Besoin | Document |
| --- | --- |
| Audit et priorités | [Audit](docs/audit.md), [cahier des charges](docs/cahier-des-charges.md) |
| Validation et preuves | [Validation](docs/security-validation.md), [tests](docs/test-results.md), [Wireshark](wireshark-captures/README.md) |
| Rapport et risques | [Contribution IEEE de Malak](docs/report-malak.md), [analyse des risques](docs/risk-analysis.md), [rapport d’Eya](docs/rapport_ieee_eya.md) |
| Démonstration et soutenance | [Guide opérateur et vidéo](docs/demo-guide.md), [checklist matérielle](docs/hardware-checklist.md), [pièces à remettre](docs/evidence-inventory.md), [affiche](docs/poster-layout.md), [fiche de révision](docs/training-malak.md) |

## Dépannage rapide

- **Identifiants Web** : utilisateur `operator`, avec le mot de passe du fichier préparé sur ce poste. Utiliser `127.0.0.1:8000` ou `localhost:8000`.
- **Pas de mesures** : vérifier les journaux du broker et du simulateur et attendre un cycle de cinq secondes. En matériel, vérifier le moniteur série et l’absence du simulateur.
- **TLS indisponible** : vérifier le chemin du CA, la paire certificat/clé, les permissions, la date ainsi que le SAN du serveur. Les clients vérifient le nom du serveur.
- **Relais indisponible** : le tableau de bord exige une mesure récente et des abonnements actifs. Le firmware indique son état logique sur le topic de retour. Confirmer un effet physique en observant la LED ou le relais.
