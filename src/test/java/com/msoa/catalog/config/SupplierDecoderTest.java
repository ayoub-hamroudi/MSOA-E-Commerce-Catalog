package com.msoa.catalog.config;
import com.nimbusds.jose.*;
import com.nimbusds.jose.crypto.RSASSASigner;
import com.nimbusds.jose.jwk.*;
import com.nimbusds.jose.jwk.gen.RSAKeyGenerator;
import com.nimbusds.jwt.*;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.*;
import org.springframework.security.oauth2.jwt.*;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Date;
import static org.junit.jupiter.api.Assertions.*;
class SupplierDecoderTest {
 static RSAKey key;static HttpServer server;static JwtDecoder decoder;
 @BeforeAll static void prepare() throws Exception {
  key=new RSAKeyGenerator(2048).keyID("isolated-unit-jwk").generate();
  server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
  byte[] jwks=new JWKSet(key.toPublicJWK()).toString().getBytes(StandardCharsets.UTF_8);
  server.createContext("/jwks",r->{r.getResponseHeaders().set("Content-Type","application/json");r.sendResponseHeaders(200,jwks.length);r.getResponseBody().write(jwks);r.close();});server.start();
  decoder=new SupplierOAuthConfig().supplierAwareJwtDecoder(t->{throw new BadJwtException("HS test key intentionally not configured");},"https://issuer.lab9","http://127.0.0.1:"+server.getAddress().getPort()+"/jwks","catalog-suppliers");
 }
 @AfterAll static void close(){if(server!=null)server.stop(0);}
 String token(String issuer,String audience,long exp,RSAKey signing) throws Exception {
  var jwt=new SignedJWT(new JWSHeader.Builder(JWSAlgorithm.RS256).keyID(key.getKeyID()).build(),new JWTClaimsSet.Builder().issuer(issuer).subject("supplier-test").audience(audience).expirationTime(Date.from(Instant.now().plusSeconds(exp))).claim("supplier_id","a").build());
  jwt.sign(new RSASSASigner(signing));return jwt.serialize();
 }
 @Test void correctlySignedAndBoundTokenAccepted() throws Exception {assertEquals("supplier-test",decoder.decode(token("https://issuer.lab9","catalog-suppliers",300,key)).getSubject());}
 @Test void otherIssuerRejected() throws Exception {var t=token("https://other.lab9","catalog-suppliers",300,key);assertThrows(JwtException.class,()->decoder.decode(t));}
 @Test void otherAudienceRejected() throws Exception {var t=token("https://issuer.lab9","other",300,key);assertThrows(JwtException.class,()->decoder.decode(t));}
 @Test void expiredSignedTokenRejected() throws Exception {var t=token("https://issuer.lab9","catalog-suppliers",-180,key);assertThrows(JwtException.class,()->decoder.decode(t));}
 @Test void wrongKeyRejected() throws Exception {var other=new RSAKeyGenerator(2048).generate();var t=token("https://issuer.lab9","catalog-suppliers",300,other);assertThrows(JwtException.class,()->decoder.decode(t));}
 @Test void unsignedTokenRejected() {assertThrows(JwtException.class,()->decoder.decode(new PlainJWT(new JWTClaimsSet.Builder().subject("untrusted").build()).serialize()));}
}
