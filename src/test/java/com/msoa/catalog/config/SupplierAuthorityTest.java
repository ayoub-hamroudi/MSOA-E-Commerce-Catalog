package com.msoa.catalog.config;
import org.junit.jupiter.api.Test;
import org.springframework.security.oauth2.jwt.Jwt;
import java.util.List;
import static org.junit.jupiter.api.Assertions.*;
class SupplierAuthorityTest {
 private List<String> authorities(String alg,String owner,String scope) {
  var b=Jwt.withTokenValue("converter-only").header("alg",alg).subject("test").claim("role","ADMIN");
  if(owner!=null)b.claim("supplier_id",owner);
  if(scope!=null)b.claim("scope",scope);
  return new SecurityConfig().jwtAuthenticationConverter("role").convert(b.build()).getAuthorities()
   .stream().map(a->a.getAuthority()).filter(a->!a.equals("FACTOR_BEARER")).toList();
 }
 @Test void oauthRoleNeverGrantsAdmin() { assertEquals(List.of("SCOPE_catalog:products:create"),authorities("RS256","a","catalog:products:create admin")); }
 @Test void missingOwnerGrantsNothing() { assertTrue(authorities("RS256",null,"catalog:products:create").isEmpty()); }
 @Test void blankOwnerGrantsNothing() { assertTrue(authorities("RS256"," ","catalog:products:create").isEmpty()); }
 @Test void unknownScopesGrantNothing() { assertTrue(authorities("RS256","a","ADMIN delete").isEmpty()); }
 @Test void legacyAdminStaysAdminOnly() { assertEquals(List.of("ROLE_ADMIN"),authorities("HS256","a","catalog:products:create")); }
 @Test void unsupportedAlgorithmGrantsNothing() { assertTrue(authorities("none","a","catalog:products:create").isEmpty()); }
}
