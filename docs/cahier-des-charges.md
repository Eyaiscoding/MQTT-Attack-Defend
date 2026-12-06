# Cahier des charges — contribution plateforme

## Objectif et périmètre

Assurer le suivi de la température et de l’humidité et le pilotage d’un actionneur dans deux configurations d’un même réseau IoT. Concevoir une variante locale pour Windows et un chemin de déploiement sur Raspberry Pi. La plateforme inclut le broker, le stockage du dashboard, le journal, l’intégration de la PKI et les procédures de validation. Eya pilote le firmware, le câblage, la PKI finale et la campagne de mesures matérielles.

## Critères de recette

| ID | Exigence | Observation attendue |
| --- | --- | --- |
| F1 | Afficher les deux mesures et leur évolution | Mesures fraîches, unités, historique après redémarrage |
| F2 | Commander le relais ou la LED | Demande et retour MQTT visibles, blocage lors de la perte de télémétrie |
| F3 | Montrer la source configurée | Le mode de laboratoire affiche explicitement « ESP32 simulé » |
| S1 | Limiter la référence au réseau du TP | Boucle locale par défaut, un mode actif, aucun accès invité au dashboard |
| S2 | Chiffrer et authentifier les sessions durcies | Listener 8883, chaîne et nom du serveur vérifiés, certificat client obligatoire |
| S3 | Restreindre les publications et lectures | ACL par rôle et topic, résultat corrélé entre accusé, journal et livraison |
| S4 | Afficher les événements réels de Mosquitto | Connexions, déconnexions et refus observables, dates UTC et filtre |
| T1 | Reproduire la vérification logicielle | Suite bornée, broker et données temporaires, observations vérifiables |
| T2 | Préparer l’intégration matérielle | IP/SAN, CA, identités, mode, câblage, mesure et retour série confirmés ensemble |
| L1 | Remettre les éléments académiques | Rapport commun IEEE, captures authentiques, comparatif matériel, vidéo de trois minutes et poster |

Le poste cible dispose d’environ 8 Go de RAM. Le logiciel repose sur Mosquitto, un service Python, SQLite et un simulateur optionnel. Le tableau de bord est local avec accès opérateur. Les essais logiciels et matériels sont identifiés dans chaque pièce de preuve.
