# Catalog Service — livraison 2.0.0

**État de publication :** code GitHub publié ; publication du tag Docker Hub final en attente du rétablissement de l’accès HTTPS au registre. Ne pas considérer le tag indiqué ci-dessous comme disponible avant vérification du digest distant.
Microservice personnel d'Ayoub HAMROUDI — MSOA, Master Big Data & Data Science.

**Le code final est à la racine de ce dépôt** : `src/`, `pom.xml`, `Dockerfile` et `docker/`. Les anciens dossiers `catalog-service/` et `MSOA-E-com-Demo/` sont conservés pour préserver les travaux et l'historique ; ils ne sont ni le contexte applicatif actuel ni intégrés dans l'image finale. Ne pas démarrer l'ancienne copie imbriquée.

Java17, Spring Boot4.1.2, MVC, Spring JDBC, PostgreSQL17 et compatibilitéSQLite, Kafka, JWT HS256. LAB9 ajoute des manifests Kubernetes/HPA et une intégration isolée mTLS/OAuth2 avec Keycloak et propriété fournisseur persistante. Le profil fournisseurs est facultatif ; ne pas assimiler ces montages de laboratoire à un déploiement collectif sécurisé complet.

## Image et construction

Image de livraison prévue : `hamroudi/catalog-service:2.0.0`. Le tag historique1.0.0 est préservé. Le Dockerfile à la racine réalise un build multi-stage Java17 et exécute sousUID10001. Il n'intègre ni base historique ni secrets. Les certificats et credentials sont fournis à l'exécution, jamais dans l'image.

Build reproductible : `docker build -t catalog-service:local .`.
Build Maven local : sélectionner JDK17 puis `mvn -U clean package` ou utiliser le wrapper. Les tests de sécurité demandent une clé de test éphémère standardBase64 de64octets dans les deux variables `MSOA_JWT_SECRET` et `CATALOG_SECURITY_TEST_SECRET`. Ne jamais réutiliser la clé de production pour les tests. Les tests PostgreSQL/Kafka sont opt-in, voir les documents de test conservés.

## Démarrage PostgreSQL

Chaque service possède sa base privée. Fournir une instance PostgreSQL17 avec base `catalog_db`, schéma `catalog`, rôle non-superutilisateur `catalog_app`. Les scripts `docker/postgresql/10-init-catalog.sh` et `20-catalog.sql` initialisent un **volume neuf** ; ils créent le rôle applicatif et les six produits pédagogiques. Ils lisent `/run/secrets/catalog_app_password` et nécessitent un administrateur uniquement pour le provisionnement. Ne jamais les rejouer pour écraser une base existante.

Pour le conteneur Catalog, fournir un fichier d'environnement local, non versionné :

```dotenv
SPRING_PROFILES_ACTIVE=postgresql
CATALOG_DATABASE_URL=jdbc:postgresql://postgres-host:5432/catalog_db?currentSchema=catalog
CATALOG_DATABASE_USER=catalog_app
CATALOG_DATABASE_PASSWORD_FILE=/run/secrets/catalog_app_password
MSOA_JWT_SECRET=<Base64-de-32-octets-aleatoires-minimum>
KAFKA_BOOTSTRAP_SERVERS=kafka-host:9092
CATALOG_EVENTS_TOPIC=catalog-events
```

Puis : `docker run -d --name catalog-service --env-file .env --mount type=bind,source=<fichier-secret-local>,target=/run/secrets/catalog_app_password,readonly -p 127.0.0.1:8082:8082 hamroudi/catalog-service:2.0.0`.

Remplacer les noms DNS selon votre réseauDocker. Kafka doit être joignable à son adresse **annoncée** et le topic doit exister ; un bootstrap accessible ne suffit pas si advertised.listeners est erroné. Aucun secret n'est fourni dans ce dépôt.

## API et profils

GET `/products` et `/products/{id}` sont publics. Recherche facultative : `search`, `category`, `minPrice`, `maxPrice`, `sort=name|price`, `direction=asc|desc`. POST, PUT etDELETE administratifs exigent un JWT valide avec rôleADMIN. Le JSONProduct conserve id/name/category/price/image/description.

SQLite reste le défaut historique du conteneur, avec initialisation de démonstration uniquement si le fichier est absent ; il faut un volume nommé monté sur `/app/data`. Pour la remise, PostgreSQL est le moteur principal : activer explicitement le profil ci-dessus.

Fournisseurs : appliquer la migration additive `kubernetes/lab9/final/supplier-ownership.sql` au schémaCatalog, puis activer `postgresql,supplier-oauth`. Fournir `CATALOG_OAUTH_ISSUER`, `CATALOG_OAUTH_JWKS_URI`, audience `catalog-suppliers`. Le flux machine est ClientCredentials. POST/PUT `/supplier/products` exigent les scopes dédiés ; le propriétaire vient d'un claim administré par Keycloak, pas du corpsREST. Les six produits historiques ne sont attribués à aucun fournisseur. Aucun DELETE fournisseur.

mTLS utilise les propriétésSSL standard Spring Boot : key/truststores montés en lecture seule, `SERVER_SSL_CLIENT_AUTH=need`, port adapté et chaîne/SAN valides. SiTLS est activé, **remplacer le healthcheck HTTP par un healthcheckHTTPS vérifiant la CA et présentant le certificatclient**, comme dans la recetteLAB9. Ne pas désactiver la validationTLS.

## Validation et limites

Source validée issue du commitcollectif `ec42a8e`, LAB9. Les78tests distincts sont réussis après une reprise ciblée du banc de sécurité ; les preuves et réserves sont dans [docs/LAB9](docs/LAB9/RAPPORT_VALIDATION_FINALE.md). Ils ne sont pas relancés pour cette publication sans changement applicatif.

HPA observé3→1,3→5,5→3→1 ; onze erreursclientmesurées. JWT/mTLS/OAuth ont été testés en intégration individuelle isolée. Auth réel, frontend et déploiementcollectif complet restent noncertifiés. Gateway500 sur refusTLS ; Keycloak de laboratoire HTTP/H2 ; Kafka best effort sansOutbox ; PostgreSQLmono-instance dans la recette. L'image ne contient pas de certificats de labo, clés ou configurationcollectiveprivée. Les anciens scripts d'audit souskubernetes sont conservés comme traces de leur contexte collectif, pas comme procédureuniverselle de réinitialisation.

Ni frontend, ni Auth, ni Kafka, ni PostgreSQL, ni Keycloak ne sont embarqués dans l'imageCatalog. Ces dépendances restent des services indépendants.
