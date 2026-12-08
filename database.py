"""
database.py
-----------
Handles everything to do with MySQL:
  * connecting to the server
  * creating the database and the five tables the first time
  * small helper methods to run SQL queries
  * transactions, so changes that touch two tables are saved all-or-nothing

autocommit is switched on, so every change is saved to MySQL straight away.
That means nothing is lost when the program closes, and everything is
loaded again from the database when it starts.

The tables are normalised to Third Normal Form (3NF):
    users              - details every account has (login, name, contact)
    customers          - details only customers have (address)
    drivers            - details only drivers have (licence, vehicle)
    bookings           - one row per trip requested by a customer
    driver_assignments - which driver an admin gave each booking, and when
"""

from contextlib import contextmanager

import pymysql
from pymysql import MySQLError

import config


class DatabaseError(Exception):
    """Raised when we cannot talk to the database."""


# The five tables, in the order they must be created (a table can only point
# to tables that already exist).
TABLES = [
    # One row for every person who can log in (customer, driver or admin)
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
    # Extra details for customers. customer_id is also the user_id (1-to-1).
    """
    CREATE TABLE IF NOT EXISTS customers (
        customer_id INT PRIMARY KEY,
        address     VARCHAR(255) NOT NULL,
        FOREIGN KEY (customer_id) REFERENCES users(user_id) ON DELETE CASCADE
    )
    """,
    # Extra details for drivers. driver_id is also the user_id (1-to-1).
    """
    CREATE TABLE IF NOT EXISTS drivers (
        driver_id      INT PRIMARY KEY,
        licence_number VARCHAR(20) NOT NULL UNIQUE,
        vehicle_reg    VARCHAR(20) NOT NULL UNIQUE,
        FOREIGN KEY (driver_id) REFERENCES users(user_id) ON DELETE CASCADE
    )
    """,
    # One row per trip. The driver is NOT stored here - see driver_assignments.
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
    # Which driver an admin assigned to a booking. booking_id is UNIQUE, so a
    # booking can have at most one driver at a time.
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
            # Step 1: connect to the server and create the database if it is missing
            server = pymysql.connect(host=host, port=port, user=user, password=password)
            server.cursor().execute("CREATE DATABASE IF NOT EXISTS " + database)
            server.close()

            # Step 2: connect to our own database
            self.connection = pymysql.connect(
                host=host, port=port, user=user, password=password, database=database,
                autocommit=True,                          # save every change immediately
                cursorclass=pymysql.cursors.DictCursor,   # rows come back as dictionaries
            )
        except MySQLError as e:
            raise DatabaseError(
                "Could not connect to MySQL. Check that the server is running "
                "and the details in config.py are correct.\nDetails: " + str(e)
            )

        self.create_tables()

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def create_tables(self):
        """Create the five tables if they don't exist yet."""
        cursor = self.connection.cursor()
        for sql in TABLES:
            cursor.execute(sql)
        cursor.close()

    def clear_all_data(self):
        """Delete every row. Only used by the automated tests."""
        for table in ("driver_assignments", "bookings", "customers", "drivers", "users"):
            self.execute("DELETE FROM " + table)

    # ------------------------------------------------------------------
    # Helper methods used by the rest of the program
    # ------------------------------------------------------------------
    def execute(self, sql, params=()):
        """Run INSERT / UPDATE / DELETE. Returns the new row id (for inserts)."""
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
        """Run a SELECT and return the first row as a dictionary (or None)."""
        rows = self.fetch_all(sql, params)
        if rows:
            return rows[0]
        return None

    def fetch_all(self, sql, params=()):
        """Run a SELECT and return a list of dictionaries."""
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
        """
        Group several changes so they are saved together or not at all.

            with db.transaction():
                db.execute(...)   # e.g. insert into users
                db.execute(...)   # e.g. insert into customers

        If anything inside the 'with' block fails, every change in it is undone
        (rolled back), so we never end up with half-saved data.
        """
        self._reconnect_if_needed()
        self.connection.begin()
        try:
            yield
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def _reconnect_if_needed(self):
        """MySQL drops idle connections, so reconnect if that happened."""
        try:
            self.connection.ping()
        except MySQLError:
            try:
                self.connection.connect()   # open the connection again
            except MySQLError as e:
                raise DatabaseError("Lost connection to MySQL: " + str(e))

    def close(self):
        if self.connection.open:
            self.connection.close()
