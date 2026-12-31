package com.msoa.catalog;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
@SpringBootTest
class CatalogServiceApplicationTests {
    @DynamicPropertySource static void database(DynamicPropertyRegistry r) {
        String url=PostgresTestDatabase.create();r.add("spring.datasource.url",()->url);
    }
    @Test void contextLoads() {}
}
