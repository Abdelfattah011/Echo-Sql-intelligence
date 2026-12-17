-- Sample SQL query for testing ECHO LSP
CREATE TABLE orders (
    order_id INT,
    customer_id INT,
    amount DECIMAL(10, 2),
    order_date DATE
);

CREATE TABLE customers (
    customer_id INT,
    customer_name VARCHAR(100),
    city VARCHAR(50)
);

-- This query has a JOIN without ON clause (will be flagged)
SELECT o.order_id, o.amount, c.customer_name
FROM orders o
JOIN customers c

-- Another query with GROUP BY issues
SELECT o.customer_id, SUM(o.amount) AS total
FROM orders o
GROUP BY o.customer_id
ORDER BY total DESC

-- Query with potential fan-out issue
SELECT o.order_id, c.city, COUNT(*) AS addr_count
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN customer_addresses a ON c.customer_id = a.customer_id
GROUP BY o.order_id, c.city