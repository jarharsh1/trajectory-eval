CREATE TABLE IF NOT EXISTS customers (
    customer_id BIGINT PRIMARY KEY,
    customer_name VARCHAR(250) NOT NULL,
    mobile_number VARCHAR(20),
    gender varchar(10),
    age SMALLINT CONSTRAINT age_check CHECK(age >=18 and age <=100),
    city VARCHAR(100) NOT NULL,
    country VARCHAR(100) DEFAULT 'India' NOT NULL,
    registered_at DATE NOT NULL,
    segment VARCHAR(30),
    status VARCHAR(20)
);
CREATE TABLE IF NOT EXISTS items (
    item_id BIGINT PRIMARY KEY,
    item_name VARCHAR(250) NOT NULL,
    category VARCHAR(100) NOT NULL,
    subcategory VARCHAR(100) NOT NULL,
    brand VARCHAR(100) NOT NULL,
    list_price DECIMAL(12, 2) NOT NULL CONSTRAINT list_price_check CHECK(list_price > 0),
    cost_price DECIMAL(12, 2) NOT NULL CONSTRAINT cost_price_check CHECK(cost_price > 0),
    launch_date DATE NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    constraint cost_price_less_than_list_price CHECK(cost_price <= list_price)
);
CREATE TABLE IF NOT EXISTS centres (
    centre_id BIGINT PRIMARY KEY,
    centre_name VARCHAR(150) NOT NULL,
    area VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    region VARCHAR(20) NOT NULL CONSTRAINT region_check CHECK(region in ('North', 'South', 'East', 'West', 'Central')),
    country VARCHAR(100) DEFAULT 'India' NOT NULL,
    opening_date DATE NOT NULL
);
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id BIGINT PRIMARY KEY,
    customer_id BIGINT NOT NULL REFERENCES customers(customer_id),
    item_id BIGINT NOT NULL REFERENCES items(item_id),
    centre_id BIGINT NOT NULL REFERENCES centres(centre_id),
    transaction_date TIMESTAMP NOT NULL,
    quantity INTEGER NOT NULL CONSTRAINT check_quantity CHECK(quantity!=0),
    unit_price NUMERIC(12,2) NOT NULL CONSTRAINT check_unit_price CHECK(unit_price>0),
    discount_pct NUMERIC(5,2) NOT NULL CONSTRAINT check_discount_pct CHECK(discount_pct>=0 and discount_pct<=100),
    gross_amount NUMERIC(14,2) NOT NULL,
    net_amount NUMERIC(14,2) NOT NULL,
    status VARCHAR(20) NOT NULL CONSTRAINT check_status CHECK(status in ('completed','returned','cancelled')),
    channel VARCHAR(20) NOT NULL CONSTRAINT check_channel CHECK(channel IN ('online','offline')),
    payment_method VARCHAR(30) NOT NULL CONSTRAINT check_payment CHECK(payment_method in ('cash', 'card', 'upi', 'net_banking', 'emi')),
    CONSTRAINT check_status_quantity CHECK ((status IN ('completed','cancelled') AND quantity > 0) OR (status = 'returned' AND quantity < 0)),
    CONSTRAINT check_gross_amount CHECK (gross_amount = quantity * unit_price),
    CONSTRAINT check_net_amount CHECK (net_amount = ROUND(gross_amount * (1 - discount_pct/100),2))
);
CREATE INDEX IF NOT EXISTS idx_transactions_customer ON transactions(customer_id);
CREATE INDEX IF NOT EXISTS idx_transactions_item ON transactions(item_id);
CREATE INDEX IF NOT EXISTS idx_transactions_centre ON transactions(centre_id);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(transaction_date);
