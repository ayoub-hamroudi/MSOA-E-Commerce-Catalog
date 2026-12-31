# LAB9 — Validation finale Catalog

**Verdict global : PARTIAL au niveau collectif ; contribution Catalog livrable avec réserves.** Dix questions PASS, Q5 et Q6 PARTIAL. Le compte rendu ne prétend pas valider toute l'application e-commerce.

| Phase | Verdict | Résultat essentiel |
|---|---|---|
| R01 | PASS avec réserve | HPA réel : 3→1, 3→5, 5→3→1 ; onze erreurs mesurées |
| R02 | PASS Catalog / PARTIAL collectif | Huit contrôles HTTP JWT réussis ; Auth/Frontend collectifs non testés |
| R03 | PASS isolé | Vrai Gateway vers vrai Catalog en mTLS ; refus TLS sans certificat ou CA non approuvée |
| R04 | PASS individuel | Client Credentials Keycloak, scopes et propriété PostgreSQL vérifiés |
| R05 | PASS individuel | 78 tests distincts réussis après une reprise ciblée du banc de sécurité |
| R06 | Préparé, commit local autorisé | Sélection explicite Catalog ; aucun push, merge ou rebase |
| R07 | PDF compilé et rendu | LaTeX, figures mesurées, matrice, sources et livraison |

## Mesures et tests

HPA : request 200m, cible70%, bornes1–6. À180m, le calcul théorique depuis3 donne4 ; à194m/97%, la décision réelle donne5. Hausse observée en79,6s, retour en331,4s. La fenêtre normale expérimentale est60s ; la fenêtre finale est300s. Le générateur est arrêté.

Les compteurs conservés contiennent au moins238054 succès et11échecs, soit0,00462% des observations. La fenêtre affectée a un taux de0,15594%. Le client ne distingue pas échecHTTP et transport : cause précise indéterminée, corrélation avec la descente seulement. Pas de disponibilité parfaite revendiquée.

Maven : première campagne78tests,77succès et1erreur de préparation. La clé de test de48octets ne permettait pas de construire le négatifHS512. Seule SecurityConfigTest a été rejouée avec64octets :39/39 réussis, sans changement de production. Les dernières exécutions de toutes les suites totalisent78tests distincts,0échec,0erreur,0ignoré. Il ne s'agit pas d'une deuxième campagne complète. Les deux logs sont conservés. Le packaging applicatif est BUILD SUCCESS.

JWT : public200, absent/invalide/expiré401, USER403, ADMIN201/200/204. OAuth :14contrôles de droits/propriété et nettoyage, plus expiration d'un vrai token Keycloak de1s refusé àexp+62,3s. Durée du client restaurée explicitement à300s. Douze nouveaux tests unitaires vérifient les domaines d'autorité et signature/issuer/audience/expiration.

mTLS : vrai proxy Gateway→Catalog accepté avec certificat approuvé, TLS1.3 négocié. Sans certificat ou avec une autreCA, le transport est refusé. Le Gateway existant retourne500 sur ces alertes non interceptées : réserve conservée, aucun correctif partenaire. Mauvaise identité serveur rejetée.

Kafka :3/3événements R01, puis11/11événements dans la recette finale, UUID uniques et clés/snapshots vérifiés. Les11incluent3événements de la première tentative interrompue du bancJWT,3de la reprise et5fournisseurs/nettoyage. Aucun événement supplémentaire pour les refus. Tests réels PostgreSQL/Kafka, rollback et échecs du broker réussis. Publication best effort sans Outbox.

## Préservation et anomalies conservées

Les six produits initiaux sont identiques après nettoyage ; les associations fournisseurs temporaires sont supprimées par cascade. LAB7 : specs, SQLite logique et intégrité inchangés. LAB8 : PostgreSQL, séquence et offsets du topic historique inchangés. Les105empreintes Analytics sont identiques. Aucun fichier partenaire n'est modifié.

Le nouveau PostgreSQL Docker avait un scriptCRLF inexécutable : échec avant création du schéma, correction enLF et initialisation validée sans suppression du volume. La recette portable normalise désormais ces scripts. Pendant le test d'expiration, le tokenadmin de Keycloak a aussi expiré ; réauthentification et restauration explicite du TTL300 sont vérifiées. Ces erreurs de banc restent documentées.

Fetchmain réussi :65c4877, quatre commitsOrder plus récents préservés, pas de recouvrement des cheminsCatalog. Aucun merge, rebase ni push. Les secrets connus sont recherchés sans affichage dans les fichiers candidats ; runtime-data, clés privées et livraisons générées sont ignorés.

## Réserves restantes

Auth réel, frontend et validation collective non exécutés ; Gateway500 sur refusTLS ; onze erreursHPA ; PostgreSQL mono-instance/PVC local ; Keycloak en dev/H2/HTTPlocal ; CA courte durée sans politiqueSANcliente multi-services ; Kafka sans Outbox. Les montages HPA et sécurité sont distincts, sans prétendre constituer un déploiement collectif unique. Keycloak utilise près de sa limite mémoire512MiB à un relevé : réservé aux tests légers.
