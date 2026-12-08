# Automated tests. They use a separate database called 'taxi_booking_test'.

import unittest
from datetime import datetime, timedelta

import config
from database import Database, DatabaseError
from models import Booking, Customer, Driver, Admin
from taxi_system import TaxiSystem
from validation import ValidationError


# Gives back a date and time in the future as text
def future(days=1, hour=10, minute=0):
    when = datetime.now() + timedelta(days=days)
    when = when.replace(hour=hour, minute=minute)
    date_text = when.strftime(config.DATE_FORMAT)
    time_text = when.strftime(config.TIME_FORMAT)
    return date_text, time_text


# A database that fails when saving a customer, to test that nothing half-saved is kept
class BrokenDatabase(Database):
    def execute(self, sql, values=()):
        if sql.startswith("INSERT INTO customers"):
            raise DatabaseError("simulated failure")
        return super().execute(sql, values)


class TaxiSystemTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.db = Database(database="taxi_booking_test")

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def setUp(self):
        self.db.clear_all_data()
        self.system = TaxiSystem(self.db)
        self.customer = self.system.register_customer(
            "anisha", "anisha123", "Anisha Shrestha", "Baneshwor-10, Kathmandu",
            "9841234567", "anisha@gmail.com")
        self.driver1 = self.system.login("driver1", "driver123")
        self.driver2 = self.system.login("driver2", "driver123")
        self.admin = self.system.login("admin", "admin123")

    def book(self, days=1, hour=10, minute=0, customer=None):
        if customer is None:
            customer = self.customer
        date_text, time_text = future(days, hour, minute)
        return self.system.create_booking(customer.user_id, "Tribhuvan International Airport",
                                          "Thamel", date_text, time_text)

    # 1. Registering customers
    # Customer can register with name, address, phone and email
    def test_register_customer(self):
        self.assertIsInstance(self.customer, Customer)
        self.assertEqual(self.customer.address, "Baneshwor-10, Kathmandu")
        self.assertEqual(len(self.system.get_customers()), 1)

    # Registering with a username that already exists is rejected
    def test_register_duplicate_username(self):
        with self.assertRaises(ValidationError):
            self.system.register_customer("anisha", "secret99", "Another Anisha",
                                          "Jawalakhel, Lalitpur", "9800000001", "a2@gmail.com")

    # Bad email, short phone, short password and empty address are rejected
    def test_register_invalid_details(self):
        with self.assertRaises(ValidationError):
            self.system.register_customer("bikash", "bikash123", "Bikash", "Chabahil, Kathmandu",
                                          "9841234567", "not-an-email")
        with self.assertRaises(ValidationError):
            self.system.register_customer("bikash", "bikash123", "Bikash", "Chabahil, Kathmandu",
                                          "123", "bikash@gmail.com")
        with self.assertRaises(ValidationError):
            self.system.register_customer("bikash", "123", "Bikash", "Chabahil, Kathmandu",
                                          "9841234567", "bikash@gmail.com")
        with self.assertRaises(ValidationError):
            self.system.register_customer("bikash", "bikash123", "Bikash", "",
                                          "9841234567", "bikash@gmail.com")

    # Passwords are saved as a hash, not as plain text
    def test_password_is_not_stored_in_plain_text(self):
        row = self.db.fetch_one("SELECT password_hash FROM users WHERE username = 'anisha'")
        self.assertNotIn("anisha123", row["password_hash"])

    # 2. Login for all three roles
    # Customer, driver and admin can all log in with the same login method
    def test_login_all_roles(self):
        self.assertIsInstance(self.system.login("anisha", "anisha123"), Customer)
        self.assertIsInstance(self.system.login("driver1", "driver123"), Driver)
        self.assertIsInstance(self.system.login("admin", "admin123"), Admin)

    # Wrong password or unknown username is rejected
    def test_login_wrong_password(self):
        with self.assertRaises(ValidationError):
            self.system.login("anisha", "wrongpass")
        with self.assertRaises(ValidationError):
            self.system.login("nobody", "whatever")

    # 3. Booking trips
    # Customer can book a taxi; it starts as Pending with no driver
    def test_book_trip(self):
        booking = self.book()
        self.assertEqual(booking.status, Booking.PENDING)
        self.assertIsNone(booking.driver_id)
        self.assertEqual(len(self.system.get_customer_bookings(self.customer.user_id)), 1)

    # Booking a trip in the past is rejected
    def test_book_trip_in_the_past(self):
        yesterday = (datetime.now() - timedelta(days=1)).strftime(config.DATE_FORMAT)
        with self.assertRaises(ValidationError):
            self.system.create_booking(self.customer.user_id, "A", "B", yesterday, "10:00")

    # Wrong date format, wrong time and same pickup/drop-off are rejected
    def test_book_trip_bad_input(self):
        date_text, time_text = future()
        with self.assertRaises(ValidationError):
            self.system.create_booking(self.customer.user_id, "A", "B", "25/12/2026", time_text)
        with self.assertRaises(ValidationError):
            self.system.create_booking(self.customer.user_id, "A", "B", date_text, "25:99")
        with self.assertRaises(ValidationError):
            self.system.create_booking(self.customer.user_id, "Kathmandu", "kathmandu",
                                       date_text, time_text)

    # 4. Editing and cancelling trips
    # Customer can change the locations and time of a booking
    def test_update_booking(self):
        booking = self.book()
        date_text, time_text = future(2)
        self.system.update_booking(self.customer.user_id, booking.booking_id,
                                   "New Road", "Bhaktapur Durbar Square", date_text, "15:45")
        updated = self.system.get_booking(booking.booking_id)
        self.assertEqual(updated.dropoff_location, "Bhaktapur Durbar Square")
        self.assertEqual(updated.time_text(), "15:45")

    # Customer can cancel a booking, and then it cannot be changed again
    def test_cancel_booking(self):
        booking = self.book()
        self.system.cancel_booking(self.customer.user_id, booking.booking_id)
        self.assertEqual(self.system.get_booking(booking.booking_id).status, Booking.CANCELLED)
        with self.assertRaises(ValidationError):
            self.system.cancel_booking(self.customer.user_id, booking.booking_id)

    # A customer cannot update or cancel another customer's booking
    def test_cannot_touch_someone_elses_booking(self):
        booking = self.book()
        bikash = self.system.register_customer("bikash", "bikash123", "Bikash Tamang", "Boudha-6, Kathmandu",
                                            "9801234567", "bikash@gmail.com")
        with self.assertRaises(ValidationError):
            self.system.cancel_booking(bikash.user_id, booking.booking_id)
        date_text, time_text = future()
        with self.assertRaises(ValidationError):
            self.system.update_booking(bikash.user_id, booking.booking_id, "X", "Y",
                                       date_text, time_text)

    # 5. Assigning drivers
    # Admin can assign a driver, and the driver then sees the trip
    def test_assign_driver(self):
        booking = self.book()
        self.system.assign_driver(booking.booking_id, self.driver1.user_id, self.admin.user_id)

        updated = self.system.get_booking(booking.booking_id)
        self.assertEqual(updated.status, Booking.ASSIGNED)
        self.assertEqual(updated.driver_name, "Ram Bahadur Thapa")
        trips = self.system.get_driver_trips(self.driver1.user_id)
        self.assertEqual(len(trips), 1)
        self.assertEqual(trips[0].booking_id, booking.booking_id)

    # Same driver cannot get two trips that overlap in time
    def test_driver_cannot_have_overlapping_trips(self):
        first = self.book(hour=10, minute=0)
        second = self.book(hour=10, minute=30)   # starts during the first trip
        self.system.assign_driver(first.booking_id, self.driver1.user_id, self.admin.user_id)

        with self.assertRaises(ValidationError):
            self.system.assign_driver(second.booking_id, self.driver1.user_id, self.admin.user_id)

        # A different driver is fine
        self.system.assign_driver(second.booking_id, self.driver2.user_id, self.admin.user_id)

    # A trip that starts exactly when the previous one ends is allowed
    def test_trips_back_to_back_are_allowed(self):
        first = self.book(hour=10, minute=0)
        second = self.book(hour=11, minute=0)
        self.system.assign_driver(first.booking_id, self.driver1.user_id, self.admin.user_id)
        self.system.assign_driver(second.booking_id, self.driver1.user_id, self.admin.user_id)
        self.assertEqual(len(self.system.get_driver_trips(self.driver1.user_id)), 2)

    # Only drivers who are free at that time are offered to the admin
    def test_available_drivers_list(self):
        first = self.book(hour=10)
        second = self.book(hour=10, minute=15)
        self.system.assign_driver(first.booking_id, self.driver1.user_id, self.admin.user_id)
        free = self.system.get_available_drivers(second.booking_id)
        self.assertEqual(len(free), 1)
        self.assertEqual(free[0].username, "driver2")

    # A cancelled booking cannot be given a driver
    def test_cannot_assign_to_cancelled_booking(self):
        booking = self.book()
        self.system.cancel_booking(self.customer.user_id, booking.booking_id)
        with self.assertRaises(ValidationError):
            self.system.assign_driver(booking.booking_id, self.driver1.user_id, self.admin.user_id)

    # If an edit makes the driver double-booked, the driver is removed
    def test_update_that_causes_clash_removes_driver(self):
        first = self.book(hour=10)
        second = self.book(hour=14)
        self.system.assign_driver(first.booking_id, self.driver1.user_id, self.admin.user_id)
        self.system.assign_driver(second.booking_id, self.driver1.user_id, self.admin.user_id)

        date_text, time_text = future()
        self.system.update_booking(self.customer.user_id, second.booking_id,
                                   "Tribhuvan International Airport", "Thamel", date_text, "10:30")
        updated = self.system.get_booking(second.booking_id)
        self.assertEqual(updated.status, Booking.PENDING)
        self.assertIsNone(updated.driver_id)

    # Admin can add a new driver, who can then log in
    def test_admin_can_add_driver(self):
        self.system.add_driver("driver3", "driver333", "Hari Magar", "9813333333",
                               "hari@nepaltaxi.com.np", "05-02-00034567", "BA 3 PA 4567")
        self.assertIsInstance(self.system.login("driver3", "driver333"), Driver)
        self.assertEqual(len(self.system.get_drivers()), 3)

    # Driver can mark their trip as completed; other drivers cannot
    def test_driver_completes_trip(self):
        booking = self.book()
        self.system.assign_driver(booking.booking_id, self.driver1.user_id, self.admin.user_id)
        with self.assertRaises(ValidationError):
            self.system.complete_trip(self.driver2.user_id, booking.booking_id)
        self.system.complete_trip(self.driver1.user_id, booking.booking_id)
        self.assertEqual(self.system.get_booking(booking.booking_id).status, Booking.COMPLETED)

    # 6. Normalised database (3NF) - five tables
    # The address is saved in 'customers', not in 'users'
    def test_customer_address_stored_in_customers_table(self):
        row = self.db.fetch_one("SELECT address FROM customers WHERE customer_id = %s",
                                (self.customer.user_id,))
        self.assertEqual(row["address"], "Baneshwor-10, Kathmandu")
        columns = []
        for column in self.db.fetch_all("SHOW COLUMNS FROM users"):
            columns.append(column["Field"])
        self.assertNotIn("address", columns)

    # A driver's licence and vehicle are saved in 'drivers'
    def test_driver_details_stored_in_drivers_table(self):
        self.assertEqual(self.driver1.licence_number, "01-06-00012345")
        self.assertEqual(self.driver1.vehicle_reg, "BA 1 PA 2345")
        self.assertIn("BA 1 PA 2345", self.driver1.details())

    # Two drivers cannot share a licence number or a vehicle
    def test_duplicate_licence_or_vehicle_rejected(self):
        with self.assertRaises(ValidationError):
            self.system.add_driver("driver3", "driver333", "Hari Magar", "9813333333",
                                   "hari@nepaltaxi.com.np", "01-06-00012345", "BA 3 PA 4567")
        with self.assertRaises(ValidationError):
            self.system.add_driver("driver3", "driver333", "Hari Magar", "9813333333",
                                   "hari@nepaltaxi.com.np", "05-02-00034567", "BA 1 PA 2345")

    # If the second insert (customers) fails, the users row is rolled back too
    def test_failed_registration_saves_nothing(self):
        broken_db = BrokenDatabase(database="taxi_booking_test")
        broken_system = TaxiSystem(broken_db)
        with self.assertRaises(DatabaseError):
            broken_system.register_customer("bikash", "bikash123", "Bikash Tamang",
                                            "Boudha-6, Kathmandu", "9801234567",
                                            "bikash@gmail.com")
        broken_db.close()
        self.assertIsNone(self.db.fetch_one("SELECT * FROM users WHERE username = 'bikash'"))
        count = self.db.fetch_one("SELECT COUNT(*) AS n FROM users WHERE role = 'customer'")
        self.assertEqual(count["n"], 1)
        orphans = self.db.fetch_one(
            "SELECT COUNT(*) AS n FROM users u LEFT JOIN customers c "
            "ON c.customer_id = u.user_id WHERE u.role = 'customer' AND c.customer_id IS NULL")
        self.assertEqual(orphans["n"], 0)

    # driver_assignments stores which admin assigned the driver and when
    def test_assignment_records_admin_and_time(self):
        booking = self.book()
        self.system.assign_driver(booking.booking_id, self.driver1.user_id, self.admin.user_id)
        assignment = self.system.get_assignment(booking.booking_id)
        self.assertEqual(assignment["driver_id"], self.driver1.user_id)
        self.assertEqual(assignment["admin_name"], "System Administrator")
        self.assertIsNotNone(assignment["assigned_at"])

    # Giving a booking a new driver replaces the old assignment (never two rows)
    def test_reassigning_replaces_the_driver(self):
        booking = self.book()
        self.system.assign_driver(booking.booking_id, self.driver1.user_id, self.admin.user_id)
        self.system.assign_driver(booking.booking_id, self.driver2.user_id, self.admin.user_id)
        rows = self.db.fetch_all("SELECT * FROM driver_assignments WHERE booking_id = %s",
                                 (booking.booking_id,))
        self.assertEqual(len(rows), 1)
        self.assertEqual(self.system.get_booking(booking.booking_id).driver_name, "Sita Gurung")
        self.assertEqual(self.system.get_driver_trips(self.driver1.user_id), [])

    # A customer or driver cannot assign drivers
    def test_only_admin_can_assign(self):
        booking = self.book()
        for not_admin in (self.customer, self.driver2):
            with self.assertRaises(ValidationError):
                self.system.assign_driver(booking.booking_id, self.driver1.user_id,
                                          not_admin.user_id)

    # details() gives different information for each kind of user
    def test_details_is_polymorphic(self):
        self.assertEqual(self.customer.details(), "Baneshwor-10, Kathmandu")
        self.assertIn("Licence", self.driver1.details())
        self.assertEqual(self.admin.details(), "Administrator")

    # 7. File handling / persistence
    # Data is still there after closing and reopening the system
    def test_data_is_saved_between_runs(self):
        booking = self.book()
        new_db = Database(database="taxi_booking_test")
        new_system = TaxiSystem(new_db)
        reloaded = new_system.get_booking(booking.booking_id)
        new_db.close()
        self.assertEqual(reloaded.pickup_location, "Tribhuvan International Airport")


if __name__ == "__main__":
    unittest.main(verbosity=2)
