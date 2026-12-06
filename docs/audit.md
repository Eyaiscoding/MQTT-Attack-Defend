# Audit du dépôt et état des exigences

État initial inspecté à partir de `2ca7b27`, sur `malak/broker-security`. Le dépôt contenait quatre commits et l’arbre de travail suivi était propre. `origin` pointe vers le dépôt d’équipe `Eyaiscoding/MQTT-Attack-Defend`. Les deux répertoires broker ne contenaient que des README. Le dépôt n’avait ni dashboard, ni simulateur, ni Compose, ni vérifications d’intégration, ni captures de paquets. Les firmwares et scripts PKI existaient. Aucun certificat, clé, enregistrement de test ou `certs.h` final n’a été trouvé dans les fichiers suivis ou le dossier PKI local.

## Points d’intégration

- Les quatre topics, équivalents entre les firmwares, détaillent la température, l’humidité, l’annonce et le relais dans le [contrat](mqtt-contract.md). Le nom historique du topic capteur mentionne uniquement la température. Le binaire PlatformIO de référence et le binaire TLS demandent les ports 1883 et 8883.
- Les ACL à l’état de brouillon utilisaient `ESP32_Node_01` et `Dashboard_01`. Les scripts déclarent les CN `esp32-node-01` et `dashboard-01`. La configuration installable prend les CN des scripts et utilise des correspondances exactes de topics.
- Selon les scripts, le serveur est prévu pour les SAN DNS `raspberrypi.local`, `mqtt.projet4.local`, `localhost` et les IP `192.168.1.100`, `127.0.0.1`. Durées prévues de dix ans pour la CA et d’un an pour les feuilles, selon la date réelle de génération. Les scripts génèrent des clés RSA au format PEM et des certificats à rôle serveur/client. Vérifier les SAN, dates et chaînes sur les fichiers de déploiement remis par Eya.
- La première génération locale a échoué à la vérification X.509 stricte de Python 3.13, car la CA n’annonçait pas son usage de signature. Les scripts d’Eya ont reçu une correction ciblée pour le `keyUsage` de la CA et les usages des feuilles. Les noms, SAN, durées et formats de fichiers sont conservés. Vérifier la PKI matérielle existante avant toute décision de réémission.
- Les lignes de `benchmarks/sample_data` commencent par `CSV,`, ce qui décale les champs par rapport à l’en-tête. Le script tente de convertir `msg_id` en entier et y lit alors le nom de la variante. Corriger l’export ou le préfixe avec Eya avant d’analyser les séries. Le CSV et les chiffres du [brouillon d’Eya](rapport_ieee_eya.md) nécessitent une confirmation de provenance. Le calcul d’énergie actuel utilise des paramètres de courant fixes. Confirmer le relevé instrumenté et la procédure de collecte avant de présenter une mesure d’énergie.
- Le firmware envoie l’état retained lors du démarrage et le retour relais lors d’une commande. Pas de signal de perte ni de corrélation de commande. Le dernier relevé et le journal servent à interpréter le fonctionnement.

## Livrables et niveau de preuve

| Exigence | État initial | État et preuve actuels |
| --- | --- | --- |
| Deux variantes maintenues dans Git | Partiellement implémenté | Implémenté et vérifié dans l’arbre de travail avec deux configurations exécutables. Voir [résultats](test-results.md) |
| Chaîne ESP32/DHT11 → Pi et commande physique | Implémenté mais non vérifié | Bloqué par disponibilité du matériel et intégration de la PKI finale |
| Mosquitto TCP 1883, journaux et stockage | Manquant | Implémenté et vérifié sur Windows et WSL |
| Dashboard live et historique | Manquant | Implémenté et vérifié par la suite et avec Edge |
| Mosquitto mTLS 8883, CA et ACL | Partiellement implémenté | Implémenté et vérifié sur PKI de développement. PKI matérielle à confirmer |
| Vérifier le maintien de la communication légitime | Manquant | Implémenté et vérifié dans les deux modes |
| Wireshark avant et après | Manquant | Vérifié sur le simulateur WSL2. Captures du montage physique à collecter. Voir l’[inventaire](../wireshark-captures/README.md) |
| Comparatif latence, RAM, énergie ESP32 | Partiellement implémenté | Bloqué par provenance des séries et campagne matérielle |
| Risques résiduels et recette | Manquant | [Analyse](risk-analysis.md) et [validation](security-validation.md) |
| Déploiement Pi et démo live | Partiellement implémenté | Procédure et guide disponibles, démo logicielle enregistrée. Pi bloqué par disponibilité du matériel |
| Rapport IEEE commun de 8–10 pages | Partiellement implémenté | Deux contributions disponibles, intégration et pagination à vérifier |
| Vidéo de trois minutes et poster | Manquant | Partiellement implémenté. Storyboard, maquette de contenu et trois séquences logicielles disponibles. Montage final et médias matériels à produire |

## Checklist priorisée

- [x] **P0, Windows natif.** Contrat, brokers, dashboard SQLite, simulateur et recette locale. Trois suites complètes ont réussi après stabilisation du refus TLS et extension de la matrice ACL et des tests dashboard. [Résultats Windows](test-results.md)
- [x] **P0, Docker.** Les deux piles Compose ont été lancées et testées sur le moteur Linux de Docker Desktop sous Windows. Montages mTLS, historique après recréation, retours ON/OFF, journaux et fermeture de 1883 en mode durci vérifiés. [Recette Compose](test-results.md)
- [ ] **P1, matériel.** Confirmer le Pi, l’ESP32, l’adresse et le SAN. Installer la PKI d’Eya, vérifier les deux firmwares, les mesures et le relais, puis collecter les preuves réseau et série. [Checklist de séance](hardware-checklist.md)
- [ ] **P1, rapport commun.** Confirmer les séries instrumentées d’Eya et corriger l’export des CSV avant citation. Intégrer les figures vérifiées et paginer dans le gabarit IEEE.
- [ ] **P2, remise.** Transférer les captures, clips et journaux exclus de Git. Insérer les éléments matériels, terminer le poster et monter la vidéo de trois minutes. [Inventaire exact](evidence-inventory.md)
