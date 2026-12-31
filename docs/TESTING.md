# Tests PostgreSQL / Kafka / Auth

Toutes les connexions de tests BD utilisent PostgreSQL réel et une base isolée nommée `catalog_cat01`. Le helper crée un schema cat01_test_<uuid> pour chaque contexte. Ne pas diriger les tests vers catalog_db métier.

Variables : CATALOG_TEST_PG_URL=jdbc:postgresql://localhost:<port-test>/catalog_cat01, CATALOG_DATABASE_USER=catalog_app, CATALOG_DATABASE_PASSWORD injecté, MSOA_JWT_SECRET et CATALOG_SECURITY_TEST_SECRET identiques et éphémères. Fixer JAVA_HOME Java17. Le compte de test doit pouvoir créer ses propres schémas, sans superutilisateur.

Préparer explicitement c04_test_cat01/c05_test_cat01 dans cette base distincte puis exécuter :

```text
./mvnw.cmd -Dcatalog.postgres.test.url=jdbc:postgresql://localhost:<port-test>/catalog_cat01?currentSchema=c04_test_cat01 -Dcatalog.kafka.postgres.test.url=jdbc:postgresql://localhost:<port-test>/catalog_cat01?currentSchema=c05_test_cat01 -Dcatalog.kafka.integration.bootstrap=<broker-test> package
```

Les tests Kafka créent des topics uniques de recette ; aucun topic historique n'est réinitialisé. Sans paramètres opt-in les tests d'intégration correspondants sont ignorés : ne pas confondre une exécution partielle avec la recette complète.

CAT01 : 85 tests Maven réussis, zéro échec/erreur/ignoré dans la campagne complète. Les anciens tests transactionnels SQLite ont été portés vers PostgreSQL. Les 12 tests fournisseur JWT RS256/autorités ont été adaptés au nouveau contrat opaque (identité, expiration, inactivité, TLS obligatoire, scopes, absence d'ADMIN) ; ce n'est pas une suppression de la couverture métier. Cinq tests PostgreSQL supplémentaires vérifient création/update propriétaire, autre propriétaire refusé, produit historique non revendicable, rollback de propriété sans événement et cascade ADMIN.

La recette Auth réelle utilise son image existante et un PostgreSQL indépendant : login JWT, émission opaque, introspection HTTPS avec une CA de test approuvée, refus et propriété. Les mocks complètent cette preuve ; ils ne la remplacent pas. Les résultats de déploiement/publication sont consignés dans le rapport CAT01, distinct des campagnes LAB9 historiques.

Deux tests supplémentaires couvrent explicitement le traitement des échecs fournisseur : token inactif401 et vérification indisponible503 sans fuite de détails.
