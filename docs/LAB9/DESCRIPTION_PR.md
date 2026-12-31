# LAB 9: Add Catalog autoscaling, mutual TLS and supplier OAuth authorization

Catalog adds isolated LAB9 HPA experiments and an opt-in supplier OAuth profile while preserving the existing REST product representation, HS256 ADMIN rules, JDBC transactions and Kafka event contract. Supplier creation/update routes bind products to a validated Keycloak identity in PostgreSQL and reject cross-owner writes and deletion.

Validation: HPA3→1 /3→5 /5→3→1,16 R01 tests and3Kafkaevents; final78distinct Maven tests passing after a targeted39-test security rerun (initial test-key setup error retained in evidence); real PostgreSQL/Kafka, Gateway→CatalogmTLS and KeycloakClientCredentials tests. Historical LAB7/LAB8 datasets and105Analytics fingerprints preserved.

Reserves:11load-client errors; twoJWTquestions remain collectivePARTIAL; Gatewayreturns500 for TLSclient errors in the isolated overlay; Authlogin/frontendcollective not validated; localKeycloakHTTP/devmode; Kafka best effort withoutOutbox. No partner code, main, merge/rebase, push or image publication. Main has four newerOrder commits; Catalog paths do not overlap. Schema migration is explicit and additive. DeliveryPDF is a local generated artefact.
