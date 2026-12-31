package com.msoa.catalog.controller;
import com.msoa.catalog.dto.*;
import com.msoa.catalog.model.Product;
import com.msoa.catalog.service.SupplierProductService;
import jakarta.validation.Valid;
import org.springframework.context.annotation.Profile;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
@RestController @RequestMapping("/supplier/products") @Profile("supplier-oauth")
public class SupplierProductController {
    private final SupplierProductService service;
    public SupplierProductController(SupplierProductService service) { this.service=service; }
    @PostMapping @ResponseStatus(HttpStatus.CREATED)
    public Product create(@AuthenticationPrincipal Jwt jwt, @Valid @RequestBody CreateProductRequest request) {
        return service.create(jwt,request);
    }
    @PutMapping("/{id}")
    public Product update(@AuthenticationPrincipal Jwt jwt, @PathVariable Long id,
                          @Valid @RequestBody UpdateProductRequest request) {
        return service.update(jwt,id,request);
    }
}
