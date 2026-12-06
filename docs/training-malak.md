# Fiche de révision — défendre la contribution

## Suivre un message

Un objet IoT échange des données via un réseau. Ici, l’ESP32 est le microcontrôleur avec Wi-Fi. Le DHT11 lui fournit une température et une humidité. La LED ou le relais est l’actionneur, commandé par le GPIO 2 sur le montage documenté.

MQTT utilise des producteurs et des abonnés. Le producteur remet une enveloppe à un broker comme Mosquitto. L’enveloppe porte une adresse appelée topic. Les abonnés à ce topic reçoivent le message si le broker les y autorise. L’ESP32 est producteur sur le topic capteur et abonné sur le topic commande. Le dashboard fait l’inverse pour ces deux topics.

Le dashboard a un client MQTT Paho côté serveur. Le navigateur appelle une API Web. Pour une mesure, le service valide `temp` et `hum`, ajoute l’heure UTC et écrit dans un fichier SQLite, puis le navigateur affiche les derniers points. Pour une demande ON, le serveur publie `ON` sur le topic relais. Le firmware met son GPIO à l’état demandé et publie son retour sur le topic `state`.

## Replacer chaque contrôle

En mode référence, le transport TCP expose les échanges MQTT sur le lien et Mosquitto accepte des sessions anonymes. TLS chiffre et protège l’intégrité du transport. La vérification du certificat et du SAN permet au client de reconnaître le serveur. En TLS mutuel, le broker vérifie aussi le certificat client et sa chaîne. Une CA signe les certificats. La présentation d’un certificat pendant le handshake est accompagnée d’une preuve de possession de la clé privée associée.

L’authentification répond à « quelle identité se connecte ? ». L’autorisation répond à « quelles opérations cette identité peut-elle effectuer ? ». L’ACL autorise par exemple `dashboard-01` à lire les mesures et à écrire des commandes. Les métadonnées de réseau, la compromission d’une clé, les droits d’un appareil déjà autorisé et le déni de service restent des risques.

Wireshark montre les types de paquets et l’établissement du canal. Il révèle que le trafic du projet passe dans des enregistrements TLS sur le lien capturé. Pour établir une décision ACL, observer aussi le journal Mosquitto et les messages reçus côté application. Les résultats logiciels valident des échanges et des contrôles. Les mesures de coût sur ESP32 demandent le vrai montage.

## Questions possibles

| Question | Réponse courte |
| --- | --- |
| Pourquoi Mosquitto ? | Broker MQTT léger, compatible avec l’ESP32 et capable de gérer TLS et les ACL sur un Pi |
| Pourquoi deux certificats clients ? | Un rôle par identité. La clé du dashboard permet ses propres opérations, indépendamment de la clé du capteur |
| Où le broker trouve-t-il le rôle ? | Dans le CN du certificat client vérifié. Le client ID MQTT reste un identifiant de session |
| Que vérifie le dashboard contre un faux serveur ? | Chaîne de confiance, date et correspondance entre nom/IP demandé et SAN, dans le contexte TLS de Python |
| Est-ce que 8883 prouve que TLS fonctionne ? | Le port est une convention. Vérifier le handshake, l’identité du serveur et la suite cryptographique négociée |
| Pourquoi la commande n’est-elle pas retained ? | Elle doit correspondre à une action en cours. En cas de reconnexion le nœud ne doit pas rejouer une ancienne demande |
| Pourquoi utiliser QoS 0 pour la commande ? | Éviter qu’une retransmission MQTT entre sessions relance une action ancienne. Le retour observé et le délai signalent ce qu’on a reçu |
| Comment distinguer retour et télécommande ? | La demande est stockée par le dashboard. Le firmware publie séparément son retour logique. L’état physique demande une observation du montage |
| Pourquoi les timestamps diffèrent-ils ? | Le firmware produit un temps depuis démarrage. Le dashboard horodate les réceptions en UTC pour les rapprocher du journal |
| Un SUBACK positif donne-t-il accès aux messages ? | La décision peut s’appliquer à chaque livraison. Regarder ce que le client reçoit et la politique du broker |
| En quoi le simulateur est-il utile ? | Vérifier la chaîne logicielle sans blocage matériel et avec une télémétrie identifiable |
| Que faire si une clé fuit ? | Isoler le titulaire, suspendre ses droits, révoquer ou retirer la confiance, émettre une nouvelle clé et refaire la recette |
