package com.msoa.catalog.config;

import java.nio.file.Files;
import java.nio.file.Path;
import java.net.URI;
import java.net.http.HttpClient;
import java.security.KeyStore;
import java.security.cert.CertificateFactory;
import java.time.Duration;
import java.util.Set;
import java.util.Arrays;
import javax.net.ssl.SSLContext;
import javax.net.ssl.TrustManagerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.*;
import org.springframework.core.annotation.Order;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.oauth2.server.resource.introspection.OpaqueTokenIntrospector;
import org.springframework.security.oauth2.server.resource.web.BearerTokenAuthenticationEntryPoint;
import org.springframework.security.oauth2.server.resource.web.access.BearerTokenAccessDeniedHandler;

@Configuration(proxyBeanMethods=false)
@Profile("supplier-oauth")
public class SupplierOAuthConfig {
    @Bean
    OpaqueTokenIntrospector supplierIntrospector(
            @Value("${catalog.oauth.introspection-uri}") URI uri,
            @Value("${catalog.oauth.client-id}") String client,
            @Value("${catalog.oauth.client-secret}") String secret,
            @Value("${catalog.oauth.client-secret-file}") String secretFile,
            @Value("${catalog.oauth.ca-file}") String caFile,
            @Value("${catalog.oauth.timeout-ms}") int timeout,
            @Value("${catalog.oauth.allowed-clients}") String allowed) throws Exception {
        if (!secretFile.isBlank()) secret=Files.readString(Path.of(secretFile)).strip();
        if (timeout<100 || timeout>10000) throw new IllegalStateException("OAuth timeout must be 100..10000 ms");
        var builder=HttpClient.newBuilder().connectTimeout(Duration.ofMillis(timeout))
                .followRedirects(HttpClient.Redirect.NEVER);
        if (!caFile.isBlank()) {
            KeyStore store=KeyStore.getInstance(KeyStore.getDefaultType());store.load(null,null);
            try(var input=Files.newInputStream(Path.of(caFile))) {
                int i=0;
                for(var cert:CertificateFactory.getInstance("X.509").generateCertificates(input))
                    store.setCertificateEntry("oauth-ca-"+(i++),cert);
                if(i==0) throw new IllegalStateException("OAuth CA bundle is empty");
            }
            var trust=TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());trust.init(store);
            var tls=SSLContext.getInstance("TLS");tls.init(null,trust.getTrustManagers(),null);builder.sslContext(tls);
        }
        Set<String> clients=Set.copyOf(Arrays.stream(allowed.split(",")).map(String::strip).filter(x->!x.isEmpty()).toList());
        return new SupplierTokenIntrospector(builder.build(),uri,client,secret,Duration.ofMillis(timeout),clients);
    }

    static org.springframework.security.web.authentication.AuthenticationFailureHandler supplierFailureHandler() {
        return (request,response,error)->{
            if(error instanceof org.springframework.security.authentication.AuthenticationServiceException)
                response.setStatus(503);
            else new BearerTokenAuthenticationEntryPoint().commence(request,response,error);
        };
    }

    @Bean @Order(1)
    SecurityFilterChain supplierChain(HttpSecurity http, OpaqueTokenIntrospector introspector) throws Exception {
        http.securityMatcher("/supplier/**").csrf(AbstractHttpConfigurer::disable)
            .sessionManagement(s->s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .requestCache(AbstractHttpConfigurer::disable).formLogin(AbstractHttpConfigurer::disable)
            .httpBasic(AbstractHttpConfigurer::disable).logout(AbstractHttpConfigurer::disable)
            .authorizeHttpRequests(a->a
                .requestMatchers(HttpMethod.POST,"/supplier/products").hasAuthority("SCOPE_products:write")
                .requestMatchers(HttpMethod.PUT,"/supplier/products/{id}").hasAuthority("SCOPE_products:write")
                .anyRequest().denyAll())
            .exceptionHandling(e->e.authenticationEntryPoint(new BearerTokenAuthenticationEntryPoint())
                .accessDeniedHandler(new BearerTokenAccessDeniedHandler()))
            .oauth2ResourceServer(o->o.opaqueToken(t->t.introspector(introspector))
                .withObjectPostProcessor(new org.springframework.security.config.ObjectPostProcessor<org.springframework.security.oauth2.server.resource.web.authentication.BearerTokenAuthenticationFilter>() {
                    @Override public <O extends org.springframework.security.oauth2.server.resource.web.authentication.BearerTokenAuthenticationFilter> O postProcess(O filter) {
                        filter.setAuthenticationFailureHandler(supplierFailureHandler());
                        return filter;
                    }
                }));
        return http.build();
    }
}
