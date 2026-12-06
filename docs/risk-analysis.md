# Analyse des risques et limites du TP

Les actifs sont la fiabilité des mesures, la commande du relais, la disponibilité du broker, les historiques SQLite, les journaux et les clés privées. Les frontières sont la radio et le LAN entre l’ESP32 et Mosquitto, le broker entre les identités MQTT, l’API Web entre l’opérateur et Paho, et le stockage des clés entre l’autorité, le Pi et l’ESP32. Le tableau qualifie la probabilité et l’impact à l’échelle du TP. Les appréciations dépendent de l’isolement réel et du type de charge reliée à l’actionneur.

| Menace et actif | Référence : probabilité / impact | Mesure durcie | Risque résiduel |
| --- | --- | --- | --- |
| Lecture des mesures et commandes en transit | Élevée / moyenne sur réseau partagé | TLS et vérification d’identité du serveur | Adresses, tailles et temporalité visibles. Accès local aux terminaux ou journaux |
| Session sous une identité non établie | Élevée / élevée | mTLS et CA de confiance | Clé client volée ou certificat émis par erreur |
| Écriture ou lecture au-delà du rôle | Élevée / élevée | ACL exactes par CN et deux profils distincts | Le rôle ESP32 peut publier des données erronées dans ses propres topics |
| Commande obsolète ou état retenu | Moyenne / élevée | Commande non retenue, fenêtre de fraîcheur et attente bornée | QoS 0 peut perdre des messages. Le retour ne porte pas d’identifiant de commande ni d’état électrique indépendant |
| Indisponibilité du broker | Moyenne / élevée | Limites de connexions, taille et file d’attente, segmentation | Charge de handshake, stockage plein et coupures réseau restent possibles |
| Compromission d’un ESP32 | Faible à moyenne / élevée | Clés distinctes et droits minimaux | Accès physique à la flash, extraction de la clé, modification du firmware |
| Compromission du poste/pi ou de la CA | Faible / critique | Cloisonnement des fichiers, CA hors ligne et SSH | Un administrateur compromis ou une clé CA divulguée impose une réponse d’incident |
| Commande via interface Web | Moyenne / élevée si exposée | Boucle locale, secret opérateur, contrôle d’origine, tunnel SSH | Accès local compromis, secret partagé et service Web de démonstration |
| Publication involontaire de preuves ou journaux | Moyenne / moyenne | Exclusion Git, revue et partage privé | Des captures de référence contiennent le contenu MQTT et le contexte réseau |

## Cycle de vie des certificats

Eya conserve la clé de la CA hors ligne et documente le numéro de série, le CN, l’usage et la date d’expiration des certificats de feuille. Avant la campagne, vérifier les SAN et l’horloge. Pour renouveler, préparer les nouveaux certificats, vérifier la chaîne, installer les paires de façon coordonnée et redémarrer les services. Effectuer une recette avec la nouvelle chaîne puis retirer l’ancienne.

En cas de clé client compromise, isoler le poste ou le nœud, suspendre le rôle concerné et faire réémettre l’identité avec une nouvelle clé. Un certificat ancien peut encore être accepté sans révocation effective. Pour une exploitation prolongée, gérer une CRL Mosquitto et tester son rechargement. Si la CA est compromise, recréer une chaîne de confiance et réenrôler l’ensemble des nœuds. Le projet de TP utilise une CA distincte et jetable pour le développement.

## Exploitation et conservation

Conserver les journaux et captures bruts en local ou dans un répertoire privé d’équipe avec accès restreint. Pour le poster et le rapport, publier des extraits nécessaires avec dates de l’essai et masquage des détails du réseau. Supprimer ou archiver les volumes après la campagne selon les consignes de cours. Prévoir une rotation explicite des fichiers Mosquitto pour une utilisation plus longue. Le simulateur sert à la validation logicielle et ne mesure ni la consommation, ni la RAM, ni la latence de l’ESP32.
