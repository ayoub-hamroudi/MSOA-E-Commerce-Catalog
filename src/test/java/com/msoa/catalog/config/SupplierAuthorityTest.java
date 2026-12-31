package com.msoa.catalog.config;
import org.junit.jupiter.api.Test;
import java.util.*;
import org.springframework.security.oauth2.server.resource.introspection.BadOpaqueTokenException;
import static org.junit.jupiter.api.Assertions.*;
class SupplierAuthorityTest {
 private List<String> authorities(Map<String,Object> a){return SupplierTokenIntrospector.principal(a,Set.of("supplier-client")).getAuthorities().stream().map(x->x.getAuthority()).toList();}
 @Test void oauthRoleNeverGrantsAdmin(){var a=SupplierDecoderTest.active();a.put("role","ADMIN");assertEquals(List.of("SCOPE_products:write"),authorities(a));}
 @Test void missingOwnerGrantsNothing(){var a=SupplierDecoderTest.active();a.remove("client_id");assertThrows(BadOpaqueTokenException.class,()->authorities(a));}
 @Test void blankOwnerGrantsNothing(){var a=SupplierDecoderTest.active();a.put("client_id"," ");assertThrows(BadOpaqueTokenException.class,()->authorities(a));}
 @Test void unknownScopesGrantNothing(){var a=SupplierDecoderTest.active();a.put("scope","ADMIN delete");assertTrue(authorities(a).isEmpty());}
 @Test void supplierIdentityCannotComeFromBodyClaim(){var a=SupplierDecoderTest.active();a.put("supplier_id","other");assertEquals("supplier-client",SupplierTokenIntrospector.principal(a,Set.of("supplier-client")).getName());}
 @Test void missingScopeRejected(){var a=SupplierDecoderTest.active();a.remove("scope");assertThrows(BadOpaqueTokenException.class,()->authorities(a));}
}
