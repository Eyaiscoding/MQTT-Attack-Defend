# Captures avant et après durcissement

Les éléments bruts sont conservés dans `evidence/` et exclus de Git. Pour chaque essai, garder l’environnement, le mode, l’heure UTC, la version du broker et l’identifiant du cas dans une fiche privée. Utiliser le réseau de TP et les échanges légitimes du projet.

| Nom proposé | Contenu |
| --- | --- |
| `01-reference.pcapng` | Télémétrie et commande légitimes du mode référence |
| `02-durci.pcapng` | Nouvelle connexion du client légitime, handshake TLS et télémétrie |
| `01-reference-protocoles.png`, `02-durci-tls.png` | Extraits de la liste des paquets et détails pertinents |
| `03-mosquitto-validation.log` | Événements d’accès de la campagne correspondante |

## Collecte avec Wireshark

1. Sur Windows, choisir **Adapter for loopback traffic capture** fourni par Npcap si le client et le broker dialoguent sur la boucle locale. Le simulateur Compose échange sur le réseau interne des conteneurs. Pour une capture sur Windows, lancer la variante native qui place les échanges sur la boucle locale, ou lancer un client légitime du projet par le port publié. Sur Pi, choisir l’interface privée qui porte réellement les échanges ESP32, selon l’IP du Pi. [Guide Wireshark](https://www.wireshark.org/docs/wsug_html_chunked/ChCapCaptureInterfaces.html)
2. Démarrer la capture avant le client du projet. Utiliser le filtre de capture `tcp port 1883 or tcp port 8883` sur le labo isolé. Pour une capture matérielle, restreindre aussi à l’adresse du Pi. Redémarrer le client entre les deux modes pour voir le handshake.
3. En référence, appliquer le filtre d’affichage `mqtt && tcp.port == 1883` et relever les types CONNECT, PUBLISH et SUBSCRIBE visibles. En durci, appliquer `tls && tcp.port == 8883` et relever Client Hello, Server Hello et Application Data. Si Wireshark ne reconnaît pas le décodeur, utiliser **Decode As** pour associer le port au protocole.
4. Arrêter et enregistrer séparément les traces et les captures d’écran. Rapprocher les dates avec les événements Mosquitto obtenus lors de la même fenêtre. L’écoute TCP seule ne démontre pas mTLS ni l’ACL.

Si l’interface locale n’apparaît pas, vérifier l’installation de Wireshark/Npcap et l’autorisation de capture du compte. Pour un poste Linux autorisé, une capture locale peut aussi être enregistrée avec tcpdump puis ouverte dans Wireshark. Ne partager du flux de référence que les extraits nécessaires à l’évaluation.

## Inventaire

Captures du 6 décembre 2026 sur `lo` dans Ubuntu WSL2, avec Mosquitto 2.0.22, tcpdump et un ESP32 simulé. Le filtre de capture était limité à `127.0.0.1` et au port du mode actif. Décodage vérifié avec TShark 4.6.4.

| Fichier local | Observation |
| --- | --- |
| [01-reference-wsl.pcap](evidence/01-reference-wsl.pcap) | 54 trames, dont 26 décodées en MQTT. CONNECT, SUBSCRIBE, PUBLISH et les topics des échanges légitimes sont visibles |
| [02-durci-wsl.pcap](evidence/02-durci-wsl.pcap) | 63 trames, dont 35 TLS et zéro MQTT décodée. Deux Server Hello sélectionnent TLS 1.3, puis des enregistrements Application Data apparaissent |
| [01-reference-protocoles.png](evidence/01-reference-protocoles.png) et [02-durci-tls.png](evidence/02-durci-tls.png) | Extraits rendus à partir de la sortie TShark |
| [Comparaison réseau](evidence/comparaison-reseau.html) et [vidéo](evidence/03-comparaison-reseau.webm) | Présentation des trames décodées et de refus réels de la recette ACL séparée |
| [01-reference-wsl.log](evidence/01-reference-wsl.log) et [02-durci-wsl.log](evidence/02-durci-wsl.log) | Journaux des deux sessions capturées |
| [03-mosquitto-validation.log](evidence/03-mosquitto-validation.log) | Sortie de la suite de régression Windows, avec refus de certificats et de publication |

Ouvrir les fichiers `.pcap` dans Wireshark pour parcourir les paquets bruts. Les images et l’enregistrement réseau présentent le décodage TShark, dans un écran de synthèse. La collecte sur le montage ESP32 et Raspberry Pi et sa mise en page IEEE restent à faire. L’inventaire ajoute les trois journaux de la recette Windows étendue, dans `evidence/windows-acceptance/`. [Fichiers à remettre](../docs/evidence-inventory.md) · [Résultats vérifiés](../docs/test-results.md)
