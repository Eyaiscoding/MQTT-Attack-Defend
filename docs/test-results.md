# Résultats de vérification — 6 décembre 2026

La recette logicielle a été exécutée avec de vrais processus Mosquitto, Paho MQTT 2.1.0 et un nœud simulé. Les certificats de test ont été émis dans des répertoires temporaires. Le banc utilise la boucle locale et des ports temporaires, sans accès à un broker tiers.

| Environnement | Commande principale | Résultat |
| --- | --- | --- |
| Windows 11, Python 3.13, Mosquitto 2.1.4 portable | `py -m unittest discover -s tests -v` avec `MQTT_INTEGRATION=1` et `MOSQUITTO_EXE` | 7 sur 7, en 22,260 s lors du dernier passage |
| Ubuntu 26.04 WSL2, Mosquitto 2.0.22 extrait du paquet Ubuntu | `MQTT_INTEGRATION=1 python3 -m unittest discover -s tests -v` avec les chemins du broker, de Paho et des bibliothèques | 7 sur 7, en 5,498 s |
| Git Bash, OpenSSL | `py tools/prepare_lab.py --pki` et `openssl verify -x509_strict -purpose …` | Certificat serveur, dashboard et ESP32 local validés |
| Edge piloté par Playwright | Lancement natif de chaque mode, actions ON/OFF et affichage du journal | Deux modes, données et historique visibles, retours ON/OFF vérifiés, rendu à 390 px sans débordement de page |
| Ubuntu WSL2, tcpdump et TShark 4.6.4 | `tcpdump -i lo -s 0 …`, puis `tshark -r … -Y mqtt` ou `-Y tls` avec le décodeur du port | 26 trames MQTT sur 54 en référence. 35 trames TLS sur 63 et zéro MQTT décodée en durci. TLS 1.3 sélectionné par les deux sessions de la capture |
| Docker Compose v5.5.1 | `docker compose -f compose.yaml -f compose.<mode>.yaml --profile sim config --quiet` | Les deux modèles sont valides, un seul port MQTT publié dans chaque modèle |
| Docker Desktop | `docker version`, `docker desktop start --timeout 45`, puis tentative de redémarrage | Exécution des conteneurs bloquée par l’absence du pipe `dockerDesktopLinuxEngine`. Le redémarrage a expiré |
| Analyse statique | `py -m compileall -q dashboard tools tests`, `node --check dashboard/web/app.js`, analyseur PowerShell et `git diff --check` | Exécutées avec succès |

## Rejouer le banc

Windows avec Git Bash. Adapter le chemin à l’emplacement de Mosquitto. Le chemin court pointe vers la copie portable préparée dans ce dépôt.

```bash
py -m pip install -r dashboard/requirements.txt
export MOSQUITTO_EXE="$(pwd -W)/.local/tools/portable-windows/mosquitto.exe"
MQTT_INTEGRATION=1 py -m unittest discover -s tests -v
```

Sur Ubuntu ou Raspberry Pi avec Mosquitto et Paho installés, exécuter `MQTT_INTEGRATION=1 python3 -m unittest discover -s tests -v`. Sur le WSL de ce poste, les paquets ont été extraits sous `.local/tools/linux` sans installation de service.

```bash
export lab_tools="$PWD/.local/tools/linux"
LD_LIBRARY_PATH="$lab_tools/usr/lib/x86_64-linux-gnu" \
PYTHONPATH="$lab_tools/usr/lib/python3/dist-packages" \
MOSQUITTO_EXE="$lab_tools/usr/sbin/mosquitto" \
MQTT_INTEGRATION=1 python3 -m unittest discover -s tests -v
```

Sans `MQTT_INTEGRATION=1`, la suite exécute cinq tests unitaires et signale explicitement deux intégrations ignorées.

Sur le banc WSL isolé, la collecte a utilisé `tcpdump -i lo -U -s 0 -w <fichier> 'host 127.0.0.1 and tcp port <port>'`, une fois pour 1883 et une fois pour 8883. Les décomptes utilisent `tshark -r <fichier> -d tcp.port==<port>,<protocole> -Y <protocole> -T fields -e frame.number`, et le champ `tls.handshake.extensions.supported_version` pour les Server Hello.

## Observations réelles

- La référence a consigné une session anonyme de `esp32-simulated`. Le mode durci a associé ce client à `esp32-node-01`, distinct de `dashboard-01`. SQLite a rendu les mesures visibles après réouverture de la base, et les deux modes ont reçu les retours ON et OFF.
- Un client TLS de contrôle a négocié TLS 1.2 avec un certificat valide. Les contrôles ont observé un refus sans certificat, avec un certificat sous une CA étrangère et lors d’une vérification de nom erroné. Le dashboard a continué à recevoir les mesures autorisées.
- Mosquitto a renvoyé `Not authorized` en MQTT 5 pour le cas d’écriture hors rôle. Le relevé sentinelle est resté absent de SQLite. L’abonnement de contrôle aux événements actionneur a reçu le retour autorisé et aucun message de commande.
- Le contrôle Web a confirmé le refus sans authentification, le refus de commande sans l’en-tête requis et l’indisponibilité de la commande avant l’arrivée d’une mesure.

Extrait WSL du test d’intégration durci.

```text
OpenSSL Error[0]: error:0A000086:SSL routines::certificate verify failed
OpenSSL Error[0]: error:0A0000C7:SSL routines::peer did not return a certificate
Denied PUBLISH from dashboard-acl-regression (d0, q1, r0, m2, 'iot/projet4/capteurs/temperature', ... (20 bytes))
Ran 7 tests in 5.498s
OK
```

## Échecs diagnostiqués

- Python 3.13 a refusé la CA de développement initiale en mode strict, faute d’extension `keyUsage`. Les scripts existants émettent maintenant une CA avec droits de signature déclarés et des feuilles client à usage explicite. Les certificats locaux régénérés passent la vérification stricte. La PKI finale reste à vérifier avec Eya.
- Deux défauts du premier banc ont été corrigés après exécution. La requête HTTP utilisait un nom Python masquant son module. L’attente de démarrage consultait la sortie console tamponnée sous Windows. Elle lit désormais le journal actif du broker.
- Le premier passage rapide d’un mode à l’autre sous WSL a rencontré l’état TCP transitoire d’un port en cours de réutilisation. Le contrôle de disponibilité tient maintenant compte de cet état sur Linux, et le changement de mode a réussi lors de la capture finale.
- Docker Desktop est devenu inaccessible par son pipe Linux et n’a pas récupéré lors du redémarrage. La recette native et WSL est disponible pour la présentation sur ce poste.

## Preuves et portée

Les enregistrements Edge `01-dashboard-reference.webm` et `02-dashboard-durci.webm`, les captures d’écran correspondantes et les sorties brutes sont conservés dans [le dossier de preuves local](../wireshark-captures/evidence/). Les deux clips montrent des mesures synthétiques. Voir [l’inventaire réseau](../wireshark-captures/README.md) pour les paquets, extraits et limites de capture.

Le déploiement sur Raspberry Pi, la recette avec l’ESP32 physique et les mesures de connexion, de heap et d’énergie sont à confirmer avec le matériel et les données d’Eya.
