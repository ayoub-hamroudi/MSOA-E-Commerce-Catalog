# Intégration Catalog 2.1.0

Catalog possède PostgreSQL et publie ProductCreated/ProductUpdated/ProductDeleted v1 après commit SQL. Le contrat événementiel, la clé aggregateId et les snapshots restent inchangés. Kafka reste best effort sans Outbox, sans garantie SQL/Kafka exactly-once. Aucun accès direct aux bases partenaires.

Auth JWT : même clé brute, injectée en Base64 dans Catalog. Auth fournisseur : token opaque products:write, introspection HTTPS authentifiée catalog-resource-server ; configuration et responsabilités dans SECURITY.md. Le client_id Auth est l'identité technique propriétaire, sans équivalence inventée avec un utilisateur.

Kubernetes : Catalog dans dsbd-catalog-analytics, Auth/Gateway/Kafka dans leurs namespaces effectivement choisis. Avec default : bootstrap kafka.default.svc.cluster.local:9092 et alias ExternalName local kafka pour résoudre le hostname annoncé ; Gateway conserve son adresse autorisée catalog-service:8082 ; un Service ExternalName Catalog dans default pointe vers catalog-service.dsbd-catalog-analytics.svc.cluster.local. Appliquer séparément kubernetes/catalog-gateway-link après vérification de l’absence de conflit de nom. Vérifier réellement métadonnées Kafka et DNS, pas seulement le bootstrap.

L'URL HTTPS Auth doit correspondre aux SAN du certificat ; CA et credentials doivent être montés dans le namespace Catalog. Aucun accès cross-namespace implicite à un Secret. Les manifests historiques LAB7/LAB9 ne sont pas remplacés.

Les validations CAT01 en environnement de test isolé ne prouvent pas l'égalité des secrets ou le bon déploiement du cluster collectif de production. Analytics et les autres contrats de microservices sont hors modification.
