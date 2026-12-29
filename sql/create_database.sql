-- Food Delivery Analytics schema (MySQL 8.0+).
-- Run this file in MySQL Workbench before loading the CSV files.

CREATE DATABASE IF NOT EXISTS food_delivery_analytics
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;
USE food_delivery_analytics;

CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(8) PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL,
    age TINYINT UNSIGNED NOT NULL,
    gender VARCHAR(30) NOT NULL,
    city VARCHAR(60) NOT NULL,
    signup_date DATE NOT NULL,
    customer_segment VARCHAR(20) NOT NULL,
    INDEX idx_customers_city (city),
    INDEX idx_customers_signup_date (signup_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS restaurants (
    restaurant_id VARCHAR(8) PRIMARY KEY,
    restaurant_name VARCHAR(120) NOT NULL,
    city VARCHAR(60) NOT NULL,
    cuisine_type VARCHAR(40) NOT NULL,
    average_rating DECIMAL(2,1) NOT NULL,
    price_range VARCHAR(20) NOT NULL,
    INDEX idx_restaurants_city (city),
    INDEX idx_restaurants_cuisine (cuisine_type)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS orders (
    order_id VARCHAR(8) PRIMARY KEY,
    customer_id VARCHAR(8) NOT NULL,
    restaurant_id VARCHAR(8) NOT NULL,
    order_date DATETIME NOT NULL,
    food_category VARCHAR(40) NOT NULL,
    quantity TINYINT UNSIGNED NOT NULL,
    order_amount DECIMAL(10,2) NOT NULL,
    payment_method VARCHAR(30) NOT NULL,
    order_status ENUM('Delivered', 'Delayed', 'Cancelled') NOT NULL,
    INDEX idx_orders_customer_date (customer_id, order_date),
    INDEX idx_orders_restaurant_date (restaurant_id, order_date),
    INDEX idx_orders_date_status (order_date, order_status),
    INDEX idx_orders_category (food_category),
    INDEX idx_orders_payment (payment_method),
    CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id),
    CONSTRAINT fk_orders_restaurant FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(restaurant_id),
    CONSTRAINT chk_orders_amount CHECK (order_amount >= 0),
    CONSTRAINT chk_orders_quantity CHECK (quantity > 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS delivery (
    delivery_id VARCHAR(8) PRIMARY KEY,
    order_id VARCHAR(8) NOT NULL UNIQUE,
    delivery_distance_km DECIMAL(5,1) NOT NULL,
    delivery_time_minutes SMALLINT UNSIGNED NULL,
    delivery_status ENUM('Delivered', 'Delayed', 'Cancelled') NOT NULL,
    delivery_date DATETIME NOT NULL,
    INDEX idx_delivery_status_date (delivery_status, delivery_date),
    INDEX idx_delivery_time (delivery_time_minutes),
    CONSTRAINT fk_delivery_order FOREIGN KEY (order_id)
        REFERENCES orders(order_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reviews (
    review_id VARCHAR(8) PRIMARY KEY,
    order_id VARCHAR(8) NOT NULL UNIQUE,
    customer_id VARCHAR(8) NOT NULL,
    rating TINYINT UNSIGNED NOT NULL,
    review_text VARCHAR(255) NOT NULL,
    review_date DATE NOT NULL,
    INDEX idx_reviews_customer_date (customer_id, review_date),
    INDEX idx_reviews_rating (rating),
    CONSTRAINT fk_reviews_order FOREIGN KEY (order_id)
        REFERENCES orders(order_id),
    CONSTRAINT fk_reviews_customer FOREIGN KEY (customer_id)
        REFERENCES customers(customer_id),
    CONSTRAINT chk_reviews_rating CHECK (rating BETWEEN 1 AND 5)
) ENGINE=InnoDB;
