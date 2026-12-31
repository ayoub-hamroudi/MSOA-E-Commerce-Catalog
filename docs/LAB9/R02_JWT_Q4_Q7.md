# R02 — JWT, Q4 à Q7
**PASS individuel / PARTIAL collectif.** Sources : JwtConfig, SecurityConfig, ProductController ; contrat Auth users/views.py et authentication.py relu, aucune modification partenaire.

GET /products et /products/{id} restent publics ; POST /products, PUT/DELETE /products/{id} exigent ADMIN. Le PUT couvre aussi le prix. La chaîne Spring Security s'applique directement dans Catalog, sans faire confiance au Gateway. Bearer stateless ; CORS5173/5174 inchangé.

Auth émet HS256 : sub, role, iat, exp, durée3600s. Catalog conserve sa clé Base64>=32octets, signatureHS256, exp obligatoire, exp/nbf vérifiés avec tolérance standard60s. ADMIN chaîne insensible à la casse ; ni tableau, ni rôle absent n'accordent ADMIN. Issuer/audience hérités optionnels pour compatibilité avec Auth (aucun iss/aud émis dans ce contrat). En production, coordonner leur adoption avec Auth ; ne pas inventer un contrat déployé. Le laboratoire utilise des clés éphémères privées, jamais le secret collectif.

Huit vérifications HTTP réelles directement sur Catalog HTTPS : GET public200 ; POST sans token401, mauvaise signature401, expiré401, USER403 ; ADMIN création201, modification du prix200 et suppression204. Données de recette nettoyées. Preuve RESULTATS_SECURITE.json/jwt. Les39 tests SecurityConfigTest sont passés après correction de la clé du banc de test (64octets nécessaires pour construire un HS512 à rejeter). Le décodeur de production reste exclusivementHS256 pour ce domaine.

Q5 : implémentation Auth déjà présente, analysée ; aucun login Auth réel testé, service non actif. Q6 : Gateway réel isolé conserve Authorization selon son code ; aucune validation du Frontend ni de tous les partenaires. Q5 et Q6 restent PARTIAL au niveau de l'application collective ; aucune nouvelle modification Auth/Gateway/React n'est effectuée.
