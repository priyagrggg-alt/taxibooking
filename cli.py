"""
cli.py
------
The text-based menu version of the Taxi Booking System.
Run it with:  python cli.py
"""

from getpass import getpass

from database import DatabaseError
from models import Booking
from taxi_system import TaxiSystem
from validation import ValidationError


def print_title(title):
    print()
    print("=" * 60)
    print(title.center(60))
    print("=" * 60)


def print_bookings(bookings):
    """Print a list of bookings as a simple table."""
    if not bookings:
        print("No bookings to show.")
        return
    print(f"{'ID':<4} {'Date':<11} {'Time':<6} {'Pickup':<32} {'Drop-off':<32} "
          f"{'Customer':<18} {'Driver':<18} Status")
    print("-" * 135)
    for b in bookings:
        print(f"{b.booking_id:<4} {b.date_text():<11} {b.time_text():<6} "
              f"{b.pickup_location[:31]:<32} {b.dropoff_location[:31]:<32} "
              f"{b.customer_name[:17]:<18} {b.driver_name[:17]:<18} {b.status}")


def ask_number(prompt):
    """Keep asking until the user types a whole number."""
    while True:
        text = input(prompt).strip()
        if text.isdigit():
            return int(text)
        print("Please enter a number.")


class TextMenu:
    def __init__(self, system):
        self.system = system

    def run(self):
        while True:
            print_title("TAXI BOOKING SYSTEM")
            print("1. Login")
            print("2. Register as a new customer")
            print("3. Exit")
            choice = input("Choose an option: ").strip()

            if choice == "1":
                self.login()
            elif choice == "2":
                self.register()
            elif choice == "3":
                print("Goodbye! All data has been saved.")
                break
            else:
                print("Invalid option, please try again.")

    def run_action(self, action, *args):
        """
        Run one of the system's methods and print any error nicely, instead
        of letting the program crash. Returns the result, or None on error.
        """
        try:
            return action(*args)
        except ValidationError as e:
            print("Error:", e)
        except DatabaseError as e:
            print("Database problem:", e)
        return None

    # ------------------------------------------------------------------
    # Login and register
    # ------------------------------------------------------------------
    def login(self):
        print_title("LOGIN")
        username = input("Username: ")
        password = getpass("Password: ")
        user = self.run_action(self.system.login, username, password)
        if user is None:
            return

        print(f"\nWelcome, {user.name}!")
        # Same login for everyone; the role decides which menu is shown
        if user.role == "customer":
            self.customer_menu(user)
        elif user.role == "driver":
            self.driver_menu(user)
        elif user.role == "admin":
            self.admin_menu(user)

    def register(self):
        print_title("CUSTOMER REGISTRATION")
        name = input("Full name: ")
        address = input("Address: ")
        phone = input("Phone number: ")
        email = input("Email: ")
        username = input("Choose a username: ")
        password = getpass("Choose a password (min 6 characters): ")
        customer = self.run_action(self.system.register_customer,
                                   username, password, name, address, phone, email)
        if customer:
            print(f"Registration successful! You can now log in as '{customer.username}'.")

    # ------------------------------------------------------------------
    # Customer menu
    # ------------------------------------------------------------------
    def customer_menu(self, customer):
        while True:
            print_title(f"CUSTOMER MENU - {customer.name}")
            print("1. Book a taxi")
            print("2. View my bookings")
            print("3. Update a booking")
            print("4. Cancel a booking")
            print("5. Logout")
            choice = input("Choose an option: ").strip()

            if choice == "1":
                self.book_taxi(customer)
            elif choice == "2":
                print_bookings(self.system.get_customer_bookings(customer.user_id))
            elif choice == "3":
                self.update_booking(customer)
            elif choice == "4":
                self.cancel_booking(customer)
            elif choice == "5":
                break
            else:
                print("Invalid option, please try again.")

    def book_taxi(self, customer):
        print_title("BOOK A TAXI")
        pickup = input("Pickup location: ")
        dropoff = input("Drop-off location: ")
        date_text = input("Date (YYYY-MM-DD): ")
        time_text = input("Time (HH:MM, 24 hour): ")
        booking = self.run_action(self.system.create_booking, customer.user_id,
                                  pickup, dropoff, date_text, time_text)
        if booking:
            print(f"Booking #{booking.booking_id} created. "
                  "An administrator will assign a driver soon.")

    def update_booking(self, customer):
        print_title("UPDATE A BOOKING")
        active = [b for b in self.system.get_customer_bookings(customer.user_id)
                  if b.is_active()]
        print_bookings(active)
        if not active:
            return

        booking_id = ask_number("Enter the ID of the booking to update: ")
        booking = self.system.get_booking(booking_id)
        if booking is None or booking.customer_id != customer.user_id:
            print("You don't have a booking with that ID.")
            return

        print("Press Enter to keep the current value.")
        pickup = input(f"Pickup location [{booking.pickup_location}]: ") or booking.pickup_location
        dropoff = input(f"Drop-off location [{booking.dropoff_location}]: ") or booking.dropoff_location
        date_text = input(f"Date [{booking.date_text()}]: ") or booking.date_text()
        time_text = input(f"Time [{booking.time_text()}]: ") or booking.time_text()

        message = self.run_action(self.system.update_booking, customer.user_id,
                                  booking_id, pickup, dropoff, date_text, time_text)
        if message:
            print(message)

    def cancel_booking(self, customer):
        print_title("CANCEL A BOOKING")
        active = [b for b in self.system.get_customer_bookings(customer.user_id)
                  if b.is_active()]
        print_bookings(active)
        if not active:
            return

        booking_id = ask_number("Enter the ID of the booking to cancel: ")
        confirm = input(f"Are you sure you want to cancel booking #{booking_id}? (y/n): ")
        if confirm.strip().lower() != "y":
            print("Cancel aborted.")
            return
        if self.run_action(self.system.cancel_booking, customer.user_id, booking_id):
            print(f"Booking #{booking_id} has been cancelled.")

    # ------------------------------------------------------------------
    # Driver menu
    # ------------------------------------------------------------------
    def driver_menu(self, driver):
        while True:
            print_title(f"DRIVER MENU - {driver.name}")
            print("1. View my upcoming trips")
            print("2. View all my trips (history)")
            print("3. Mark a trip as completed")
            print("4. Logout")
            choice = input("Choose an option: ").strip()

            if choice == "1":
                print_bookings(self.system.get_driver_trips(driver.user_id))
            elif choice == "2":
                print_bookings(self.system.get_driver_trips(driver.user_id, upcoming_only=False))
            elif choice == "3":
                trips = [t for t in self.system.get_driver_trips(driver.user_id, False)
                         if t.status == Booking.ASSIGNED]
                print_bookings(trips)
                if trips:
                    booking_id = ask_number("Enter the trip ID you completed: ")
                    if self.run_action(self.system.complete_trip, driver.user_id, booking_id):
                        print(f"Trip #{booking_id} marked as completed.")
            elif choice == "4":
                break
            else:
                print("Invalid option, please try again.")

    # ------------------------------------------------------------------
    # Admin menu
    # ------------------------------------------------------------------
    def admin_menu(self, admin):
        while True:
            print_title(f"ADMIN MENU - {admin.name}")
            print("1. View all bookings")
            print("2. View bookings waiting for a driver")
            print("3. Assign a driver to a booking")
            print("4. View all drivers")
            print("5. Add a new driver")
            print("6. View all customers")
            print("7. Logout")
            choice = input("Choose an option: ").strip()

            if choice == "1":
                print_bookings(self.system.get_all_bookings())
            elif choice == "2":
                print_bookings(self.system.get_all_bookings(Booking.PENDING))
            elif choice == "3":
                self.assign_driver(admin)
            elif choice == "4":
                self.show_users(self.system.get_drivers())
            elif choice == "5":
                self.add_driver()
            elif choice == "6":
                self.show_users(self.system.get_customers())
            elif choice == "7":
                break
            else:
                print("Invalid option, please try again.")

    def show_users(self, users):
        if not users:
            print("No users to show.")
            return
        print(f"{'ID':<4} {'Name':<22} {'Username':<12} {'Phone':<14} {'Email':<28} Details")
        print("-" * 120)
        for u in users:
            # u.details() is different for each kind of user (polymorphism)
            print(f"{u.user_id:<4} {u.name[:21]:<22} {u.username[:11]:<12} {u.phone:<14} "
                  f"{u.email[:27]:<28} {u.details()}")

    def assign_driver(self, admin):
        print_title("ASSIGN A DRIVER")
        pending = self.system.get_all_bookings(Booking.PENDING)
        print_bookings(pending)
        if not pending:
            return

        booking_id = ask_number("Enter the booking ID: ")
        available = self.system.get_available_drivers(booking_id)
        if not available:
            print("No drivers are free at that time (or the booking ID is wrong).")
            return

        print("\nDrivers free at that time:")
        self.show_users(available)
        driver_id = ask_number("Enter the driver ID: ")
        driver = self.run_action(self.system.assign_driver, booking_id, driver_id,
                                 admin.user_id)
        if driver:
            print(f"{driver.name} has been assigned to booking #{booking_id}.")

    def add_driver(self):
        print_title("ADD A NEW DRIVER")
        name = input("Driver's full name: ")
        phone = input("Phone number: ")
        email = input("Email: ")
        licence_number = input("Driving licence number: ")
        vehicle_reg = input("Vehicle registration number: ")
        username = input("Username: ")
        password = getpass("Password (min 6 characters): ")
        driver = self.run_action(self.system.add_driver, username, password, name, phone,
                                 email, licence_number, vehicle_reg)
        if driver:
            print(f"Driver '{driver.name}' added. They can now log in as '{driver.username}'.")


def main():
    try:
        system = TaxiSystem()
    except DatabaseError as e:
        print(e)
        return
    try:
        TextMenu(system).run()
    finally:
        system.close()


if __name__ == "__main__":
    main()
