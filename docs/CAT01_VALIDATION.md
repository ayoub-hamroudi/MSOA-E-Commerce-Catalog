# CAT01 — Catalog validation and deployment

Catalog2.1.0 — HAMROUDI Ayoub — 31 December2026. PostgreSQL-only persistence,
Auth opaque supplier token introspection over verified HTTPS, HS256 user JWT,
unchanged REST CRUD/search and Kafka v1 lifecycle contracts.

## Actual validation

- Java17 / Spring Boot4.1.2, Maven3.9.16: **85 tests**, failures0/errors0/skipped0,
  package BUILD SUCCESS. Runtime dependency tree inspected: no SQLite dependency.
- **32 Docker checks** using the built candidate, PostgreSQL17.12, existing
  Auth1.0.0 and Kafka4.4.0. Real Auth login yields ADMIN/CUSTOMER JWT; supplier
  opaque issuance and introspection use HTTPS with an isolated trusted CA.
  Six lifecycle events consumed exactly once in this recipe, keys/UUIDs/v1
  snapshots preserved. This observation does not establish exactly-once delivery.
- Checked inactive/revoked/expired opaque tokens; forbidden foreign resource
  scope; expired Auth-key JWT fixture; SUPPLIER user JWT cannot mutate ADMIN
  routes. Disallowed scope issuance400; Auth returns inactive for a foreign
  Resource Server scope and Catalog returns401. Active insufficient authority
  remains403. Owner update succeeds, other owner and historical unowned product
  fail; the second owner is a controlled database fixture, not a second Auth
  client invented outside the current provisioning contract.
- Real Catalog rejects an untrusted Auth certificate; Auth unavailable503,
  no write/no fallback; ordinary public reads continue. Persistence survives
  isolated PG restart. Six pedagogical products remain unchanged.
- **15 Kubernetes checks** on a separate kind cluster: Catalog namespace
  dsbd-catalog-analytics, Auth/Kafka/Gateway default, actual HTTPS introspection,
  real Auth JWT through Gateway, advertised Kafka hostname resolution, six
  unique lifecycle events, readiness and PG PVC after pod replacement.
- HPA min1/max6/ContainerResourceCPU70% created and target checked. No Metrics
  Server in the isolated cluster, so CPU metrics/scaling were NOT revalidated.
  Prior LAB9 load results are historical only.
- Image filesystem layers and JAR inspected: no SQLite filenames, CLI/JDBC/native
  library, embedded database or test credential values. The Ubuntu JRE base
  initially included libsqlite3: it is purged in a preparation stage and the
  clean filesystem is copied into a scratch final stage, excluding old layers.
- Gitleaks8.30.1 scans versionable files of both repositories with zero findings;
  private test resources/backups are excluded from Git and build context.

## Runtime and deployment

Use the existing individual GitHub repository and Docker Hub catalog-service
repository. 2.0.0 remains available;2.1.0 and latest publication are verified in
the delivery report, with source revision/JAR-SHA labels on the released image.
No Analytics or partner application source is modified/imported/rebuilt.

PostgreSQL: dedicated DB catalog_db/schema catalog/app rolecatalog_app. Initialize
new storage only; preserve IDs, NUMERIC precision, constraints and sequence state.
Apply supplier ownership DDL as catalog_app when missing; never reassign old
owner identities automatically. New owner strings are exact Auth client_id.

Auth configuration: HTTPS introspection URI, catalog-resource-server credentials
via a private file, trusted CA bundle, supplier-oauth profile, allowed client_ids
(currently supplier-client), products:write. No JWT→supplier or scope→ADMIN
fallback. No Keycloak provider configuration remains active.

JWT compatibility was verified using actual test Secrets and real Auth; this
does NOT prove equality of production secrets. Production DJANGO_SECRET_KEY raw
bytes must equal Base64Decode(Catalog MSOA_JWT_SECRET), checked without logging.
Production CA/SAN/credentials must be provisioned by the operators.

## Collective Kubernetes commands

Prepare catalog-db-secret (two private credentials), catalog-jwt-secret,
catalog-oauth-secret (keyclient-secret), and catalog-oauth-ca (keyca.crt) in
dsbd-catalog-analytics. Do not commit their content. The Auth certificate must
cover auth-oauth-service.default.svc.cluster.local. HTTPS verification stays on.

```text
kubectl apply -f kubernetes/catalog-final/namespace.yaml
# Provision the namespace-local secrets and public CA through your secure process.
kubectl apply -k kubernetes/catalog-final
# First verify default has no conflicting catalog-service Service:
kubectl -n default get service catalog-service
kubectl apply -k kubernetes/catalog-gateway-link
```

The Gateway code has a fixed hostname allowlist that rejects FQDNs. Its existing
configuration is preserved: catalog-service:8082 resolves through a new
ExternalName Service in default to the Catalog namespace. Catalog's own kafka
ExternalName resolves the short hostname advertised by the default Kafka broker.
No broker listener or Gateway source modification is required.

Validate existing endpoint/namespace/certificate assumptions before applying to
another cluster. Do not deploy the combined Analytics overlay for CAT01.
Both Catalog-only Kustomize overlays and Compose configurations are validated.
The test Gateway used current collective sources read-only on an existing
runtime image; it does not certify the packaging/publication of a partner image.

## Boundaries

The recipe does not certify a full collective production deployment, frontend,
partner event consumers, Saga or CQRS. No Analytics intervention. PostgreSQL
remains a single instance in these manifests. Kafka publication stays best effort
without Outbox; post-commit failures preserve historic HTTP results.
Historical LAB7/LAB9 namespaces, data and reports remain preserved. Test containers
and topics are isolated; no historical consumer offset/group is reset.

## Resolved findings

Initial tests exposed fixture profile/UTF-8 issues; runtime checks exposed the
Instant expiry conversion required by Spring and its default500 behavior for
introspection service failures. Both are fixed and regression-tested. The native
kind multi-platform importer lacked nonlocal manifests: amd64-only archives were
imported instead. The Gateway FQDN rejection was solved with DNS configuration,
not an expanded allowlist. These initial failures are retained in private logs;
the final reported campaigns are successful results only.
