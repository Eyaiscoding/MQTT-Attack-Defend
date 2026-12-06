# Architecture de la plateforme

```mermaid
flowchart LR
    subgraph L["Équipement du TP"]
      D["ESP32 · DHT11 · LED/relais<br/>ou simulateur synthétique"]
    end
    subgraph P["Raspberry Pi ou poste de développement"]
      B["Mosquitto<br/>1883 TCP ou 8883 mTLS"]
      S["Service Python<br/>Paho MQTT · API HTTP"]
      Q[("SQLite<br/>historique de mesures")]
      J[("Journal Mosquitto<br/>lecture seule côté dashboard")]
    end
    U["Navigateur opérateur"]
    D <-->|"mesures, état, commandes"| B
    B <-->|"MQTT 3.1.1"| S
    B --> J --> S
    S <--> Q
    U <-->|"HTTP local ou tunnel SSH"| S
```

Deux transports empruntent le même circuit logique. La configuration de référence accepte des sessions anonymes sur TCP 1883. La configuration durcie offre un unique listener 8883. Mosquitto vérifie le certificat client, transforme son CN en identité ACL et contrôle les droits pour chaque topic. Le dashboard vérifie la CA et le nom du broker lors de son propre handshake. Le navigateur parle uniquement HTTP au service Python et l’accès distant prévu emprunte un tunnel SSH.

## Parcours d’une mesure

Le client embarqué publie un JSON combinant température et humidité sur `iot/projet4/capteurs/temperature`. Paho reçoit le message en arrière-plan. Le service vérifie le schéma minimal et les plages des mesures, ajoute l’heure UTC de réception puis stocke la ligne dans SQLite. Le navigateur interroge l’API pour afficher la dernière mesure et jusqu’à 120 points. Chaque mode et source déclarée utilise un fichier SQLite distinct.

## Parcours d’une commande

L’opérateur authentifié envoie un POST de même origine. Le serveur exige un abonnement MQTT actif et une mesure datant de moins de seize secondes. Il publie `ON` ou `OFF` en QoS 0 sans rétention et affiche la demande comme en attente. Un retour MQTT direct de même valeur dans les sept secondes devient « retour correspondant reçu ». Le logiciel indique les délais et déconnexions. Le contrat n’a pas d’identifiant de commande et l’ESP32 renvoie l’état logique de la broche. Un GPIO, une LED ou un contact de relais observé sur le montage apporte la confirmation physique.

## Journaux et données

Mosquitto écrit le journal avec secondes Unix. L’API lit les événements récents depuis ce fichier et les affiche en UTC. Les entrées d’accès ne contiennent pas de secret de l’application Web. Les logs détaillés peuvent toutefois contenir les adresses, sujets et identités MQTT. Le volume des logs, le volume SQLite, les clés et les paquets réseau suivent le [plan de conservation](risk-analysis.md).
