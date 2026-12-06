# Validation de la sécurité

La suite exécute de vrais processus Mosquitto sur des ports temporaires en boucle locale. Elle utilise des certificats jetables, des clients Paho et de la télémétrie simulée. Les journaux issus des fixtures portent les identifiants du test. Pour la soutenance, annoncer « essai logiciel » lorsque la cible est simulée.

| ID | Propriété | Procédure et preuve attendue |
| --- | --- | --- |
| F1 | Chaîne de référence opérationnelle | Le simulateur et le tableau de bord établissent une session MQTT anonyme de référence. Mesures persistées, demandes ON/OFF et retours correspondants |
| F2 | Chaîne durcie opérationnelle | Même recette via les deux identités mTLS et la même interface. Capturer les états du dashboard et les connexions réelles du broker |
| S1 | Confidentialité du transport | Comparer le trafic des clients du projet entre les deux modes. Conserver le handshake TLS et les enregistrements Application Data avant de conclure sur le chiffrement |
| S2 | Authentification mutuelle | Le test de régression établit une session TLS de référence, vérifie le refus sans certificat et avec une CA de test étrangère. Un nom serveur incorrect provoque l’échec côté client |
| S3 | Autorisation d’écriture | Le test de non-régression vérifie que l’identité dashboard n’écrit pas de mesure. Le PUBACK MQTT 5, le journal Mosquitto et l’historique du tableau de bord donnent trois points d’observation |
| S4 | Autorisation de lecture | Les entrées ACL attribuent des lectures exactes aux deux rôles. Le test vérifie qu’un abonnement de régression du rôle dashboard reçoit le retour d’état autorisé et respecte la restriction de lecture sur la commande |
| S5 | Accès Web | Authentification opérateur, requête de commande de même origine, absence d’accès au fichier du secret à travers les routes du dashboard |

Pour exécuter la recette depuis la racine du dépôt, consulter la [commande d’intégration](test-results.md). Si l’opérateur collecte une preuve supplémentaire, noter heure UTC, mode, environnement, versions, identités et résultat exact. Associer le journal au cas testé et garder les captures sous le [dossier de preuves](../wireshark-captures/README.md).

## Interprétation

- Le niveau d’autorisation est déterminé par le broker pour chaque opération. Un PUBACK MQTT 3.1.1 ne donne pas le même détail qu’un PUBACK MQTT 5. La livraison réelle et le journal complètent les accusés. Une souscription acceptée peut être filtrée à la livraison. [MQTT 3.1.1 et MQTT 5.0](https://mqtt.org/mqtt-specification/)
- Un refus dans le handshake précède souvent le message MQTT CONNECT. Le journal peut identifier une adresse ou un client inconnu. Une erreur de vérification du nom apparaît côté client.
- Le trafic TLS rend le contenu applicatif opaque sur le lien capturé. Le port, la durée, la taille des enregistrements et certaines métadonnées restent observables. Une trace réseau seule ne prouve pas les droits ACL.
- Le journal de validation décrit les scénarios effectivement exécutés. La référence illustre l’absence de contrôles d’authentification et de droits par rôle à partir de sa configuration et de l’usage normal documenté.
