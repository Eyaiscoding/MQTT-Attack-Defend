# Pièces à remettre à Eya et à joindre au dossier

Les noms ci-dessous sont relatifs à `wireshark-captures/evidence/`. Ce répertoire est exclu de Git. Transférer les fichiers par le canal privé de l’équipe, avec le lien du dépôt et le commit utilisé pour les essais. Les captures WSL2 et les vidéos Windows illustrent des essais **logiciels avec un ESP32 simulé**.

## Fichiers exacts

| Fichiers | Usage |
| --- | --- |
| `01-reference-wsl.pcap`, `02-durci-wsl.pcap` | Paquets bruts à ouvrir dans Wireshark, trafic légitime du simulateur sur boucle locale |
| `01-reference-wsl.log`, `02-durci-wsl.log` | Journaux Mosquitto des deux sessions capturées |
| `01-reference-protocoles.png`, `02-durci-tls.png` | Figures de transport pour le rapport et le poster. Extraits rendus depuis TShark |
| `01-dashboard-reference.png`, `02-dashboard-durci.png` | Figures du tableau de bord Windows, mesures et retour du relais simulé |
| `01-dashboard-reference.webm`, `02-dashboard-durci.webm`, `03-comparaison-reseau.webm` | Séquences lues dans Edge, respectivement 7,64 s, 15,36 s et 15,40 s. Trois prises à monter et commenter dans la vidéo de trois minutes |
| `03-mosquitto-validation.log` | Recette Windows originale qui alimente la séquence `03-comparaison-reseau.webm` |
| `windows-acceptance/run-1.log`, `windows-acceptance/run-2.log`, `windows-acceptance/run-3.log` | Trois passages de la recette Windows étendue. À joindre aux résultats ACL, mTLS et dashboard actuels |
| `windows-acceptance/wsl-mosquitto-2.0.22.log` | Contrôle complémentaire de la suite étendue sur le Mosquitto 2.0 de WSL2 |
| `docker-acceptance/vulnerable-final.log`, `docker-acceptance/hardened-final.log` | Résultats finaux des deux piles Compose, dont télémétrie, contrôle, persistance après recréation et état des ports |
| `docker-acceptance/vulnerable-services-final.log`, `docker-acceptance/hardened-services-final.log` | Journaux des brokers, du tableau de bord et du simulateur de la recette Docker Desktop |
| `analyse-tshark.json`, `comparaison-reseau.html` | Décodage structuré et page de présentation des captures d’origine |

Les extraits montrent 26 trames MQTT décodées sur 54 en référence et 35 trames TLS sur 63 en mode durci. Les deux Server Hello de la trace durcie sélectionnent TLS 1.3. Le verdict ACL provient d’un essai broker séparé. [Inventaire réseau et procédure Wireshark](../wireshark-captures/README.md)

## À compléter avec le matériel

| Élément attendu | Usage dans le dossier |
| --- | --- |
| Photo réelle du DHT11, de l’ESP32, du Pi et de l’actionneur | Encadré matériel du poster et ouverture vidéo |
| Captures réseau des deux sessions sur le réseau du Pi, journaux Mosquitto et relevés série horodatés | Valider l’intégration physique dans les deux modes, ajouter les preuves au rapport |
| Temps de connexion/handshake et RAM avant/après TLS, avec séries brutes et unité | Graphiques du poster et section embarquée d’Eya |
| Énergie par message avec relevé de courant ou énergie, instrument et protocole de calcul | Comparatif matériel. Les CSV d’exemple exigent correction du préfixe et confirmation de leur provenance |
| Extrait montrant ON/OFF sur la LED ou le relais physique | Séquence matérielle de la vidéo |

Transmettre les résultats et les pièces de preuve seuls. Les clés privées, le fichier `certs.h`, les identifiants Wi-Fi, le secret opérateur et les bases locales restent avec leurs responsables. Les certificats du déploiement suivent le circuit privé décrit dans la [checklist matérielle](hardware-checklist.md).

Après insertion des mesures confirmées, fusionner les [sections IEEE](report-malak.md) avec celles d’Eya, vérifier la pagination, exporter le [poster](poster-layout.md), puis monter et narrer la [vidéo](demo-guide.md).
