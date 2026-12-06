# Déployer sur Raspberry Pi OS

Procédure prévue pour Raspberry Pi OS Lite 64 bits, Docker Engine avec Compose v2, Python 3, Bash et OpenSSL. Les manipulations matérielles sont à valider avec le Pi et l’ESP32. Pour la documentation d’installation du moteur, suivre [Docker Engine sur Debian](https://docs.docker.com/engine/install/debian/).

## Réseau du TP

1. Préparer un réseau privé de TP comportant le Pi, l’ESP32 et le poste opérateur. Réserver l’IP du Pi et faire résoudre le nom choisi par le Pi et l’ESP32. Exemple des scripts d’Eya : `192.168.1.100` ou `mqtt.projet4.local`, selon le SAN signé.
2. Vérifier la date du Pi et l’horloge utilisée par l’ESP32. Les certificats imposent une période de validité. Établir l’administration SSH par clé depuis le poste opérateur.
3. Garder le Web sur la boucle locale. Autoriser 8883 depuis le seul sous-réseau de TP sur l’interface choisie. Pour la courte recette de référence, autoriser 1883 sur ce réseau isolé uniquement. Éviter une écoute sur toutes les interfaces. Les ports publiés Docker peuvent contourner les règles UFW usuelles sur Linux. Appliquer la restriction sur le réseau de TP et, si nécessaire, au niveau du filtrage Docker. [Filtrage des paquets Docker](https://docs.docker.com/engine/network/packet-filtering-firewalls/)

Confirmer le moteur avec `docker version` et `docker compose version`. Utiliser le dépôt de l’équipe depuis le répertoire de travail local. Si le Pi exécute déjà un service Mosquitto sur la même IP et le même port, vérifier le conflit avant de lancer Compose.

## Installer les certificats remis par Eya

| Rôle | Fichiers nécessaires | Contrôle |
| --- | --- | --- |
| Mosquitto | `ca.crt`, `server.crt`, `server.key` | Chaîne, EKU serveur et SAN de l’adresse réellement utilisée |
| Dashboard | `ca.crt`, `dashboard-client.crt`, `dashboard-client.key` | EKU client, CN `dashboard-01` |
| ESP32 | CA, `esp32-client.crt`, `esp32-client.key`, intégrés selon `certs.h.example` | EKU client, CN `esp32-node-01` |
| CA | `ca.key` sous la garde d’Eya | Hors Pi, images Docker, dépôt et partages |

Placer les cinq fichiers du broker et du dashboard dans `.local/hardware-pki/` sur le Pi via un canal privé. La configuration Compose monte chacun des fichiers nécessaires en lecture seule dans son service. Le simulateur n’est pas utilisé ici. Préparer le répertoire et le secret Web.

```bash
umask 077
mkdir -p .local/hardware-pki
python3 tools/prepare_lab.py
# Après dépôt des cinq fichiers par le canal privé :
sudo chgrp 1883 .local/operator-password .local/hardware-pki/*.key .local/hardware-pki/*.crt
chmod 0640 .local/operator-password .local/hardware-pki/*.key .local/hardware-pki/*.crt
openssl x509 -in .local/hardware-pki/server.crt -noout -subject -dates -ext subjectAltName
openssl x509 -in .local/hardware-pki/dashboard-client.crt -noout -subject -dates -ext extendedKeyUsage
openssl verify -x509_strict -purpose sslserver -CAfile .local/hardware-pki/ca.crt .local/hardware-pki/server.crt
openssl verify -x509_strict -purpose sslclient -CAfile .local/hardware-pki/ca.crt .local/hardware-pki/dashboard-client.crt
```

Le processus dashboard dans l’image utilise UID/GID 1883. La recette vise un moteur Docker rootful. Les utilisateurs qui lancent Docker doivent être des administrateurs du Pi. Pour une démonstration locale Linux avec la PKI de développement, appliquer la même règle de groupe à `.local/operator-password` et aux trois clés de `.local/dev-pki/`. Sur Windows, protéger le dossier `.local` avec les ACL du compte et éviter les répertoires synchronisés ou partagés pour les clés finales.

Si `openssl verify -x509_strict` indique que la CA n’a pas de `keyUsage`, faire valider par Eya une réémission coordonnée avec les scripts corrigés. Les scripts déclarent maintenant l’usage de signature de la CA et l’EKU `clientAuth` des feuilles client. Le dashboard conserve la validation stricte et la vérification du SAN.

## Démarrer le mode matériel durci

```bash
export LAB_BIND_IP=192.168.1.100  # remplacer par l’IP du Pi sur le réseau isolé
export DEVICE_SOURCE=hardware
export MQTT_CERT_DIR=./.local/hardware-pki
docker compose -f compose.yaml -f compose.hardened.yaml up -d --build
docker compose -f compose.yaml -f compose.hardened.yaml ps
docker compose -f compose.yaml -f compose.hardened.yaml logs --tail=50 broker dashboard
```

Depuis le poste opérateur, ouvrir le tunnel, remplacer l’hôte et l’utilisateur si besoin, et accéder à <http://127.0.0.1:8000/> avec le compte opérateur. Le volume Web conserve les historiques. Le volume des journaux sert à l’audit. Planifier sa rotation si le Pi reste actif après la démonstration.

```bash
ssh -N -L 127.0.0.1:8000:127.0.0.1:8000 pi@192.168.1.100
```

Le nom `mqtt.projet4.local` est un alias interne à Compose pour le dashboard et doit être couvert par le certificat. Le firmware pointe vers l’adresse configurée avec Eya et valide ce SAN ou celui de son IP. Flasher le firmware correspondant, observer l’établissement de connexion et attendre le premier relevé. Exécuter une commande légitime et comparer retour MQTT, moniteur série et état physique.

## Référence de TP et changement de mode

Arrêter le mode actif avec son fichier Compose, sans `-v` pour garder les volumes. Pour la référence, utiliser l’interface privée du TP et le firmware Phase 1. Répéter la même vérification fonctionnelle puis fermer immédiatement le port de référence en arrêtant le mode.

```bash
docker compose -f compose.yaml -f compose.hardened.yaml down
docker compose -f compose.yaml -f compose.vulnerable.yaml up -d --build
docker compose -f compose.yaml -f compose.vulnerable.yaml logs --tail=50 broker
docker compose -f compose.yaml -f compose.vulnerable.yaml down
```

| Symptôme | Cause et action |
| --- | --- |
| Le moteur est inaccessible | Vérifier `docker version` et que le backend Linux fonctionne |
| Mosquitto quitte au démarrage | Vérifier les montages, le nom des fichiers, les permissions et l’absence d’un conflit de port |
| Refus TLS | Vérifier l’heure, la chaîne, l’EKU, le SAN et la paire clé/certificat, en conservant la vérification TLS |
| Broker connecté, mesures absentes | Vérifier le moniteur série, le câblage, l’adresse ou entrées ACL, et le mode indiqué dans le Web |
| Commande expirée | Vérifier la disponibilité du nœud, l’abonnement au topic exact et le retour d’état QoS 0 |
