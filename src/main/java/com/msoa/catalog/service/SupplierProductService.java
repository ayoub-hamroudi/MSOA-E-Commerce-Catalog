package com.msoa.catalog.service;
import com.msoa.catalog.dto.*;
import com.msoa.catalog.model.Product;
import com.msoa.catalog.repository.ProductRepository;
import org.springframework.context.annotation.Profile;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.oauth2.core.OAuth2AuthenticatedPrincipal;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
@Service @Profile("supplier-oauth")
public class SupplierProductService {
    private final ProductService products;
    private final ProductRepository repository;
    private final JdbcTemplate jdbc;
    public SupplierProductService(ProductService products, ProductRepository repository, JdbcTemplate jdbc) {
        this.products=products; this.repository=repository; this.jdbc=jdbc;
    }
    private String owner(OAuth2AuthenticatedPrincipal principal) {
        Object claim=principal.getAttribute("client_id");
        if (!(claim instanceof String value) || value.isBlank() || value.length()>128)
            throw new ResponseStatusException(HttpStatus.FORBIDDEN);
        return value;
    }
    @Transactional(transactionManager="transactionManager")
    public Product create(OAuth2AuthenticatedPrincipal principal, CreateProductRequest request) {
        String supplier=owner(principal);
        Product product=products.createProduct(request);
        jdbc.update("INSERT INTO supplier_product_ownership(product_id,supplier_id) VALUES (?,?)",product.id(),supplier);
        return product;
    }
    @Transactional(transactionManager="transactionManager")
    public Product update(OAuth2AuthenticatedPrincipal principal, Long id, UpdateProductRequest request) {
        String supplier=owner(principal);
        // Serialize with ADMIN updates/deletes and keep ownership check in the SQL transaction.
        repository.findByIdForUpdate(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        var owners=jdbc.queryForList("SELECT supplier_id FROM supplier_product_ownership WHERE product_id=?",String.class,id);
        if (owners.size()!=1 || !supplier.equals(owners.get(0)))
            throw new ResponseStatusException(HttpStatus.FORBIDDEN);
        return products.updateProduct(id,request);
    }
}
