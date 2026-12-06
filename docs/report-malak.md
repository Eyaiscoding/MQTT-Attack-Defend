# Contribution IEEE — architecture, sécurité et validation de la plateforme

Malak · SUP’COM · Spécialisation MIT · Projet 4. Brouillon français pour intégration dans le manuscrit commun. Renuméroter sections, figures et tableaux à la fusion, puis vérifier la pagination dans le gabarit IEEE. Les sections embarquées et la campagne de performances sont traitées dans la contribution d’Eya.

## Résumé

Ce travail met en œuvre deux configurations d’une chaîne de télémétrie et de commande fondée sur MQTT. Dans la configuration de référence, les clients communiquent avec Mosquitto sur TCP et la session MQTT est anonyme. Dans la configuration durcie, le même contrat applicatif est conservé. Les sessions utilisent TLS avec présentation de certificats dans les deux sens, et Mosquitto associe chaque rôle à une liste de contrôle d’accès par topic. Un tableau de bord Python affiche les mesures, conserve leur historique dans SQLite et présente séparément la demande de commande et l’état signalé par le nœud. La procédure d’évaluation associe les événements du broker, le comportement des clients et l’observation des paquets. Une version logicielle du nœud permet d’isoler la vérification de la plateforme. Les caractéristiques de performances et l’observation physique du relais dépendent du montage.

**Mots-clés** — MQTT, IoT, Mosquitto, mTLS, X.509, contrôle d’accès, journalisation.

## I. Architecture et contrat de données

La plateforme répartit l’acquisition, le routage et la supervision entre trois composants. Le nœud ESP32 acquiert deux grandeurs auprès du DHT11, la température en degrés Celsius et l’humidité relative en pourcentage. Le broker Mosquitto route les messages MQTT. Le tableau de bord joue simultanément le rôle d’abonné aux données et de producteur de commandes. Depuis le navigateur, l’opérateur utilise une API HTTP locale. Le navigateur ne contient aucune clé MQTT. Le client MQTT est un processus côté serveur qui maintient une session indépendante de l’interface Web.

La Fig. 1 présente le chemin des données. L’ESP32 et le broker sont reliés par le réseau de TP. Le service Python, le stockage et la lecture du journal peuvent s’exécuter sur le même Raspberry Pi que Mosquitto ou sur le poste de développement. En mode conteneur, les communications entre services empruntent un réseau privé Compose. Le tableau de bord est publié sur la boucle locale, et l’administration distante prévue passe par un tunnel SSH. Le lien MQTT utilise, selon la variante, TCP sur 1883 ou TLS sur 8883. Les deux clients sont protégés en mode durci, y compris lorsque le second segment emprunte un réseau de conteneurs.

**Fig. 1 — Architecture fonctionnelle et frontières de confiance.** Insérer le schéma de [l’architecture de la plateforme](architecture.md). Identifier le lien MQTT radio/LAN, le routage Mosquitto et le chemin HTTP opérateur. Séparer graphiquement les clés de la CA, les identités des clients et les données de l’application.

Le contrat provient des firmwares existants. Le topic historique `iot/projet4/capteurs/temperature` porte les deux grandeurs sous forme d’un objet JSON avec les champs `temp` et `hum`, et le temps de fonctionnement `uptime`. L’ESP32 publie en QoS 0 à intervalles d’environ cinq secondes en fonctionnement normal. Le topic `iot/projet4/status` annonce la présence initiale du nœud. Le tableau de bord publie la commande sur `iot/projet4/actionneurs/relais`, tandis que le nœud publie le retour logique sur `iot/projet4/actionneurs/relais/state`. L’annonce et le retour sont retenus par Mosquitto pour les futurs abonnés. Les deux firmwares emploient MQTT 3.1.1 via PubSubClient. Les structures JSON et les noms d’origine préservent l’interopérabilité.

## II. Du broker de référence à la supervision persistante

La variante de référence ouvre le port 1883, accepte les sessions anonymes et ne charge pas de politique par rôle. Cette configuration sert à montrer le fonctionnement nominal du protocole dans un environnement limité à la boucle locale ou au réseau de TP isolé. Sur le lien, les trames MQTT ne bénéficient pas d’une protection cryptographique. Le broker ne dispose pas d’une identité authentifiée permettant d’appliquer les droits d’un rôle particulier. Du point de vue de l’intégrité, cette configuration fait donc reposer la confiance dans les mesures et les commandes sur le périmètre réseau.

Le dashboard s’abonne à trois topics exacts et distingue les horodatages d’acquisition des informations disponibles. La présence du champ `uptime` n’implique pas une date absolue. Le service produit donc une date UTC à la réception et la stocke avec les deux valeurs. Le parseur exclut les données mal formées, non numériques, non finies ou au-delà des plages de validation. SQLite enregistre ensuite une ligne par message valide. L’historique a été relu après arrêt des services sur le poste natif et après recréation des conteneurs sur Docker Desktop dans les deux modes. Les fichiers sont distincts par mode et source configurée. L’interface affiche les derniers 120 points, la température, l’humidité et l’âge du dernier relevé. [Recette Compose](test-results.md)

