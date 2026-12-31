package com.msoa.catalog;
import java.util.UUID;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
/** Each fixture owns one fresh schema in the explicitly named CAT01 database. */
public final class PostgresTestDatabase {
    public static String base() {
        String value=System.getenv("CATALOG_TEST_PG_URL");
        if(value==null || !value.matches("jdbc:postgresql://[^?]+/catalog_cat01"))
            throw new IllegalStateException("An isolated catalog_cat01 PostgreSQL database is required");
        return value;
    }
    public static DriverManagerDataSource source(String url) {
        return new DriverManagerDataSource(url,"catalog_app",System.getenv("CATALOG_DATABASE_PASSWORD"));
    }
    public static String create() {
        String name="cat01_test_"+UUID.randomUUID().toString().replace("-","");
        new JdbcTemplate(source(base())).execute("CREATE SCHEMA "+name);
        return base()+"?currentSchema="+name;
    }
}
