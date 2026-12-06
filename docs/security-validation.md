# Validation de la sécurité

La suite exécute de vrais processus Mosquitto sur des ports temporaires en boucle locale. Elle utilise des certificats jetables, des clients Paho et de la télémétrie simulée. Les journaux issus des fixtures portent les identifiants du test. Pour la soutenance, annoncer « essai logiciel » lorsque la cible est simulée.

| ID | Propriété | Procédure et preuve attendue |
| --- | --- | --- |
| F1 | Chaîne de référence opérationnelle | Les deux clients normaux ouvrent une session anonyme. Mesures persistées et retours ON/OFF observés. Le fichier de configuration confirme l’absence d’ACL dans la référence |
| F2 | Chaîne durcie opérationnelle | La même recette nominale réussit via les deux CN mTLS. Les mesures et les retours continuent d’arriver après les refus |
| S1 | Confidentialité du transport | Comparer le trafic des clients du projet entre les deux modes. Conserver le handshake TLS et les enregistrements Application Data avant de conclure sur le chiffrement |
| S2 | Authentification mutuelle | Connexion de contrôle valide en TLS 1.2. Refus sans certificat et avec CA étrangère, corrélés au même pair TCP dans le journal. Un nom serveur incorrect échoue côté client |
| S3 | Autorisation d’écriture | Les deux rôles et les quatre topics sont vérifiés. Les quatre écritures hors rôle et les deux écritures sur un topic sans permission obtiennent `Not authorized` en MQTT 5 et un événement `Denied PUBLISH` |
| S4 | Autorisation de lecture | Les deux abonnements de contrôle à la branche du projet reçoivent uniquement les messages permis. Le dashboard reçoit la mesure, le statut et l’état du relais. L’identité ESP32 reçoit uniquement la commande |
| S5 | Effets des refus | La commande ON refusée ne parvient pas au simulateur. Son relais et l’état rapporté restent à OFF. La mesure refusée n’apparaît pas dans SQLite. Des mesures plus récentes et les commandes légitimes ON/OFF réussissent ensuite |
| S6 | Accès Web | Authentification opérateur et routes restreintes. Une origine étrangère avec authentification et en-tête de contrôle obtient HTTP 403 dans les deux modes, avec télémétrie active. Les demandes de même origine réussissent |
| S7 | Perte et reprise du nœud | Après la déconnexion du simulateur, la fraîcheur expire au seuil normal de 16 s alors que le broker reste connecté. Le contrôle retourne HTTP 409. La reconnexion rétablit les mesures et ON/OFF. La coupure du broker interrompt une demande en attente |

## Matrice MQTT vérifiée en mode durci

Pour chacun des quatre topics, la recette contrôle la lecture et l’écriture des deux rôles en observant les messages effectivement remis. Le PUBACK et les événements Mosquitto donnent une preuve supplémentaire pour les écritures refusées.

| Topic sous `iot/projet4/` | `esp32-node-01` | `dashboard-01` |
| --- | --- | --- |
| `capteurs/temperature` | Écriture autorisée, lecture interdite | Lecture autorisée, écriture interdite |
| `status` | Écriture autorisée, lecture interdite | Lecture autorisée, écriture interdite |
| `actionneurs/relais` | Lecture autorisée, écriture interdite | Écriture autorisée, lecture interdite |
| `actionneurs/relais/state` | Écriture autorisée, lecture interdite | Lecture autorisée, écriture interdite |

Pour exécuter la recette depuis la racine du dépôt, consulter la [commande d’intégration](test-results.md). Si l’opérateur collecte une preuve supplémentaire, noter heure UTC, mode, environnement, versions, identités et résultat exact. Associer le journal au cas testé et garder les captures sous le [dossier de preuves](../wireshark-captures/README.md).

## Interprétation

- Le niveau d’autorisation est déterminé par le broker pour chaque opération. Un PUBACK MQTT 3.1.1 ne donne pas le même détail qu’un PUBACK MQTT 5. La livraison réelle et le journal complètent les accusés. Une souscription acceptée peut être filtrée à la livraison. [MQTT 3.1.1 et MQTT 5.0](https://mqtt.org/mqtt-specification/)
- Un refus dans le handshake précède souvent MQTT CONNECT. Le test ouvre d’abord le socket vers le broker de test et identifie son port source. Seule une alerte TLS attendue ou une réinitialisation Windows `WinError 10054` peut être acceptée, avec le motif attendu dans les nouvelles lignes Mosquitto de cette connexion. Un délai, un autre échec réseau, une connexion réussie ou l’absence de la ligne correspondante fait échouer le test. La vérification du nom du serveur reste un contrôle client distinct.
- Le trafic TLS rend le contenu applicatif opaque sur le lien capturé. Le port, la durée, la taille des enregistrements et certaines métadonnées restent observables. Une trace réseau seule ne prouve pas les droits ACL.
- La comparaison avant/après s’appuie sur le même parcours nominal et les mêmes topics. Pour la référence, l’absence de contrôle par rôle est constatée dans la configuration et l’accès anonyme est observé. La matrice d’opérations interdites et les observations de refus concernent le broker durci jetable sur boucle locale.
