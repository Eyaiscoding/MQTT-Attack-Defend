# Mosquitto durci

[`mosquitto.conf`](mosquitto.conf) ouvre le seul listener MQTT TLS 8883 (TLS 1.2 minimum) avec certificat client obligatoire. La CA et les certificats sont montés depuis l’environnement choisi. Mosquitto utilise le CN du certificat client comme nom d’utilisateur et charge [les ACL](acl.conf) attribuées à `esp32-node-01` et `dashboard-01`. Le journal du broker contient les événements de connexion ainsi que les refus TLS et de publication observables.

Pour les chemins des certificats, les permissions et la configuration matérielle, suivre [le déploiement Pi](../docs/deployment.md). Les décisions vérifiées et les limites de preuve sont dans [les résultats de test](../docs/test-results.md).
