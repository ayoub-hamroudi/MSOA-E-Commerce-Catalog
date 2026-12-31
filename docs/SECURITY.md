# Sécurité Catalog 2.1.0

Deux chaînes distinctes : `/supplier/**` utilise l'introspection opaque HTTPS (profil supplier-oauth) ; les autres routes utilisent le décodeur JWT HS256. Une autorité OAuth ne devient jamais ROLE_ADMIN.

JWT utilisateur : `MSOA_JWT_SECRET` est Base64 standard des octets UTF8 du DJANGO_SECRET_KEY Auth, longueur décodée >=32. HS256 obligatoire, exp obligatoire, dates contrôlées ; issuer/audience facultatifs et coordonnés avec Auth. Seul ADMIN textuel sans distinction de casse obtient ROLE_ADMIN. CUSTOMER et tout autre rôle restent refusés sur les mutations ADMIN. Un JWT SUPPLIER ne remplace pas un token machine. Le logout Auth ne révoque pas les JWT déjà émis.

OAuth : Auth émet les tokens client_credentials opaques pendant300s. Catalog authentifie `catalog-resource-server` par HTTP Basic sur POST HTTPS `/oauth/introspect/`, corps form token, sans redirection/cache/fallback. active doit être true, exp future, token_type Bearer et client_id approuvé. Scope `products:write` nécessaire. Aucun supplier_id issu du corps HTTP ; propriété stockée avec le client_id exact. Les anciens propriétaires restent inchangés. Un client partagé ne distingue pas plusieurs fournisseurs humains.

Tokens invalides/inactifs→401, scope/autorisation/propriété insuffisant→403. Vérification fournisseur indisponible (TLS, réseau, credentials RS, réponse inattendue)→503 sans écriture. Les GET et JWT ADMIN restent indépendants d'une panne Auth OAuth. Aucune nouvelle autorisation par défaut.

TLS : HTTPS obligatoire, CA et hostname vérifiés ; CA publique montée via CATALOG_OAUTH_CA_FILE, secret RS via fichier privé, timeout borné. Aucun trust-all, TLS désactivé, secret/JWT journalisé ou cache de tokens accepté. Les credentials fournisseurs, Resource Server et JWT sont distincts.

Les certificats/clés/secrets de production ne sont pas inclus. Les montages mTLS/LAB9 et les preuves Keycloak historiques sont conservés séparément et ne démontrent pas cette nouvelle intégration Auth. CORS utilisateur inchangé : localhost5173/5174.
