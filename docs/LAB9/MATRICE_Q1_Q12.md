# Matrice finale Q1–Q12

DixPASS, deuxPARTIAL : validation individuelle, non certification du collectif.

| Question | Exigence | Implémentation / test effectué | Preuve sous docs/lab9 | Verdict | Réserve |
|---|---|---|---|---|---|
| Q1 | HPA/VPA, calculs1et4 | Formule et comparaison194m | R01/REPONSES_Q1_Q3.md | PASS | Théorie départ3 ; mesures distinctes |
| Q2 | Manifests et chargeHTTP | 3→1,3→5,5→3→1 | R01/CSV et journal | PASS | 11 erreurs ; fenêtre60s expérimentale |
| Q3 | Observation et interprétation | MetricsServer/HPA/CSV/graphiques | R01/COMPARAISON_THEORIE_EXPERIENCE.md | PASS | ChauffeJVM, métriques décalées |
| Q4 | Politique, claims et validationlocale | 8 vérificationsHTTP directes | FINAL/RESULTATS_SECURITE.json | PASS | issuer/audiencelegacy optionnels |
| Q5 | JWT émis après loginAuth | ContratAuth relu, pas de loginréel | FINAL/R02_JWT_Q4_Q7.md | PARTIAL | Auth collectif non actif/testé |
| Q6 | Frontend/Gateway/tousservices | ValidationCatalog et proxyisolé ; collectif non certifié | FINAL/R02_JWT_Q4_Q7.md | PARTIAL | Frontend et partenaires horsrecette |
| Q7 | 401/403/succès | JWT absent/invalide/expiré/USER/ADMIN | FINAL/RESULTATS_SECURITE.json | PASS | Portée individuelleCatalog |
| Q8 | Liens et certificats | Gateway→Catalog, CA/SAN/EKU vérifiés | FINAL/R03_MTLS_Q8_Q10.md | PASS | Identités collectives à coordonner |
| Q9 | mTLS entre2services | VraiGatewayproxy→vraiCatalog HTTPS | FINAL/PREUVES_EXECUTION.json | PASS | Overlayisolé ; pas de déploiementcollectif |
| Q10 | Client accepté/refusés | 200 approuvé, refusTLS absent/nonapprouvé | FINAL/RESULTATS_SECURITE.json | PASS | Gateway500 sur les alertesTLS |
| Q11 | TroisscénariosOAuth | Rôles/ressources/scopes et restrictions | FINAL/R04_OAUTH_Q11_Q12.md | PASS | Comptabilité/Stocks théoriques |
| Q12 | Fluxfournisseurs et propriété | ClientCredentialsKeycloak + SQL + testsréels | FINAL/RESULTATS_SECURITE.json | PASS | HTTPKeycloaklocal ; pas de production |
