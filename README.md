# Catalog Service — 2.1.0

HAMROUDI Ayoub — DSBD/MSOA. Java17, Spring Boot4.1.2, Spring JDBC, PostgreSQL17, Kafka et Spring Security.
Le projet actif est `pom.xml`/`src/` à la racine ; `catalog-service/`, le frontend et LAB9 sont des archives préservées.

PostgreSQL est le seul moteur supporté. Aucun pilote, fallback ou initialiseur SQLite n'est inclus dans le runtime 2.1.0. Les bases historiques ne sont ni supprimées ni reconverties.

## Configuration

Configurer `CATALOG_DATABASE_URL=jdbc:postgresql://<hote>:5432/catalog_db?currentSchema=catalog`, `CATALOG_DATABASE_USER=catalog_app`, `CATALOG_DATABASE_PASSWORD` (ou fichier via l'entrypoint), `MSOA_JWT_SECRET=Base64(UTF8(cle-brute-Auth))`, `KAFKA_BOOTSTRAP_SERVERS`, `CATALOG_EVENTS_TOPIC`.
Java17 requis pour Maven ; wrapper fourni. Depuis la racine : `./mvnw.cmd spring-boot:run` sous Windows avec les variables requises. Sans schéma initialisé, ne pas attendre de seed automatique au démarrage.

Fournisseurs : activer `supplier-oauth` et fournir `CATALOG_OAUTH_INTROSPECTION_URI` HTTPS, `CATALOG_OAUTH_CLIENT_ID=catalog-resource-server`, `CATALOG_OAUTH_CLIENT_SECRET_FILE` (ou secret injecté), `CATALOG_OAUTH_CA_FILE`, `CATALOG_OAUTH_ALLOWED_CLIENTS=supplier-client`. Délai `CATALOG_OAUTH_TIMEOUT_MS=3000` (100..10000).
Le profil `postgresql` reste accepté pour compatibilité ; PostgreSQL est déjà le défaut unique. Le profil fournisseurs reste explicitement activé afin d'exiger sa configuration de confiance.

## API et sécurité

GET `/products` et `/products/{id}` publics. POST/PUT/DELETE `/products...` réservés aux JWT utilisateurs HS256 ADMIN. CUSTOMER/SUPPLIER ne deviennent jamais ADMIN.
POST `/supplier/products`, PUT `/supplier/products/{id}` : token opaque Auth, scope `products:write`, identité `client_id` authentifiée, contrôle de propriété en transaction. Aucun DELETE fournisseur. Aucun token dans les exemples.

Les anciens montages Keycloak/RS256 de LAB9 sont des preuves historiques, pas le mécanisme actif fournisseur. Le fournisseur est ici un client technique Auth, pas une identité utilisateur humaine ; les clients multiples nécessitent le provisioning du responsable Auth.

Voir [API](docs/API.md), [base](docs/DATABASE.md), [sécurité](docs/SECURITY.md), [tests](docs/TESTING.md), [Docker](docs/DOCKER.md), [intégration](docs/INTEGRATION.md) et [événements](docs/EVENTS.md).

Image historique2.0.0 conservée ; la disponibilité effective de2.1.0 et ses validations sont consignées dans la livraison CAT01. Les liens GitHub et Docker Hub existants restent inchangés.
