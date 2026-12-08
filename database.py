# Connects to MySQL, makes the tables and runs the SQL queries.

import pymysql

import config


class DatabaseError(Exception):
    pass


CREATE_USERS = """
CREATE TABLE IF NOT EXISTS users (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(100) NOT NULL,
    role          ENUM('customer', 'driver', 'admin') NOT NULL,
    name          VARCHAR(100) NOT NULL,
    phone         VARCHAR(20)  NOT NULL,
    email         VARCHAR(100) NOT NULL,
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
)
"""

CREATE_CUSTOMERS = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id INT PRIMARY KEY,
    address     VARCHAR(255) NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES users(user_id) ON DELETE CASCADE
)
"""

CREATE_DRIVERS = """
CREATE TABLE IF NOT EXISTS drivers (
    driver_id      INT PRIMARY KEY,
    licence_number VARCHAR(20) NOT NULL UNIQUE,
    vehicle_reg    VARCHAR(20) NOT NULL UNIQUE,
    FOREIGN KEY (driver_id) REFERENCES users(user_id) ON DELETE CASCADE
)
"""

CREATE_BOOKINGS = """
CREATE TABLE IF NOT EXISTS bookings (
    booking_id       INT AUTO_INCREMENT PRIMARY KEY,
    customer_id      INT NOT NULL,
    pickup_location  VARCHAR(255) NOT NULL,
    dropoff_location VARCHAR(255) NOT NULL,
    pickup_datetime  DATETIME NOT NULL,
    status           ENUM('Pending', 'Assigned', 'Completed', 'Cancelled') NOT NULL DEFAULT 'Pending',
    created_at       DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
)
"""

# booking_id is UNIQUE so a booking can only have one driver
CREATE_ASSIGNMENTS = """
CREATE TABLE IF NOT EXISTS driver_assignments (
    assignment_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id    INT NOT NULL UNIQUE,
    driver_id     INT NOT NULL,
    assigned_by   INT NOT NULL,
    assigned_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id)  REFERENCES bookings(booking_id) ON DELETE CASCADE,
    FOREIGN KEY (driver_id)   REFERENCES drivers(driver_id),
    FOREIGN KEY (assigned_by) REFERENCES users(user_id)
)
"""


class Database:
    def __init__(self, database=config.DB_NAME):
        try:
            # First make the database if it is not there yet
            server = pymysql.connect(host=config.DB_HOST, port=config.DB_PORT,
                                     user=config.DB_USER, password=config.DB_PASSWORD)
            cursor = server.cursor()
            cursor.execute("CREATE DATABASE IF NOT EXISTS " + database)
            server.close()

            # autocommit saves every change straight away
            self.connection = pymysql.connect(host=config.DB_HOST, port=config.DB_PORT,
                                              user=config.DB_USER, password=config.DB_PASSWORD,
                                              database=database, autocommit=True,
                                              cursorclass=pymysql.cursors.DictCursor)
        except pymysql.MySQLError as e:
            raise DatabaseError("Could not connect to MySQL. Check that the server is running "
                                "and the details in config.py are correct.\nDetails: " + str(e))

        self.create_tables()

    def create_tables(self):
        cursor = self.connection.cursor()
        cursor.execute(CREATE_USERS)
        cursor.execute(CREATE_CUSTOMERS)
        cursor.execute(CREATE_DRIVERS)
        cursor.execute(CREATE_BOOKINGS)
        cursor.execute(CREATE_ASSIGNMENTS)
        cursor.close()

    # Only used by the tests
    def clear_all_data(self):
        self.execute("DELETE FROM driver_assignments")
        self.execute("DELETE FROM bookings")
        self.execute("DELETE FROM customers")
        self.execute("DELETE FROM drivers")
        self.execute("DELETE FROM users")

    # Runs INSERT, UPDATE or DELETE and gives back the new id
    def execute(self, sql, values=()):
        try:
            cursor = self.connection.cursor()
            cursor.execute(sql, values)
            new_id = cursor.lastrowid
            cursor.close()
            return new_id
        except pymysql.MySQLError as e:
            raise DatabaseError("Database error: " + str(e))

    # Runs a SELECT and gives back a list of rows (each row is a dictionary)
    def fetch_all(self, sql, values=()):
        try:
            cursor = self.connection.cursor()
            cursor.execute(sql, values)
            rows = cursor.fetchall()
            cursor.close()
            return list(rows)
        except pymysql.MySQLError as e:
            raise DatabaseError("Database error: " + str(e))

    def fetch_one(self, sql, values=()):
        rows = self.fetch_all(sql, values)
        if len(rows) == 0:
            return None
        return rows[0]

    # begin, commit and rollback are used when two tables must change together
    def begin(self):
        self.connection.begin()

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        if self.connection.open:
            self.connection.close()
