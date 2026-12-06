# Démonstration et préparation vidéo

## Répétition opérateur

1. Choisir le mode logiciel ou matériel. Fermer les services d’une démonstration précédente et préparer les commandes du [README](../README.md). Pour une présentation logicielle, préparer la PKI avant la prise. Préparer l’accès opérateur hors enregistrement.
2. Démarrer le mode vulnérable et son simulateur. Ouvrir <http://127.0.0.1:8000/>. Montrer le transport TCP, la source synthétique, la date du dernier relevé et les deux graphiques. Cliquer **Allumer**, attendre le retour, puis **Éteindre**. Montrer les connexions sous **Journal Mosquitto**.
3. Pour la preuve transport, démarrer la collecte et relancer le client du projet, selon le [guide Wireshark](../wireshark-captures/README.md). Montrer la trace de la session de référence.
4. Arrêter la référence, puis démarrer le mode durci. Montrer le mode mTLS et répéter le même essai fonctionnel. Associer la capture TLS au même échange légitime.
5. Présenter le verdict ACL avec les sorties réelles du [test d’intégration](test-results.md) et le refus de certificat dans les journaux de cette même exécution. Le journal affiché dans le Web correspond au broker actif. Les refus produits par la suite isolée sont consignés dans les résultats de test.
6. En fin de démo, mettre le relais à l’arrêt et fermer le mode actif. Pour un matériel physique, Eya confirme le moniteur série et l’état réel de la LED ou du relais. Arrêter le simulateur avant de connecter le vrai nœud.

```bash
docker compose -f compose.yaml -f compose.vulnerable.yaml --profile sim up -d --build
docker compose -f compose.yaml -f compose.vulnerable.yaml --profile sim down
docker compose -f compose.yaml -f compose.hardened.yaml --profile sim up -d --build
docker compose -f compose.yaml -f compose.hardened.yaml --profile sim logs --tail=40 broker
docker compose -f compose.yaml -f compose.hardened.yaml --profile sim down
```

Sur le poste sans moteur Docker, préparer le chemin `MOSQUITTO_EXE` selon le [README](../README.md), puis exécuter `py -m tools.run_lab vulnerable` et `py -m tools.run_lab hardened` séparément. Sur matériel, suivre la [procédure Pi](deployment.md) et ne pas activer le profil `sim`.

## Récupérer pendant une prise

| Symptôme | Action |
| --- | --- |
| Docker se fige ou manque du moteur Linux | Utiliser le lancement natif vérifié sur ce poste, ou l’environnement WSL préparé |
| Page indisponible | Vérifier le statut du dashboard, le port 8000, le fichier secret et le tunnel du Pi |
| Mesures en pause | Attendre le cycle de cinq secondes et vérifier le client, sa connexion et le bon mode |
| Mode durci sans connexion | Vérifier CA, CN, SAN, montages et permissions. Garder la validation TLS active |
| Retour absent | Vérifier dernier relevé, topic et événements. Un retour absent ne démontre pas une commande réussie |
| Trace indisponible | Utiliser l’extrait authentique préparé. Identifier clairement toute preuve encore à collecter |

## Vidéo de trois minutes

| Durée | Image proposée | Texte ou action |
| --- | --- | --- |
| 0:00–0:20 | Titre, montage photographié par Eya ou schéma | Eya présente le capteur et l’actionneur. Identifier l’environnement réel ou simulé |
| 0:20–0:52 | Tableau de bord en référence | Malak montre deux mesures, l’historique, une demande et le retour correspondant |
| 0:52–1:16 | Extrait Wireshark de référence | Montrer la conversation générée par les clients du projet, le port et les types MQTT |
| 1:16–1:50 | Passage au mode durci et journal | Malak montre la même recette en mTLS, annonce la vérification du serveur et les deux rôles |
| 1:50–2:24 | Trace TLS et résultat de régression | Détailler handshake, Application Data, refus de certificat et refus d’écriture corrélé au journal |
| 2:24–2:49 | Graphiques ESP32 et retour physique | Eya présente les seules mesures dont la provenance et la méthode sont confirmées |
| 2:49–3:00 | Écran de conclusion | Malak résume les résultats et deux limites, par exemple une clé volée et l’indisponibilité du réseau |

Pour les prises, enregistrer séparément navigateur, terminal et Wireshark. Préparer les onglets avec l’authentification déjà faite et cadrer pour exclure le dossier de certificats, les secrets et les adresses hors laboratoire. Afficher les mentions « ESP32 simulé » ou « ESP32 physique » sur les séquences correspondantes. Enregistrer à 1080p si disponible et vérifier la lisibilité des journaux à la taille finale.

Séquences déjà enregistrées, sans voix, avec un nœud simulé : [dashboard de référence](../wireshark-captures/evidence/01-dashboard-reference.webm), [dashboard durci](../wireshark-captures/evidence/02-dashboard-durci.webm) et [comparaison des captures TShark et des refus](../wireshark-captures/evidence/03-comparaison-reseau.webm).

## Texte de Malak

> « Le capteur publie la température et l’humidité sur un seul topic. Le tableau de bord s’abonne, date les relevés et les conserve dans SQLite. Pour le relais, la demande et le dernier retour MQTT sont affichés séparément. Cette prise utilise [un ESP32 simulé au niveau logiciel / le montage physique vérifié]. »

> « Sur la chaîne de référence, les clients du TP échangent en MQTT sur TCP. Dans la variante durcie, chacun vérifie son interlocuteur selon la CA du projet. Mosquitto utilise ensuite le nom du certificat client pour vérifier les permissions du topic. Le tableau de bord lit la télémétrie et écrit la commande. »

> « Sur la trace TLS, on observe l’établissement du canal et les enregistrements chiffrés. Pour l’autorisation, on regarde aussi le refus publié par le broker et l’historique, qui ne reçoit pas la mesure de test. Le chiffrement et les ACL n’éliminent pas les risques de panne, de compromission du capteur ou de vol d’une clé. »
