package com.msoa.catalog.event;
import com.msoa.catalog.service.SupplierProductService;
import com.msoa.catalog.repository.ProductRepository;
import com.msoa.catalog.dto.UpdateProductRequest;
import java.nio.file.Path;
import java.math.BigDecimal;
import java.util.*;
import org.junit.jupiter.api.Test;
import org.springframework.security.oauth2.core.*;
import org.springframework.web.server.ResponseStatusException;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
class SupplierProductServiceTest {
 private OAuth2AuthenticatedPrincipal principal(String id){return new DefaultOAuth2AuthenticatedPrincipal(id,Map.of("client_id",id),List.of());}
 private SupplierProductService supplier(CatalogEventTestContext test) {
  test.jdbc.execute("CREATE TABLE supplier_product_ownership(product_id BIGINT PRIMARY KEY REFERENCES products(id) ON DELETE CASCADE,supplier_id VARCHAR(128) NOT NULL CHECK(length(supplier_id)>0))");
  test.context.getEnvironment().setActiveProfiles("supplier-oauth");
  test.context.registerBean(SupplierProductService.class,()->new SupplierProductService(test.service,test.context.getBean(ProductRepository.class),test.jdbc));
  return test.context.getBean(SupplierProductService.class);
 }
 private UpdateProductRequest update(){return new UpdateProductRequest("Updated","Accessories",new BigDecimal("19.123456789"),"","");}
 @Test void ownerCanCreateAndUpdateWithoutChangingSixProductFields(){
  var publisher=mock(KafkaProductEventPublisher.class);
  try(var test=new CatalogEventTestContext(Path.of("unused"),publisher)){
   var service=supplier(test);var product=service.create(principal("supplier-client"),ProductServiceEventsTest.request());
   assertEquals("supplier-client",test.jdbc.queryForObject("SELECT supplier_id FROM supplier_product_ownership WHERE product_id=?",String.class,product.id()));
   assertEquals(0,update().price().compareTo(service.update(principal("supplier-client"),product.id(),update()).price()));
   verify(publisher,times(2)).publish(any());
  }
 }
 @Test void anotherOwnerCannotUpdateAndPublishesNothing(){
  var publisher=mock(KafkaProductEventPublisher.class);
  try(var test=new CatalogEventTestContext(Path.of("unused"),publisher)){
   var service=supplier(test);var product=service.create(principal("other-supplier"),ProductServiceEventsTest.request());clearInvocations(publisher);
   assertEquals(403,assertThrows(ResponseStatusException.class,()->service.update(principal("supplier-client"),product.id(),update())).getStatusCode().value());
   assertEquals(product,test.service.getProductById(product.id()));verifyNoInteractions(publisher);
  }
 }
 @Test void unownedHistoricalProductCannotBeClaimed(){
  var publisher=mock(KafkaProductEventPublisher.class);
  try(var test=new CatalogEventTestContext(Path.of("unused"),publisher)){
   var service=supplier(test);var product=test.service.createProduct(ProductServiceEventsTest.request());clearInvocations(publisher);
   assertThrows(ResponseStatusException.class,()->service.update(principal("supplier-client"),product.id(),update()));
   assertEquals(0,test.jdbc.queryForObject("SELECT count(*) FROM supplier_product_ownership",Integer.class));verifyNoInteractions(publisher);
  }
 }
 @Test void ownershipFailureRollsBackProductAndEvent(){
  var publisher=mock(KafkaProductEventPublisher.class);
  try(var test=new CatalogEventTestContext(Path.of("unused"),publisher)){
   var service=supplier(test);
   test.jdbc.execute("ALTER TABLE supplier_product_ownership ADD CONSTRAINT reject_test_owner CHECK(supplier_id <> 'rejected')");
   assertThrows(org.springframework.dao.DataIntegrityViolationException.class,()->service.create(principal("rejected"),ProductServiceEventsTest.request()));
   assertEquals(0,test.count());verifyNoInteractions(publisher);
  }
 }
 @Test void adminDeleteCascadesOwnership(){
  var publisher=mock(KafkaProductEventPublisher.class);
  try(var test=new CatalogEventTestContext(Path.of("unused"),publisher)){
   var service=supplier(test);var product=service.create(principal("supplier-client"),ProductServiceEventsTest.request());test.service.deleteProduct(product.id());
   assertEquals(0,test.jdbc.queryForObject("SELECT count(*) FROM supplier_product_ownership",Integer.class));
  }
 }
}
