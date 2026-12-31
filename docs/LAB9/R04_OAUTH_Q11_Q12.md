# R04 — OAuth2, Q11 et Q12
**PASS individuel fournisseurs.** Client Credentials choisi pour une application fournisseur automatisée. Pour un utilisateur humain : Authorization Code+PKCE, non implémenté car scénario machine retenu.

| Scénario | Client | Resource owner / ressources | Scopes minimaux et restrictions |
|---|---|---|---|
| Comptabilité | Application de l'expert-comptable | Entreprise / paiements et transactions | payments:read, transactions:read ; lecture seule, aucun remboursement ni modification |
| Stocks | Système automatisé tiers | Entreprise / stocksInventory | inventory:read, inventory:update ; seules quantités du périmètre autorisé, aucun prix |
| Fournisseurs | Application du fournisseur | Plateforme déléguant les droits / produits propres au fournisseur | catalog:products:create, catalog:products:update-own ; aucune suppression, aucun ADMIN, aucun produit tiers |

Keycloak26.8.4 réellement déployé avec realm lab9-catalog et durée300s ; clients confidentiels supplier-a/b/noscope. Secrets générés horsGit. Les seuls scopes permis sont configurés par le serveur ; supplier_id est un mapper constant administré par la plateforme pour chaque client. Ce claim ne provient jamais du corpsREST. Audience catalog-suppliers, issuer explicite. RealmJSON livré comme template sans vrais secrets, realm effectif privé.

Profil supplier-oauth facultatif, compatible avec PostgreSQL. Décodeur distinctRS256 avec JWKS configuré, issuer/audience/sub/exp, vérifications temporelles. Sélection par alg uniquement pour choisir le vérificateur ; chaque branche vérifie sa signature, aucune confiance accordée aux claims non vérifiés. HS256 conserve le contrat ADMIN ; RS256 n'accorde jamais ROLE_ADMIN, même avec role=ADMIN. Les autres algorithmes sont refusés.

Nouvelles routes : POST /supplier/products (scopecreate), PUT /supplier/products/{id} (scopeupdate-own). Aucun DELETE fournisseur. Les routes ADMIN et les six champs Product historiques ne changent pas. Table additionnelle catalog.supplier_product_ownership(product_id PK/FK ON DELETE CASCADE,supplier_id NOT NULL) et indexowner ; aucun propriétaire arbitraire attribué aux six produits historiques. MigrationSQL explicite non destructive, uniquement sur PostgreSQL LAB9 de recette. En activation collective, appliquer ce script avec le propriétaire du schéma avant le profil.

Création de produit et propriété dans la même transaction JDBC ; eventAFTER_COMMIT attend le commit externe. PUT verrouille d'abord le produit puis vérifie son propriétaire en backend avant de modifier. ADMIN peut toujours gérer les produits ; les six anciens produits sans propriétaire sont interdits aux fournisseurs. L'identifiant propriétaire n'est jamais modifiable par un fournisseur.

Tests réels : A/Bcréent201 ; A met à jour son produit200 ; tentatives croisées403 ; ancien produit403 ; scopeabsent403 ; DELETE et routesADMIN403 ; tokenmalformé/altéré401. Suppression des seuls fixtures parADMIN204 et cascade des associations. Token Keycloak authentique de durée1s refusé401 à exp+62,3s (tolérance60s). Durée du client restaurée explicitement300s après réauthentification de l'administrateur de labo. Douze nouveaux tests unitaires : domaines d'autorités, signatureRS256, issuer, audience, expiration, token non signé et mauvaise clé. Aucun secret/token dans les preuves.

Keycloak start-dev/H2 et endpointsOAuth en HTTP sur réseauDocker et portlocalhost : laboratoire seulement. L'échange Gateway→Catalog est mTLS ; il ne faut pas confondre cette protection avec le transport du serveurOAuth. Production : HTTPSKeycloak/JWKS, stockage durable, rotation, révocation et gouvernance d'identités nécessaires. Intégration Auth réelle et frontend fournisseur hors validation collective.
