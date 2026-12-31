package com.msoa.catalog.config;
import org.junit.jupiter.api.Test;
import java.net.URI;
import java.net.http.HttpClient;
import java.time.*;
import java.util.*;
import org.springframework.security.oauth2.server.resource.introspection.*;
import static org.junit.jupiter.api.Assertions.*;
class SupplierDecoderTest {
 static Map<String,Object> active() {return new HashMap<>(Map.of("active",true,"client_id","supplier-client","scope","products:write","token_type","Bearer","exp",Instant.now().plusSeconds(300).getEpochSecond()));}
 @Test void correctlyBoundOpaquePrincipalAccepted(){var provider=new org.springframework.security.oauth2.server.resource.authentication.OpaqueTokenAuthenticationProvider(token->SupplierTokenIntrospector.principal(active(),Set.of("supplier-client")));
 assertEquals("supplier-client",provider.authenticate(new org.springframework.security.oauth2.server.resource.authentication.BearerTokenAuthenticationToken("fixture")).getName());}
 @Test void unapprovedClientRejected(){assertThrows(BadOpaqueTokenException.class,()->SupplierTokenIntrospector.principal(active(),Set.of("other")));}
 @Test void missingIdentityRejected(){var a=active();a.remove("client_id");assertThrows(BadOpaqueTokenException.class,()->SupplierTokenIntrospector.principal(a,Set.of("supplier-client")));}
 @Test void expiredTokenRejected(){var a=active();a.put("exp",Instant.now().minusSeconds(1).getEpochSecond());assertThrows(BadOpaqueTokenException.class,()->SupplierTokenIntrospector.principal(a,Set.of("supplier-client")));}
 @Test void inactiveTokenRejected(){var a=active();a.put("active",false);assertThrows(BadOpaqueTokenException.class,()->SupplierTokenIntrospector.principal(a,Set.of("supplier-client")));}
 @Test void insecureEndpointRejected(){assertThrows(IllegalStateException.class,()->new SupplierTokenIntrospector(HttpClient.newHttpClient(),URI.create("http://localhost/introspect"),"catalog-resource-server","fixture",Duration.ofSeconds(1),Set.of("supplier-client")));}
}
