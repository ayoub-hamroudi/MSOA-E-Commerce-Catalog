package com.msoa.catalog.config;

import java.net.URI;
import java.net.URLEncoder;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;
import java.util.*;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.oauth2.core.*;
import org.springframework.security.oauth2.server.resource.introspection.*;
import tools.jackson.databind.json.JsonMapper;

/** No cache, redirect or fallback. TLS/hostname verification is provided by HttpClient. */
public final class SupplierTokenIntrospector implements OpaqueTokenIntrospector {
    private final HttpClient client;
    private final URI uri;
    private final String authorization;
    private final Duration timeout;
    private final Set<String> allowed;
    private static final JsonMapper JSON=new JsonMapper();
    public SupplierTokenIntrospector(HttpClient client,URI uri,String id,String secret,Duration timeout,Set<String> allowed) {
        if(!"https".equalsIgnoreCase(uri.getScheme()) || uri.getHost()==null || uri.getUserInfo()!=null || uri.getFragment()!=null
                || id.isBlank() || secret.isBlank() || allowed.isEmpty())
            throw new IllegalStateException("Explicit HTTPS OAuth trust and credentials required");
        this.client=client;this.uri=uri;this.timeout=timeout;this.allowed=Set.copyOf(allowed);
        authorization="Basic "+Base64.getEncoder().encodeToString((encode(id)+":"+encode(secret)).getBytes(StandardCharsets.UTF_8));
    }
    private static String encode(String text){return URLEncoder.encode(text,StandardCharsets.UTF_8);}
    @Override public OAuth2AuthenticatedPrincipal introspect(String token) {
        if(token==null || token.isEmpty() || token.length()>4096 || !token.chars().allMatch(c->c>=33 && c<=126))
            throw new BadOpaqueTokenException("Invalid supplier token");
        try {
            var request=HttpRequest.newBuilder(uri).timeout(timeout).header("Authorization",authorization)
                .header("Content-Type","application/x-www-form-urlencoded").header("Accept","application/json")
                .POST(HttpRequest.BodyPublishers.ofString("token="+encode(token))).build();
            var response=client.send(request,HttpResponse.BodyHandlers.ofByteArray());
            {
                if(response.statusCode()!=200) throw new OAuth2IntrospectionException("Supplier verification unavailable");
                byte[] bytes=response.body();
                if(bytes.length>65536) throw new OAuth2IntrospectionException("Invalid introspection response");
                @SuppressWarnings("unchecked") Map<String,Object> attributes=JSON.readValue(bytes,Map.class);
                return principal(attributes,allowed);
            }
        } catch(OAuth2IntrospectionException error){throw error;}
        catch(InterruptedException error){Thread.currentThread().interrupt();throw new OAuth2IntrospectionException("Supplier verification interrupted");}
        catch(Exception error){throw new OAuth2IntrospectionException("Supplier verification unavailable");}
    }
    static OAuth2AuthenticatedPrincipal principal(Map<String,Object> a,Set<String> allowed) {
        if(!Boolean.TRUE.equals(a.get("active"))) throw new BadOpaqueTokenException("Inactive supplier token");
        if(!(a.get("client_id") instanceof String id) || !allowed.contains(id) || id.isBlank() || id.length()>128
            || !(a.get("exp") instanceof Number expiry) || expiry.longValue()<=Instant.now().getEpochSecond()
            || !"Bearer".equalsIgnoreCase(String.valueOf(a.get("token_type"))))
            throw new BadOpaqueTokenException("Invalid supplier identity or expiry");
        if(!(a.get("scope") instanceof String scope)) throw new BadOpaqueTokenException("Invalid supplier scope");
        // Scope grants business permissions only. It never grants ROLE_ADMIN.
        var authorities=Arrays.stream(scope.split(" ")).filter(x->x.equals("products:write")).distinct()
                .<org.springframework.security.core.GrantedAuthority>map(x->new SimpleGrantedAuthority("SCOPE_"+x)).toList();
        return new DefaultOAuth2AuthenticatedPrincipal(id,Map.of("client_id",id,"scope",scope,"exp",Instant.ofEpochSecond(expiry.longValue())),authorities);
    }
}
