"""
test_taxi_system.py
-------------------
Automated tests for the Taxi Booking System.

They use a SEPARATE database called 'taxi_booking_test', so your real data is
never touched. Every test starts with empty tables.

Run with:  python -m unittest -v test_taxi_system
"""

import unittest
from datetime import datetime, timedelta

import config
from database import Database, DatabaseError
from models import Booking, Customer, Driver, Admin
from taxi_system import TaxiSystem
from validation import ValidationError


def future(days=1, hour=10, minute=0):
    """Return (date_text, time_text) for a time in the future."""
    when = (datetime.now() + timedelta(days=days)).replace(hour=hour, minute=minute)
    return when.strftime(config.DATE_FORMAT), when.strftime(config.TIME_FORMAT)


class TaxiSystemTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.db = Database(database="taxi_booking_test")

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def setUp(self):
        self.db.clear_all_data()
        self.system = TaxiSystem(self.db)   # also creates admin + 2 drivers
        self.customer = self.system.register_customer(
            "anisha", "anisha123", "Anisha Shrestha", "Baneshwor-10, Kathmandu",
            "9841234567", "anisha@gmail.com")
        self.driver1 = self.system.login("driver1", "driver123")
        self.driver2 = self.system.login("driver2", "driver123")
        self.admin = self.system.login("admin", "admin123")

    def book(self, days=1, hour=10, minute=0, customer=None):
        customer = customer or self.customer
        date_text, time_text = future(days, hour, minute)
        return self.system.create_booking(customer.user_id, "Tribhuvan International Airport",
                                          "Thamel", date_text, time_text)

    # ------------------------------------------------------------------
    # 1. Registering customers
    # ------------------------------------------------------------------
    def test_register_customer(self):
        """Customer can register with name, address, phone and email"""
        self.assertIsInstance(self.customer, Customer)
        self.assertEqual(self.customer.address, "Baneshwor-10, Kathmandu")
        self.assertEqual(len(self.system.get_customers()), 1)

    def test_register_duplicate_username(self):
        """Registering with a username that already exists is rejected"""
        with self.assertRaises(ValidationError):
            self.system.register_customer("anisha", "secret99", "Another Anisha",
                                          "Jawalakhel, Lalitpur", "9800000001", "a2@gmail.com")

    def test_register_invalid_details(self):
        """Bad email, short phone, short password and empty address are rejected"""
        bad_inputs = [
            ("bikash", "bikash123", "Bikash", "Chabahil, Kathmandu", "9841234567", "not-an-email"),
            ("bikash", "bikash123", "Bikash", "Chabahil, Kathmandu", "123", "bikash@gmail.com"),
            ("bikash", "123", "Bikash", "Chabahil, Kathmandu", "9841234567", "bikash@gmail.com"),
            ("bikash", "bikash123", "Bikash", "", "9841234567", "bikash@gmail.com"),
        ]
        for args in bad_inputs:
            with self.assertRaises(ValidationError):
                self.system.register_customer(*args)

    def test_password_is_not_stored_in_plain_text(self):
        """Passwords are saved as a salted hash, not as plain text"""
        row = self.db.fetch_one("SELECT password_hash FROM users WHERE username = 'anisha'")
        self.assertNotIn("anisha123", row["password_hash"])

    # ------------------------------------------------------------------
    # 2. Login for all three roles
    # ------------------------------------------------------------------
    def test_login_all_roles(self):
        """Customer, driver and admin can all log in with the same login method"""
        self.assertIsInstance(self.system.login("anisha", "anisha123"), Customer)
        self.assertIsInstance(self.system.login("driver1", "driver123"), Driver)
        self.assertIsInstance(self.system.login("admin", "admin123"), Admin)

    def test_login_wrong_password(self):
        """Wrong password or unknown username is rejected"""
        with self.assertRaises(ValidationError):
            self.system.login("anisha", "wrongpass")
        with self.assertRaises(ValidationError):
            self.system.login("nobody", "whatever")

    # ------------------------------------------------------------------
    # 3. Booking trips
    # ------------------------------------------------------------------
    def test_book_trip(self):
        """Customer can book a taxi; it starts as Pending with no driver"""
        booking = self.book()
        self.assertEqual(booking.status, Booking.PENDING)
        self.assertIsNone(booking.driver_id)
        self.assertEqual(len(self.system.get_customer_bookings(self.customer.user_id)), 1)

    def test_book_trip_in_the_past(self):
        """Booking a trip in the past is rejected"""
        yesterday = (datetime.now() - timedelta(days=1)).strftime(config.DATE_FORMAT)
        with self.assertRaises(ValidationError):
            self.system.create_booking(self.customer.user_id, "A", "B", yesterday, "10:00")

    def test_book_trip_bad_input(self):
        """Wrong date format, wrong time and same pickup/drop-off are rejected"""
        date_text, time_text = future()
        with self.assertRaises(ValidationError):
            self.system.create_booking(self.customer.user_id, "A", "B", "25/12/2026", time_text)
        with self.assertRaises(ValidationError):
            self.system.create_booking(self.customer.user_id, "A", "B", date_text, "25:99")
        with self.assertRaises(ValidationError):
            self.system.create_booking(self.customer.user_id, "Kathmandu", "kathmandu",
                                       date_text, time_text)

    # ------------------------------------------------------------------
    # 4. Editing and cancelling trips
    # ------------------------------------------------------------------
    def test_update_booking(self):
        """Customer can change the locations and time of a booking"""
        booking = self.book()
        date_text, _ = future(days=2)
        self.system.update_booking(self.customer.user_id, booking.booking_id,
                                   "New Road", "Bhaktapur Durbar Square", date_text, "15:45")
        updated = self.system.get_booking(booking.booking_id)
        self.assertEqual(updated.dropoff_location, "Bhaktapur Durbar Square")
        self.assertEqual(updated.time_text(), "15:45")

    def test_cancel_booking(self):
        """Customer can cancel a booking, and then it cannot be changed again"""
        booking = self.book()
        self.system.cancel_booking(self.customer.user_id, booking.booking_id)
        self.assertEqual(self.system.get_booking(booking.booking_id).status, Booking.CANCELLED)
        with self.assertRaises(ValidationError):
            self.system.cancel_booking(self.customer.user_id, booking.booking_id)

    def test_cannot_touch_someone_elses_booking(self):
        """A customer cannot update or cancel another customer's booking"""
        booking = self.book()
        bikash = self.system.register_customer("bikash", "bikash123", "Bikash Tamang", "Boudha-6, Kathmandu",
                                            "9801234567", "bikash@gmail.com")
        with self.assertRaises(ValidationError):
            self.system.cancel_booking(bikash.user_id, booking.booking_id)
        date_text, time_text = future()
        with self.assertRaises(ValidationError):
            self.system.update_booking(bikash.user_id, booking.booking_id, "X", "Y",
                                       date_text, time_text)

    # ------------------------------------------------------------------
    # 5. Assigning drivers
    # ------------------------------------------------------------------
    def test_assign_driver(self):
        """Admin can assign a driver, and the driver then sees the trip"""
        booking = self.book()
        self.system.assign_driver(booking.booking_id, self.driver1.user_id, self.admin.user_id)

        updated = self.system.get_booking(booking.booking_id)
        self.assertEqual(updated.status, Booking.ASSIGNED)
        self.assertEqual(updated.driver_name, "Ram Bahadur Thapa")
        trips = self.system.get_driver_trips(self.driver1.user_id)
        self.assertEqual([t.booking_id for t in trips], [booking.booking_id])

    def test_driver_cannot_have_overlapping_trips(self):
        """Same driver cannot get two trips that overlap in time"""
        first = self.book(hour=10, minute=0)
        second = self.book(hour=10, minute=30)   # starts during the first trip
        self.system.assign_driver(first.booking_id, self.driver1.user_id, self.admin.user_id)

        with self.assertRaises(ValidationError):
            self.system.assign_driver(second.booking_id, self.driver1.user_id, self.admin.user_id)

        # A different driver is fine
        self.system.assign_driver(second.booking_id, self.driver2.user_id, self.admin.user_id)

    def test_trips_back_to_back_are_allowed(self):
        """A trip that starts exactly when the previous one ends is allowed"""
        first = self.book(hour=10, minute=0)
        second = self.book(hour=11, minute=0)
        self.system.assign_driver(first.booking_id, self.driver1.user_id, self.admin.user_id)
        self.system.assign_driver(second.booking_id, self.driver1.user_id, self.admin.user_id)
        self.assertEqual(len(self.system.get_driver_trips(self.driver1.user_id)), 2)

    def test_available_drivers_list(self):
        """Only drivers who are free at that time are offered to the admin"""
        first = self.book(hour=10)
        second = self.book(hour=10, minute=15)
        self.system.assign_driver(first.booking_id, self.driver1.user_id, self.admin.user_id)
        free = [d.username for d in self.system.get_available_drivers(second.booking_id)]
        self.assertEqual(free, ["driver2"])

    def test_cannot_assign_to_cancelled_booking(self):
        """A cancelled booking cannot be given a driver"""
        booking = self.book()
        self.system.cancel_booking(self.customer.user_id, booking.booking_id)
        with self.assertRaises(ValidationError):
            self.system.assign_driver(booking.booking_id, self.driver1.user_id, self.admin.user_id)

    def test_update_that_causes_clash_removes_driver(self):
        """If an edit makes the driver double-booked, the driver is removed"""
        first = self.book(hour=10)
        second = self.book(hour=14)
        self.system.assign_driver(first.booking_id, self.driver1.user_id, self.admin.user_id)
        self.system.assign_driver(second.booking_id, self.driver1.user_id, self.admin.user_id)

        date_text, _ = future()
        self.system.update_booking(self.customer.user_id, second.booking_id,
                                   "Tribhuvan International Airport", "Thamel", date_text, "10:30")
        updated = self.system.get_booking(second.booking_id)
        self.assertEqual(updated.status, Booking.PENDING)
        self.assertIsNone(updated.driver_id)

    def test_admin_can_add_driver(self):
        """Admin can add a new driver, who can then log in"""
        self.system.add_driver("driver3", "driver333", "Hari Magar", "9813333333",
                               "hari@nepaltaxi.com.np", "05-02-00034567", "BA 3 PA 4567")
        self.assertIsInstance(self.system.login("driver3", "driver333"), Driver)
        self.assertEqual(len(self.system.get_drivers()), 3)

    def test_driver_completes_trip(self):
        """Driver can mark their trip as completed; other drivers cannot"""
        booking = self.book()
        self.system.assign_driver(booking.booking_id, self.driver1.user_id, self.admin.user_id)
        with self.assertRaises(ValidationError):
            self.system.complete_trip(self.driver2.user_id, booking.booking_id)
        self.system.complete_trip(self.driver1.user_id, booking.booking_id)
        self.assertEqual(self.system.get_booking(booking.booking_id).status, Booking.COMPLETED)

    # ------------------------------------------------------------------
    # 6. Normalised database (3NF) - five tables
    # ------------------------------------------------------------------
    def test_customer_address_stored_in_customers_table(self):
        """The address is saved in 'customers', not in 'users'"""
        row = self.db.fetch_one("SELECT address FROM customers WHERE customer_id = %s",
                                (self.customer.user_id,))
        self.assertEqual(row["address"], "Baneshwor-10, Kathmandu")
        columns = [c["Field"] for c in self.db.fetch_all("SHOW COLUMNS FROM users")]
        self.assertNotIn("address", columns)

    def test_driver_details_stored_in_drivers_table(self):
        """A driver's licence and vehicle are saved in 'drivers'"""
        self.assertEqual(self.driver1.licence_number, "01-06-00012345")
        self.assertEqual(self.driver1.vehicle_reg, "BA 1 PA 2345")
        self.assertIn("BA 1 PA 2345", self.driver1.details())

    def test_duplicate_licence_or_vehicle_rejected(self):
        """Two drivers cannot share a licence number or a vehicle"""
        with self.assertRaises(ValidationError):
            self.system.add_driver("driver3", "driver333", "Hari Magar", "9813333333",
                                   "hari@nepaltaxi.com.np", "01-06-00012345", "BA 3 PA 4567")
        with self.assertRaises(ValidationError):
            self.system.add_driver("driver3", "driver333", "Hari Magar", "9813333333",
                                   "hari@nepaltaxi.com.np", "05-02-00034567", "BA 1 PA 2345")

    def test_failed_registration_saves_nothing(self):
        """If the second insert (customers) fails, the users row is rolled back too"""
        real_execute = self.db.execute

        def failing_execute(sql, params=()):
            if sql.startswith("INSERT INTO customers"):
                raise DatabaseError("simulated failure")
            return real_execute(sql, params)

        self.db.execute = failing_execute
        try:
            with self.assertRaises(DatabaseError):
                self.system.register_customer("bikash", "bikash123", "Bikash Tamang",
                                              "Boudha-6, Kathmandu", "9801234567",
                                              "bikash@gmail.com")
        finally:
            self.db.execute = real_execute
        self.assertIsNone(self.db.fetch_one("SELECT * FROM users WHERE username = 'bikash'"))
        count = self.db.fetch_one("SELECT COUNT(*) AS n FROM users WHERE role = 'customer'")
        self.assertEqual(count["n"], 1)
        orphans = self.db.fetch_one(
            "SELECT COUNT(*) AS n FROM users u LEFT JOIN customers c "
            "ON c.customer_id = u.user_id WHERE u.role = 'customer' AND c.customer_id IS NULL")
        self.assertEqual(orphans["n"], 0)

    def test_assignment_records_admin_and_time(self):
        """driver_assignments stores which admin assigned the driver and when"""
        booking = self.book()
        self.system.assign_driver(booking.booking_id, self.driver1.user_id, self.admin.user_id)
        assignment = self.system.get_assignment(booking.booking_id)
        self.assertEqual(assignment["driver_id"], self.driver1.user_id)
        self.assertEqual(assignment["admin_name"], "System Administrator")
        self.assertIsNotNone(assignment["assigned_at"])

    def test_reassigning_replaces_the_driver(self):
        """Giving a booking a new driver replaces the old assignment (never two rows)"""
        booking = self.book()
        self.system.assign_driver(booking.booking_id, self.driver1.user_id, self.admin.user_id)
        self.system.assign_driver(booking.booking_id, self.driver2.user_id, self.admin.user_id)
        rows = self.db.fetch_all("SELECT * FROM driver_assignments WHERE booking_id = %s",
                                 (booking.booking_id,))
        self.assertEqual(len(rows), 1)
        self.assertEqual(self.system.get_booking(booking.booking_id).driver_name, "Sita Gurung")
        self.assertEqual(self.system.get_driver_trips(self.driver1.user_id), [])

    def test_only_admin_can_assign(self):
        """A customer or driver cannot assign drivers"""
        booking = self.book()
        for not_admin in (self.customer, self.driver2):
            with self.assertRaises(ValidationError):
                self.system.assign_driver(booking.booking_id, self.driver1.user_id,
                                          not_admin.user_id)

    def test_details_is_polymorphic(self):
        """details() gives different information for each kind of user"""
        self.assertEqual(self.customer.details(), "Baneshwor-10, Kathmandu")
        self.assertIn("Licence", self.driver1.details())
        self.assertEqual(self.admin.details(), "Administrator")

    # ------------------------------------------------------------------
    # 7. File handling / persistence
    # ------------------------------------------------------------------
    def test_data_is_saved_between_runs(self):
        """Data is still there after closing and reopening the system"""
        booking = self.book()
        self.db.close()
        self.__class__.db = Database(database="taxi_booking_test")   # "restart"
        new_system = TaxiSystem(self.__class__.db)
        reloaded = new_system.get_booking(booking.booking_id)
        self.assertEqual(reloaded.pickup_location, "Tribhuvan International Airport")
        self.db = self.__class__.db


if __name__ == "__main__":
    unittest.main(verbosity=2)
