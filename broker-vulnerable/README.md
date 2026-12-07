# Mosquitto de référence

[`mosquitto.conf`](mosquitto.conf) écoute sur le port TCP 1883 en MQTT anonyme. Ce mode est intentionnellement vulnérable et réservé au réseau isolé du TP. La configuration Docker publie le port sur la boucle locale par défaut. Les données applicatives sont conservées par le dashboard dans SQLite. Les journaux de connexions et déconnexions sont écrits dans la console et le fichier du broker.

Voir le [démarrage local](../README.md), le [contrat MQTT](../docs/mqtt-contract.md) et le [déploiement Pi](../docs/deployment.md).
