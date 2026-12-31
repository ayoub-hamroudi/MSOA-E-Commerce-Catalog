# Image Catalog PostgreSQL

Deux builds possibles : Dockerfile racine multistage Java17/Maven puis JRE ; ou réutilisation du JAR déjà validé via `scripts/build-release.ps1` et `docker/Dockerfile.release`. Le second évite de réexécuter Maven. Le contexte de release ne contient que JAR, entrypoint et Dockerfile.

Le runtime ne contient aucun pilote, outil, schéma, base ou initialiseur SQLite. Il ne contient pas de dump PostgreSQL. L'entrypoint accepte seulement jdbc:postgresql:// et peut charger CATALOG_DATABASE_PASSWORD_FILE. Le schéma est provisionné séparément ; aucun seed automatique d'une base existante.

Processus non root10001, port8082 ; healthcheck curl GET/products. Persistance dans PostgreSQL externe uniquement. TLS/Auth : monter CA publique et secret RS en lecture seule ; aucun secret incorporé au build. Les labels OCI source/revision/version et le SHA256 du JAR permettent de relier l'image au commit livré.

Après recette, publier2.1.0 puis alias latest vers le même artefact ; conserver2.0.0. Les digests et vérifications effectives doivent venir du rapport de livraison, pas d'une hypothèse. Les Dockerfiles sous kubernetes/lab9 sont historiques, exclus du contexte courant.
