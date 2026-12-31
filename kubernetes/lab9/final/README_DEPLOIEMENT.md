# Déploiement Catalog LAB9

Ces recettes sont réservées à un environnement de laboratoire. Depuis la racine du dépôt, sélectionner un JDK17 existant avec JAVA_HOME. Outils utilisés : Python3.11+, Docker, kubectl/kind pourR01, MavenWrapper, OpenSSL et keytool. Aucun chemin de compteWindows nécessaire. Les scripts Maven Windows emploient cmd/mvnw.cmd ; le code et les manifests restent portables, l'orchestrateur documenté est Windows.

## R01 acquis
Voir docs/lab9/R01/PROCEDURE_REPRODUCTIBLE.md et les manifests du dossier parent. Ne pas réexécuter prepare/deploy sur une installation existante. Namespace lab9-catalog-ayoub, PostgreSQL dédié, HPA1–6 CPU70% request200m. Aucun JWT/mTLS/OAuth prétendu actif dans l'imageLAB8 utilisée parR01.

## Build et intégration sécurité isolée
Depuis services/catalog-service : .\mvnw.cmd -o -DskipTests package. Sans cacheMaven, enlever -o pour une résolution normale. Le build a été réellement exécuté ; les tests sont exécutés séparément. Revenir à la racine.

Préparer un brokerKafka existant accessible depuis Docker, sans supprimer son historique. Les valeurs de recette sont LAB9_DOCKER_NETWORK=lab6-catalog-it-20131415_dsbd-network, LAB9_KAFKA_CONTAINER=lab6-catalog-it-20131415-kafka-1 et LAB9_KAFKA_BOOTSTRAP=kafka:9092. Adapter ces trois variables si les nomsdiffèrent. Imagesexistantes : catalog-service:lab8-postgresql (JRE17/entrypointinspecté), postgres:17-bookworm, quay.io/keycloak/keycloak:26.8.4 et mouadboulatar/dsbd-gateway:v2. Précharger explicitement les images manquantes avant la recette ; pas de latest.

python services/catalog-service/kubernetes/lab9/final/validate.py infra
python services/catalog-service/kubernetes/lab9/final/validate.py tests

La phaseinfra refuse un conteneurfinal déjàprésent et ne réinitialise jamais devolume. Elle génère les secrets/certificats/realm effectif dans runtime-data/lab9-final, normalise les scriptsPG enLF, crée levolume lab9_final_catalog_pgdata, les conteneurs lab9-final-postgres/lab9-keycloak/lab9-final-catalog et untopicKafka unique. Les six produits sont les seedsSQLhistoriques validés ; aucune basehistorique copiée/écrasée. Les routesproduits sont sur https://localhost:18443 et nécessitent lecertificatclient de labo, même pourGET. Keycloak estsur http://localhost:18090 et son issuer interne est http://lab9-keycloak:8080/realms/lab9-catalog. Ports limitésà127.0.0.1. LeGateway de test utilise18091, démarre successivement les3modescertificat, puischaqueinstance estarrêtée ; aucuneinstancecollective touchée.

L'activation supplier-oauth exige la migration additive supplier-ownership.sql et les trois propriétésissuer/JWKS/audience. Le profil reste désactivé par défaut. Ne jamais copier secrets/key/truststores dansGit. Le templateKeycloak contient des marqueurs, pas descredentials prêtsàutiliser. Les tokensfournisseurs proviennent réellement du tokenendpoint, pas d'un rôleReactfictif.

## Tests et arrêt
regression.py rejoue les tests avec schémas c04_test_r05_*/c05_test_r05_* privés dans le PostgreSQLLAB9R01 et un port-forwardlocal55449. Les seuls schémas/topicscréés par ces tests peuventêtre nettoyés ; aucune donnéehistorique. La clé éphémère du banc de test doit avoir64octets pour construire son négatifHS512 ; l'algorithmeADMINaccepté resteHS256. expiry_check.py ne doit être lancé que pour répéter le testd'expirationréelle, déjàprouvé.

Le chargement est arrêté depuisR01 ; STOP_LOAD.ps1 cible seulement les clientsLAB9. Pour libérer la mémoire de cette recette : docker stop lab9-final-catalog lab9-keycloak lab9-final-postgres. Ne jamais inclure des noms historiques dans cette commande et ne supprimer aucun volume. Ces services sont laissés actifs pour consultation, les Gatewayclients de test sontarrêtés.

Production/collectif : TLS et stockage durable Keycloak, gouvernance clients/secrets, ingressGateway etSAN/politiqueidentités à coordonner. Ce déploiement isolé n'active pas silencieusement la sécurité dans tous les PodsHPA ducluster. Ne pas présenter les deuxmontages comme un déploiementcollectif unique.


## Reprise depuis un clone neuf

La recette de sécurité infra/tests génère ses propres fichiers privés : aucun état privé historique n’est nécessaire pour démarrer cette recette. Si le snapshotR01 n’existe pas, il est explicitement marqué absent ; aucune préservation historique n’est alors prétendue sans comparaison. La campagne PostgreSQL/Kafka regression.py nécessite, elle, le PostgreSQLR01 et son mot de passe local créés par sa préparation, comme indiqué plus haut. Sans cette infrastructure, validate.py regression exécute les tests hors opt-in ; des suitesPG/Kafka sont alors ignorées et ce résultat ne remplace pas la campagne réelle livrée.

Les scripts d’audit R01 gardent volontairement les empreintes LAB8 utilisées lors de l’expérience. Après les extensions de sécurité, ne pas les relancer aveuglément : ces gardes de provenance refuseraient les nouvelles sources. Les manifests, scripts de charge et données sont conservés pour une reproduction coordonnée sur une installation neuve ; ne jamais réinitialiser les ressources historiques. La recette de sécurité reste indépendante du contexte Kubernetes et n’active pas le HPA sur Docker.