Pour le pilotage, l’interface affiche une commande demandée distincte du dernier état rapporté. La publication appartient au serveur authentifié et requiert une session MQTT opérationnelle et une mesure reçue depuis moins de seize secondes. La demande envoyée en QoS 0 et sans rétention évite la répétition automatique lors d’une reconnexion. Le dashboard attend un retour de même valeur pendant sept secondes et signale une interruption ou un délai dépassé le cas échéant. Un message retenu au moment d’une souscription indique un état antérieur, attesté par le broker au moment de la livraison. Un retour direct de même valeur signale une concordance observable. La présence d’un identifiant de commande et d’un capteur de retour électrique permettrait une confirmation causale et physique plus forte.

## III. Durcissement du broker

La variante durcie n’ouvre qu’un listener MQTT, sur 8883, avec TLS 1.2 comme minimum. Le broker charge la CA et sa propre paire certificat/clé. Il exige une authentification client X.509 et extrait le CN comme identité d’autorisation. Un client disposant d’une CA valide vérifie la chaîne du broker et le nom ou l’adresse du point de connexion. La compatibilité avec le SAN doit être vérifiée lors de la configuration du Pi, en particulier lorsque le LAN change. Cette vérification importe aussi sur le second lien, car le client Python contacte Mosquitto par l’alias interne `mqtt.projet4.local` en conteneur.

La PKI finale et les identités sont définies par la contribution d’Eya. Le processus de développement crée une CA distincte avec le mécanisme de génération existant. Les certificats et clés de feuille sont transmis à chaque service selon son rôle. Le fichier privé de la CA est conservé par son responsable pour la chaîne finale. Dans le banc logiciel, la clé jetable de CA reste dans l’espace temporaire de génération et seuls les éléments nécessaires au test sont conservés. Les montages Compose sont en lecture seule. Les clés restent dans les processus qui les utilisent.

**Tableau I — Droits MQTT par identité authentifiée.**

| Sujet sous `iot/projet4/` | `esp32-node-01` | `dashboard-01` |
| --- | --- | --- |
| `capteurs/temperature` | Publication | Lecture |
| `status` | Publication | Lecture |
| `actionneurs/relais` | Lecture | Publication |
| `actionneurs/relais/state` | Publication | Lecture |

La liste de contrôle d’accès emploie les CN définis par la PKI et des noms de topics complets, afin d’éviter qu’un nouveau sous-topic hérite implicitement d’un droit. Le mot de passe Web authentifie l’opérateur auprès du dashboard. Le certificat client authentifie le processus dashboard auprès du broker. Mosquitto applique ensuite la politique de la Table I aux opérations MQTT. Cela sépare le plan d’accès à l’interface, le transport MQTT et l’autorisation des opérations.

## IV. Journalisation et protocole expérimental

Mosquitto écrit de vrais événements vers sa console et son fichier. Le dashboard lit une fenêtre récente du journal et filtre les connexions, les déconnexions et les refus. L’application convertit les secondes Unix du broker en UTC. Pour le mode durci, le niveau de journalisation inclut les refus de publication. Les obstacles TLS peuvent apparaître avant qu’un identifiant MQTT n’existe. Une adresse et un motif TLS peuvent suffire à localiser la cause dans le banc d’essai.

La démarche de validation vérifie d’abord la disponibilité du parcours légitime dans les deux modes. Sur un hôte de développement, une instance jetable Mosquitto et une base temporaire sont démarrées pour chaque variante. Le test fait circuler les mesures du simulateur, utilise la commande Web authentifiée, observe un retour ON puis OFF et rouvre la base de données. Une seconde séquence vérifie l’établissement d’une session TLS avec un certificat approuvé, puis l’absence d’accès sans certificat, le rejet d’un certificat sous une autre CA et la vérification du nom du serveur. Les tests du mode durci utilisent les mêmes ACL et options d’authentification que le déploiement Compose. Les chemins et ports temporaires isolent les tests.

Pour l’autorisation, le banc vérifie les lectures et écritures de chaque rôle sur les quatre topics. Les clients MQTT 5 recueillent le motif du PUBACK, et le journal indique les refus d’écriture. La vérification des livraisons complète ces observations, y compris après une souscription plus large. Un cas distinct contrôle que la commande refusée ne parvient pas au simulateur, que son état reste à OFF et que la mesure synthétique sentinelle reste absente de SQLite. La suite vérifie ensuite l’arrivée d’une nouvelle mesure et les commandes légitimes ON/OFF. La comparaison utilise le parcours nominal dans les deux modes, la configuration des permissions en référence et les contrôles de refus en mode durci.

## V. Résultats avant et après durcissement

