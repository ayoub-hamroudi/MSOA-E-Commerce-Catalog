-- Apply explicitly to the isolated LAB9 database as catalog_app. No product column changes.
BEGIN;
SET LOCAL ROLE catalog_app;
CREATE TABLE IF NOT EXISTS catalog.supplier_product_ownership (
 product_id BIGINT PRIMARY KEY REFERENCES catalog.products(id) ON DELETE CASCADE,
 supplier_id VARCHAR(128) NOT NULL CHECK(length(supplier_id)>0)
);
CREATE INDEX IF NOT EXISTS supplier_product_owner_idx ON catalog.supplier_product_ownership(supplier_id);
COMMIT;
