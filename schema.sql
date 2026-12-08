-- schema.sql
-- The program creates these tables automatically (see database.py).
-- This file is only here for reference / for creating the database by hand.
--
-- The design is normalised to Third Normal Form (3NF):
--   users              details every account has (login, name, contact)
--   customers          details only customers have (address)
--   drivers            details only drivers have (licence, vehicle)
--   bookings           one row per trip requested by a customer
--   driver_assignments which driver an admin gave each booking, and when

CREATE DATABASE IF NOT EXISTS taxi_booking;
USE taxi_booking;

CREATE TABLE IF NOT EXISTS users (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(100) NOT NULL,
    role          ENUM('customer', 'driver', 'admin') NOT NULL,
    name          VARCHAR(100) NOT NULL,
    phone         VARCHAR(20)  NOT NULL,
    email         VARCHAR(100) NOT NULL,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id INT PRIMARY KEY,
    address     VARCHAR(255) NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS drivers (
    driver_id      INT PRIMARY KEY,
    licence_number VARCHAR(20) NOT NULL UNIQUE,
    vehicle_reg    VARCHAR(20) NOT NULL UNIQUE,
    FOREIGN KEY (driver_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS bookings (
    booking_id       INT AUTO_INCREMENT PRIMARY KEY,
    customer_id      INT NOT NULL,
    pickup_location  VARCHAR(255) NOT NULL,
    dropoff_location VARCHAR(255) NOT NULL,
    pickup_datetime  DATETIME NOT NULL,
    status           ENUM('Pending', 'Assigned', 'Completed', 'Cancelled')
                     NOT NULL DEFAULT 'Pending',
    created_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE IF NOT EXISTS driver_assignments (
    assignment_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id    INT NOT NULL UNIQUE,
    driver_id     INT NOT NULL,
    assigned_by   INT NOT NULL,
    assigned_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id)  REFERENCES bookings(booking_id) ON DELETE CASCADE,
    FOREIGN KEY (driver_id)   REFERENCES drivers(driver_id),
    FOREIGN KEY (assigned_by) REFERENCES users(user_id)
);