Le journal de vérification donne la version du broker, les commandes et les passages exécutés. La suite étendue a réussi trois fois sur Windows, avec douze tests à chaque passage. Les deux rôles ont reçu les messages des seuls topics autorisés. Les publications hors rôle ont reçu `Not authorized` et ont été journalisées par Mosquitto. Le relais simulé est resté à OFF pendant les refus et la mesure sentinelle est restée absente de l’historique. Après une perte du simulateur, le contrôle a été bloqué à l’expiration de la fraîcheur et a repris après reconnexion. La coupure du broker a interrompu la commande en attente. [Journal de vérification](test-results.md)

**Tableau II — Observations à intégrer à la version mise en page.**

| Contrôle | Référence | Durci |
| --- | --- | --- |
| Parcours nominal | Session anonyme et transport MQTT/TCP | Session avec chacune des identités autorisées et transport TLS |
| Fonctionnement de bout en bout | Mesures, historique, commandes et retours selon le banc de test | Même parcours nominal après durcissement |
| Identité | Mode anonyme configuré et observé lors du parcours nominal | Certificat absent ou CA étrangère rejetés selon la recette, vérification du nom côté client |
| Contrôle par rôle | Absence de contrôle par rôle issue de la configuration | Matrice de lecture/écriture observée, motif MQTT 5, refus Mosquitto et vérification de la livraison |
| Observation réseau | Fig. 2, trames MQTT de la conversation légitime | Fig. 3, handshake et Application Data |

**Fig. 2 — Trace de référence.** Sur la boucle locale WSL2, TShark a identifié 26 trames MQTT sur 54 trames capturées le 6 décembre 2026. Les échanges légitimes CONNECT, SUBSCRIBE et PUBLISH sont lisibles sur le port 1883. Insérer l’[extrait authentique](../wireshark-captures/evidence/01-reference-protocoles.png) dans le manuscrit.

**Fig. 3 — Trace durcie.** La même procédure a capturé 63 trames, dont 35 décodées en TLS et aucune en MQTT. Les deux Server Hello du port 8883 ont sélectionné TLS 1.3. Les enregistrements Application Data sont visibles sur le lien. Insérer l’[extrait authentique](../wireshark-captures/evidence/02-durci-tls.png). Le journal et l’état applicatif établissent la décision d’accès pour le cas de régression séparé.

**Éléments du montage à joindre.** Associer des traces séparées au Raspberry Pi et à l’ESP32 physique, une vue de l’actionneur et les logs série horodatés. Eya rapporte ses séries instrumentées de latence de connexion/handshake, de RAM et d’énergie avec unités, protocole et conditions avant/après. Les preuves issues du simulateur restent étiquetées « essai logiciel ». [Inventaire et éléments matériels attendus](evidence-inventory.md)

## VI. Risques résiduels et améliorations

La sécurité du lien MQTT dépend de la confidentialité des clés et de la gouvernance de la CA. Une clé de feuille compromise permet l’usage de son rôle jusqu’à révocation ou retrait de confiance. Une compromission de CA exige le réenrôlement des équipements et un remplacement coordonné de la chaîne. La première amélioration d’exploitation consiste à tenir un registre des certificats et à exercer une procédure de rotation et de révocation. L’exposition des métadonnées de trafic, les défauts matériels, les coupures réseau et la saturation du broker demeurent. Des limites de connexions et de taille de message réduisent certains coûts côté broker, mais une mesure de charge prolongée serait nécessaire pour caractériser la disponibilité.

Le niveau de protection de la commande dépend aussi de l’actionneur et de l’état du terminal. Un ESP32 dont le firmware ou la clé est compromis peut toujours publier dans les topics attribués à son rôle. La vérification embarquée pourrait inclure le démarrage sécurisé et la protection de la clé dans la mémoire. À l’échelle applicative, un identifiant de demande, un temps et une confirmation de position physique permettraient d’associer explicitement commande et résultat. La rétention des journaux et leurs droits d’accès doivent être ajustés à la durée de déploiement. Le passage d’un réseau de TP à une exploitation permanente demanderait une traçabilité des opérateurs et une supervision de disponibilité.

L’expérience compare ainsi deux architectures à contrat constant. Les preuves logicielles établissent les propriétés observées du broker et du tableau de bord avec des clients simulés. La mise en œuvre sur Raspberry Pi, l’effet physique du relais et le coût sur l’ESP32 relèvent de la recette matérielle de l’équipe.

## Références à conserver pour la fusion

[1] OASIS, *MQTT Version 3.1.1* et *MQTT Version 5.0*. [Spécifications MQTT](https://mqtt.org/mqtt-specification/)

[2] Eclipse Mosquitto, *mosquitto.conf(5)*. [Configuration et ACL du broker](https://mosquitto.org/man/mosquitto-conf-5.html)

[3] Eclipse Paho, *MQTT Python Client Documentation*. [API client Paho](https://eclipse.dev/paho/files/paho.mqtt.python/html/)

[4] Wireshark Foundation, *Wireshark User’s Guide*. [Interfaces de capture](https://www.wireshark.org/docs/wsug_html_chunked/ChCapCaptureInterfaces.html)
