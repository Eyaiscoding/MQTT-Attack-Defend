# Résultats de vérification — 6 décembre 2026

La recette logicielle a été exécutée avec de vrais processus Mosquitto, Paho MQTT 2.1.0 et un nœud simulé. Les certificats de test ont été émis dans des répertoires temporaires. Le banc utilise la boucle locale et des ports temporaires, sans accès à un broker tiers.

## Recette Windows après stabilisation

Python 3.13.13, Mosquitto 2.1.4 portable. Les trois passages ci-dessous se sont succédé avec le même code. Chacun relance la suite complète et recrée les brokers, les certificats et les données de test.

| Passage | Tests réussis | Durée | Journal brut local |
| --- | --- | --- | --- |
| 1 | 12 sur 12 | 73,011 s | [run-1.log](../wireshark-captures/evidence/windows-acceptance/run-1.log) |
| 2 | 12 sur 12 | 62,765 s | [run-2.log](../wireshark-captures/evidence/windows-acceptance/run-2.log) |
| 3 | 12 sur 12 | 62,729 s | [run-3.log](../wireshark-captures/evidence/windows-acceptance/run-3.log) |

Contrôle complémentaire sous Ubuntu WSL2 sur ce même poste, avec Mosquitto 2.0.22. La suite étendue passe 12 tests sur 12 en 28,393 s. [Journal WSL](../wireshark-captures/evidence/windows-acceptance/wsl-mosquitto-2.0.22.log)

- **TLS.** Un test Windows antérieur a reçu `ConnectionResetError [WinError 10054]` lors d’une demande sans certificat fiable, alors que la suite n’acceptait qu’une exception TLS. La nouvelle assertion exige un refus Mosquitto du même pair TCP et un motif attendu. Un test du parseur vérifie qu’un ancien refus ou le refus d’un autre pair ne suffit pas. Les trois passages ont observé les deux alertes TLS attendues et leurs lignes Mosquitto, ainsi que le refus du nom serveur incorrect. Le reset intermittent ne s’est pas reproduit.
- **Autorisations.** Les 16 combinaisons rôle/topic/lecture ou écriture des quatre topics, ainsi que deux écritures sur un topic sans permission déclarée, correspondent à la politique. Le journal confirme les PUBACK `Not authorized`. Les livraisons autorisées restent correctes. En bout de chaîne, la commande refusée n’atteint pas le simulateur, qui reste à OFF, et la mesure sentinelle reste absente de SQLite. Une mesure ultérieure et les demandes ON/OFF légitimes réussissent. [Matrice et périmètre](security-validation.md)
- **Dashboard.** À chaque passage, l’origine étrangère reçoit HTTP 403 dans les deux modes. Sur le broker durci, la fraîcheur expire au seuil normal de 16 s, la commande en état périmé reçoit HTTP 409 et la reconnexion rend la télémétrie et le contrôle disponibles. L’arrêt du broker interrompt une commande en attente.
- **Preuves conservées.** Une nouvelle lecture des PCAP originaux par TShark confirme 26 trames MQTT sur 54 en référence et 35 trames TLS sur 63 en durci. Les trois vidéos originales ont été relues dans Edge. Elles illustrent la campagne logicielle précédente et durent ensemble 38,4 secondes. Les 14 fichiers d’origine ont conservé le même SHA-256. Les journaux ci-dessus accompagnent la nouvelle recette. [Fichiers à remettre](evidence-inventory.md)

La commande de la suite est `MQTT_INTEGRATION=1 py -m unittest discover -s tests -v` depuis Git Bash, après préparation de `MOSQUITTO_EXE` ci-dessous. En PowerShell, la recette a fixé `MQTT_INTEGRATION=1` et a exécuté cette même commande trois fois de suite avec un exécutable Mosquitto inchangé.

## Recette réelle sous Docker Desktop

Docker Desktop 4.92.0, moteur Linux/amd64 29.8.0, Compose 5.5.1 et Mosquitto 2.0.23. Les deux piles ont été construites et démarrées successivement sous un projet isolé `mqtt-projet4-runtime`. La recette utilise le dashboard HTTP, les clients MQTT et les journaux des conteneurs en cours d’exécution.

