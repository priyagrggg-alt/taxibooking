from contextlib import contextmanager

import pymysql
from pymysql import MySQLError

import config


class DatabaseError(Exception):
    pass


TABLES = [
    """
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
    """,
    """
    CREATE TABLE IF NOT EXISTS customers (
        customer_id INT PRIMARY KEY,
        address     VARCHAR(255) NOT NULL,
        FOREIGN KEY (customer_id) REFERENCES users(user_id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS drivers (
        driver_id      INT PRIMARY KEY,
        licence_number VARCHAR(20) NOT NULL UNIQUE,
        vehicle_reg    VARCHAR(20) NOT NULL UNIQUE,
        FOREIGN KEY (driver_id) REFERENCES users(user_id) ON DELETE CASCADE
    )
    """,
    """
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
    )
    """,
    """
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
    """,
]


class Database:
    def __init__(self, host=config.DB_HOST, port=config.DB_PORT,
                 user=config.DB_USER, password=config.DB_PASSWORD,
                 database=config.DB_NAME):
        try:
            server = pymysql.connect(host=host, port=port, user=user, password=password)
            server.cursor().execute("CREATE DATABASE IF NOT EXISTS " + database)
            server.close()

            self.connection = pymysql.connect(
                host=host, port=port, user=user, password=password, database=database,
                autocommit=True,
                cursorclass=pymysql.cursors.DictCursor,
            )
        except MySQLError as e:
            raise DatabaseError(
                "Could not connect to MySQL. Check that the server is running "
                "and the details in config.py are correct.\nDetails: " + str(e)
            )

        self.create_tables()

    def create_tables(self):
        cursor = self.connection.cursor()
        for sql in TABLES:
            cursor.execute(sql)
        cursor.close()

    def clear_all_data(self):
        for table in ("driver_assignments", "bookings", "customers", "drivers", "users"):
            self.execute("DELETE FROM " + table)

    def execute(self, sql, params=()):
        self._reconnect_if_needed()
        cursor = self.connection.cursor()
        try:
            cursor.execute(sql, params)
            return cursor.lastrowid
        except MySQLError as e:
            raise DatabaseError("Database error: " + str(e))
        finally:
            cursor.close()

    def fetch_one(self, sql, params=()):
        rows = self.fetch_all(sql, params)
        if rows:
            return rows[0]
        return None

    def fetch_all(self, sql, params=()):
        self._reconnect_if_needed()
        cursor = self.connection.cursor()
        try:
            cursor.execute(sql, params)
            return list(cursor.fetchall())
        except MySQLError as e:
            raise DatabaseError("Database error: " + str(e))
        finally:
            cursor.close()

    @contextmanager
    def transaction(self):
        self._reconnect_if_needed()
        self.connection.begin()
        try:
            yield
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def _reconnect_if_needed(self):
        try:
            self.connection.ping()
        except MySQLError:
            try:
                self.connection.connect()
            except MySQLError as e:
                raise DatabaseError("Lost connection to MySQL: " + str(e))

    def close(self):
        if self.connection.open:
            self.connection.close()
