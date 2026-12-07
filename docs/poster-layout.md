# Poster académique — contenu et disposition

Format de travail proposé : A1 paysage. Bandeau de titre « Projet 4 — Attaque et défense d’une chaîne MQTT », SUP’COM / MIT, Eya et Malak. Placer le problème en une ligne sous le titre. « Comment protéger une chaîne capteur–broker–actionneur tout en conservant ses fonctions de mesure et de pilotage ? »

| Emplacement | Contenu prêt à mettre en page |
| --- | --- |
| Gauche, haut | **Chaîne de référence.** ESP32/DHT11 et LED ou relais ↔ Mosquitto, TCP 1883 ↔ dashboard. L’accès MQTT est anonyme. Agrandir le lien réseau dans le schéma |
| Gauche, bas | **Modèle de menace.** Lien Wi-Fi, identité MQTT, commande et télémétrie. Montrer les actifs à protéger et la frontière de confiance du broker |
| Centre, haut | **Chaîne durcie.** Remplacer le lien MQTT par un canal mTLS 8883 pour chaque client. Placer l’ACL dans Mosquitto et les identités CN au niveau des clients. Garder SQLite comme stockage local |
| Centre, bas | **Contrôles mesurables.** Même télémétrie et mêmes commandes dans les deux modes. Refus de certificat et refus de publication hors rôle dans la recette durcie, selon les observations attestées |
| Droite, haut | **Preuves avant/après.** Deux extraits de capture annotés, même taille et chacun légendé. Sous le panneau durci, placer une ligne du journal et le verdict de livraison |
| Droite, bas | **Coût embarqué et limites.** Photo réelle du montage et graphiques latence, RAM et énergie d’Eya à insérer si confirmés. Risques résiduels : métadonnées, disponibilité, compromission physique et révocation |

## Visuels à reprendre

```mermaid
flowchart TB
    A["Référence : réseau de TP"] --> B["ESP32 ↔ Mosquitto ↔ Dashboard"]
    B --> C["TCP 1883 · accès anonyme"]
    D["Durci : réseau de TP"] --> E["ESP32 ↔ Mosquitto + ACL ↔ Dashboard"]
    E --> F["TLS 8883 · CA commune · identités distinctes"]
```

Pour le schéma détaillé, reprendre les frontières de [l’architecture](architecture.md). Utiliser une couleur et des libellés distincts pour chaque transport. Laisser la légende « logiciel simulé » près de toute preuve issue des tests. Conserver un texte lisible à un mètre et une seule idée par encadré.

**Preuves prêtes pour la mise en page.** La trace de référence WSL2 compte 26 trames MQTT décodées sur 54. La trace durcie compte 35 trames TLS sur 63, zéro trame MQTT décodée et une négociation en TLS 1.3. La recette logicielle vérifie les droits des deux rôles et montre qu’une commande refusée ne change pas l’état du relais simulé. Présenter l’extrait du journal comme preuve d’autorisation issue d’un essai distinct. [Captures et extraits](../wireshark-captures/README.md)

**À intégrer avec Eya.** Photo du montage, figures ESP32 de latence, RAM et énergie avec données brutes, légende du réseau de TP et traces physiques. Vérifier que les mentions et valeurs correspondent à l’édition finale du rapport. [Inventaire et pièces matérielles attendues](evidence-inventory.md)