| Contrôle | Référence | Durci |
| --- | --- | --- |
| Démarrage et télémétrie | Broker, dashboard et simulateur actifs. Connexions MQTT anonymes, mesures synthétiques et retours ON/OFF observés | Les trois services sont actifs. Dashboard et simulateur connectés avec les CN attendus, mesures et retours ON/OFF observés |
| Ports MQTT | Windows publie `127.0.0.1:1883` | Windows publie `127.0.0.1:8883`. Aucun listener Windows ni connexion possible sur 1883. Dans le conteneur broker, les sockets MQTT écoutent uniquement sur 8883 en IPv4 et IPv6 |
| TLS et autorisation | Trafic MQTT de référence | Client avec certificat accepté en TLS 1.3, nom du serveur vérifié. Connexion sans certificat refusée et visible dans le journal. Écriture synthétique hors rôle refusée par le PUBACK et absente de SQLite |
| Montages | Journal et base SQLite en volumes nommés | CA et paire propres à chaque rôle, montées en lecture seule et lisibles par les services. SQLite et journal en volumes nommés |
| Persistance et arrêt | Une mesure retrouvée à l’identique après `down` puis recréation du broker et du dashboard, simulateur arrêté. Les ports locaux se ferment à l’arrêt | Deux mesures retrouvées à l’identique dans les mêmes conditions. Arrêt complet et fermeture des ports confirmés |

Le premier passage a confirmé le fonctionnement des deux modes et révélé que l’image Mosquitto créait un volume anonyme sur `/mosquitto/data` à chaque recréation malgré `persistence false`. Le montage `tmpfs` a supprimé ces volumes anonymes. Le passage final a confirmé que seuls les volumes nommés SQLite et journal sont créés. Les conteneurs, le réseau et les volumes du projet de recette ont été nettoyés. Les trois volumes Docker préexistants ont été vérifiés après le nettoyage. Les bases natives Windows conservent leurs 10 relevés de référence et 6 relevés durcis.

Commandes de démarrage effectivement exécutées depuis la racine du dépôt. Le préfixe `-p mqtt-projet4-runtime` isole la recette des autres projets locaux.

```bash
docker compose -p mqtt-projet4-runtime -f compose.yaml -f compose.vulnerable.yaml --profile sim up -d --build --wait --wait-timeout 60
docker compose -p mqtt-projet4-runtime -f compose.yaml -f compose.vulnerable.yaml --profile sim ps
docker compose -p mqtt-projet4-runtime -f compose.yaml -f compose.vulnerable.yaml --profile sim down

docker compose -p mqtt-projet4-runtime -f compose.yaml -f compose.hardened.yaml --profile sim up -d --build --wait --wait-timeout 60
docker compose -p mqtt-projet4-runtime -f compose.yaml -f compose.hardened.yaml --profile sim ps
docker compose -p mqtt-projet4-runtime -f compose.yaml -f compose.hardened.yaml --profile sim exec -T broker netstat -lnt
docker compose -p mqtt-projet4-runtime -f compose.yaml -f compose.hardened.yaml --profile sim down
```

Après chaque démarrage, les contrôles ont été exécutés sur ce poste avec `py .local/tools/compose_runtime_acceptance.py vulnerable` ou `py .local/tools/compose_runtime_acceptance.py hardened`. Ce banc local cible le projet de recette. Il exécute `stop simulator`, puis `down` et `up -d --wait --wait-timeout 60 broker dashboard`, compare l’historique Web et le nombre de lignes SQLite et arrête la pile. Les journaux finaux consignent les assertions et les événements réels des services. [Résultat référence](../wireshark-captures/evidence/docker-acceptance/vulnerable-final.log) · [Services référence](../wireshark-captures/evidence/docker-acceptance/vulnerable-services-final.log) · [Résultat durci](../wireshark-captures/evidence/docker-acceptance/hardened-final.log) · [Services durcis](../wireshark-captures/evidence/docker-acceptance/hardened-services-final.log)

## Campagne logicielle originale

| Environnement | Commande principale | Résultat |
| --- | --- | --- |
| Windows 11, Python 3.13, Mosquitto 2.1.4 portable | `py -m unittest discover -s tests -v` avec `MQTT_INTEGRATION=1` et `MOSQUITTO_EXE` | 7 sur 7, en 22,260 s avant l’extension de la suite |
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

Sans `MQTT_INTEGRATION=1`, la suite actuelle exécute six tests unitaires et signale explicitement six intégrations ignorées.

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
