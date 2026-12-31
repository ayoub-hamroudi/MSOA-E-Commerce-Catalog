package com.msoa.catalog.config;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.*;
import org.springframework.security.authentication.AuthenticationServiceException;
import org.springframework.security.oauth2.server.resource.InvalidBearerTokenException;
import static org.junit.jupiter.api.Assertions.*;
class SupplierFailureHandlerTest {
 @Test void unavailableVerificationIs503WithoutLeakingDetails() throws Exception {
  var response=new MockHttpServletResponse();
  SupplierOAuthConfig.supplierFailureHandler().onAuthenticationFailure(new MockHttpServletRequest(),response,new AuthenticationServiceException("internal fixture"));
  assertEquals(503,response.getStatus());assertEquals("",response.getContentAsString());
 }
 @Test void inactiveTokenRemains401() throws Exception {
  var response=new MockHttpServletResponse();
  SupplierOAuthConfig.supplierFailureHandler().onAuthenticationFailure(new MockHttpServletRequest(),response,new InvalidBearerTokenException("Inactive supplier token"));
  assertEquals(401,response.getStatus());
 }
}
