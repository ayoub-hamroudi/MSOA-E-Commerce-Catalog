package com.msoa.catalog.config;
import java.time.Instant;
import java.util.List;
import java.util.Objects;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.*;
import org.springframework.security.oauth2.core.DelegatingOAuth2TokenValidator;
import org.springframework.security.oauth2.jose.jws.SignatureAlgorithm;
import org.springframework.security.oauth2.jwt.*;
import com.nimbusds.jwt.SignedJWT;
@Configuration(proxyBeanMethods = false)
@Profile("supplier-oauth")
public class SupplierOAuthConfig {
    @Bean @Primary
    public JwtDecoder supplierAwareJwtDecoder(@Qualifier("jwtDecoder") JwtDecoder legacy,
            @Value("${catalog.oauth.issuer}") String issuer,
            @Value("${catalog.oauth.jwk-set-uri}") String jwks,
            @Value("${catalog.oauth.audience:catalog-suppliers}") String audience) {
        if (issuer.isBlank() || jwks.isBlank() || audience.isBlank())
            throw new IllegalStateException("Explicit OAuth trust configuration required");
        NimbusJwtDecoder oauth = NimbusJwtDecoder.withJwkSetUri(jwks)
                .jwsAlgorithm(SignatureAlgorithm.RS256).build();
        oauth.setJwtValidator(new DelegatingOAuth2TokenValidator<>(
                JwtValidators.createDefaultWithIssuer(issuer),
                new JwtClaimValidator<Instant>("exp", Objects::nonNull),
                new JwtClaimValidator<List<String>>("aud", a -> a != null && a.contains(audience)),
                new JwtClaimValidator<String>("sub", a -> a != null && !a.isBlank())));
        return token -> {
            // Header is used only to select a verifier; both paths verify signatures.
            String algorithm;
            try { algorithm = SignedJWT.parse(token).getHeader().getAlgorithm().getName(); }
            catch (Exception ex) { throw new BadJwtException("Malformed token"); }
            if ("HS256".equals(algorithm)) return legacy.decode(token);
            if ("RS256".equals(algorithm)) return oauth.decode(token);
            throw new BadJwtException("Unsupported signature algorithm");
        };
    }
}
