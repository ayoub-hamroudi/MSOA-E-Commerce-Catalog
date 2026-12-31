package com.msoa.catalog.config;
import org.springframework.context.annotation.*;
import org.springframework.core.env.Environment;
@Configuration(proxyBeanMethods=false)
public class PostgresOnlyConfig {
    public PostgresOnlyConfig(Environment env) {
        String url=env.getProperty("spring.datasource.url","");
        if(!url.startsWith("jdbc:postgresql://")) throw new IllegalStateException("Catalog requires PostgreSQL");
        if(!env.getProperty("catalog.database.lock-writes",Boolean.class,true))
            throw new IllegalStateException("PostgreSQL row locks cannot be disabled");
    }
}
