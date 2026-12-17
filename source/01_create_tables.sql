USE ShopKartOLTP;

CREATE TABLE customers (
    customer_id  INT           PRIMARY KEY,
    name         NVARCHAR(100) NOT NULL,
    city         NVARCHAR(50)  NOT NULL,
    region       NVARCHAR(20)  NOT NULL,
    signup_date  DATE          NOT NULL,
    modified_at  DATETIME2     NOT NULL
);

CREATE TABLE products (
    product_id   INT           PRIMARY KEY,
    product_name NVARCHAR(100) NOT NULL,
    subcategory  NVARCHAR(50)  NOT NULL,
    category     NVARCHAR(50)  NOT NULL,
    unit_cost    DECIMAL(10,2) NOT NULL,
    modified_at  DATETIME2     NOT NULL
);

CREATE TABLE stores (
    store_id     INT           PRIMARY KEY,
    store_name   NVARCHAR(100) NOT NULL,
    city         NVARCHAR(50)  NOT NULL,
    region       NVARCHAR(20)  NOT NULL
);

CREATE TABLE orders (
    order_id     INT           PRIMARY KEY,
    customer_id  INT           NOT NULL REFERENCES customers(customer_id),
    store_id     INT           NOT NULL REFERENCES stores(store_id),
    order_date   DATE          NOT NULL,
    ship_date    DATE          NULL,
    status       NVARCHAR(20)  NOT NULL,
    modified_at  DATETIME2     NOT NULL
);

CREATE TABLE order_lines (
    order_line_id INT           PRIMARY KEY,
    order_id      INT           NOT NULL REFERENCES orders(order_id),
    product_id    INT           NOT NULL REFERENCES products(product_id),
    quantity      INT           NOT NULL,
    unit_price    DECIMAL(10,2) NOT NULL,
    discount      DECIMAL(4,2)  NOT NULL,
    modified_at   DATETIME2     NOT NULL
);

CREATE TABLE targets (
    store_id       INT           NOT NULL REFERENCES stores(store_id),
    month_start    DATE          NOT NULL,
    target_revenue DECIMAL(12,2) NOT NULL,
    PRIMARY KEY (store_id, month_start)
);






