# The text menu version of the Taxi Booking System.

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
    if len(bookings) == 0:
        print("No bookings to show.")
        return
    print(f"{'ID':<4} {'Date':<11} {'Time':<6} {'Pickup':<32} {'Drop-off':<32} "
          f"{'Customer':<18} {'Driver':<18} Status")
    print("-" * 135)
    for b in bookings:
        print(f"{b.booking_id:<4} {b.date_text():<11} {b.time_text():<6} "
              f"{b.pickup_location[:31]:<32} {b.dropoff_location[:31]:<32} "
              f"{b.customer_name[:17]:<18} {b.driver_name[:17]:<18} {b.status}")


def print_users(users):
    if len(users) == 0:
        print("No users to show.")
        return
    print(f"{'ID':<4} {'Name':<22} {'Username':<12} {'Phone':<14} {'Email':<28} Details")
    print("-" * 120)
    for u in users:
        print(f"{u.user_id:<4} {u.name[:21]:<22} {u.username[:11]:<12} {u.phone:<14} "
              f"{u.email[:27]:<28} {u.details()}")


# Keeps asking until the user types a whole number
def ask_number(prompt):
    while True:
        text = input(prompt).strip()
        if text.isdigit():
            return int(text)
        print("Please enter a number.")


# Asks for a value and keeps the old one if the user just presses Enter
def ask_with_default(prompt, old_value):
    text = input(f"{prompt} [{old_value}]: ")
    if text == "":
        return old_value
    return text


def get_active_bookings(system, customer):
    active = []
    for b in system.get_customer_bookings(customer.user_id):
        if b.is_active():
            active.append(b)
    return active


def login(system):
    print_title("LOGIN")
    username = input("Username: ")
    password = getpass("Password: ")
    try:
        user = system.login(username, password)
    except ValidationError as e:
        print("Error:", e)
        return

    print(f"\nWelcome, {user.name}!")
    if user.role == "customer":
        customer_menu(system, user)
    elif user.role == "driver":
        driver_menu(system, user)
    elif user.role == "admin":
        admin_menu(system, user)


def register(system):
    print_title("CUSTOMER REGISTRATION")
    name = input("Full name: ")
    address = input("Address: ")
    phone = input("Phone number: ")
    email = input("Email: ")
    username = input("Choose a username: ")
    password = getpass("Choose a password (min 6 characters): ")
    try:
        customer = system.register_customer(username, password, name, address, phone, email)
        print(f"Registration successful! You can now log in as '{customer.username}'.")
    except ValidationError as e:
        print("Error:", e)


def customer_menu(system, customer):
    while True:
        print_title(f"CUSTOMER MENU - {customer.name}")
        print("1. Book a taxi")
        print("2. View my bookings")
        print("3. Update a booking")
        print("4. Cancel a booking")
        print("5. Logout")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            book_taxi(system, customer)
        elif choice == "2":
            print_bookings(system.get_customer_bookings(customer.user_id))
        elif choice == "3":
            update_booking(system, customer)
        elif choice == "4":
            cancel_booking(system, customer)
        elif choice == "5":
            break
        else:
            print("Invalid option, please try again.")


def book_taxi(system, customer):
    print_title("BOOK A TAXI")
    pickup = input("Pickup location: ")
    dropoff = input("Drop-off location: ")
    date_text = input("Date (YYYY-MM-DD): ")
    time_text = input("Time (HH:MM, 24 hour): ")
    try:
        booking = system.create_booking(customer.user_id, pickup, dropoff, date_text, time_text)
        print(f"Booking #{booking.booking_id} created. "
              "An administrator will assign a driver soon.")
    except ValidationError as e:
        print("Error:", e)


def update_booking(system, customer):
    print_title("UPDATE A BOOKING")
    active = get_active_bookings(system, customer)
    print_bookings(active)
    if len(active) == 0:
        return

    booking_id = ask_number("Enter the ID of the booking to update: ")
    booking = system.get_booking(booking_id)
    if booking is None or booking.customer_id != customer.user_id:
        print("You don't have a booking with that ID.")
        return

    print("Press Enter to keep the current value.")
    pickup = ask_with_default("Pickup location", booking.pickup_location)
    dropoff = ask_with_default("Drop-off location", booking.dropoff_location)
    date_text = ask_with_default("Date", booking.date_text())
    time_text = ask_with_default("Time", booking.time_text())
    try:
        message = system.update_booking(customer.user_id, booking_id, pickup, dropoff,
                                        date_text, time_text)
        print(message)
    except ValidationError as e:
        print("Error:", e)


def cancel_booking(system, customer):
    print_title("CANCEL A BOOKING")
    active = get_active_bookings(system, customer)
    print_bookings(active)
    if len(active) == 0:
        return

    booking_id = ask_number("Enter the ID of the booking to cancel: ")
    confirm = input(f"Are you sure you want to cancel booking #{booking_id}? (y/n): ")
    if confirm.strip().lower() != "y":
        print("Cancel aborted.")
        return
    try:
        system.cancel_booking(customer.user_id, booking_id)
        print(f"Booking #{booking_id} has been cancelled.")
    except ValidationError as e:
        print("Error:", e)


def driver_menu(system, driver):
    while True:
        print_title(f"DRIVER MENU - {driver.name}")
        print("1. View my upcoming trips")
        print("2. View all my trips (history)")
        print("3. Mark a trip as completed")
        print("4. Logout")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            print_bookings(system.get_driver_trips(driver.user_id, True))
        elif choice == "2":
            print_bookings(system.get_driver_trips(driver.user_id, False))
        elif choice == "3":
            complete_trip(system, driver)
        elif choice == "4":
            break
        else:
            print("Invalid option, please try again.")


def complete_trip(system, driver):
    trips = []
    for trip in system.get_driver_trips(driver.user_id, False):
        if trip.status == Booking.ASSIGNED:
            trips.append(trip)
    print_bookings(trips)
    if len(trips) == 0:
        return

    booking_id = ask_number("Enter the trip ID you completed: ")
    try:
        system.complete_trip(driver.user_id, booking_id)
        print(f"Trip #{booking_id} marked as completed.")
    except ValidationError as e:
        print("Error:", e)


def admin_menu(system, admin):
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
            print_bookings(system.get_all_bookings())
        elif choice == "2":
            print_bookings(system.get_all_bookings(Booking.PENDING))
        elif choice == "3":
            assign_driver(system, admin)
        elif choice == "4":
            print_users(system.get_drivers())
        elif choice == "5":
            add_driver(system)
        elif choice == "6":
            print_users(system.get_customers())
        elif choice == "7":
            break
        else:
            print("Invalid option, please try again.")


def assign_driver(system, admin):
    print_title("ASSIGN A DRIVER")
    pending = system.get_all_bookings(Booking.PENDING)
    print_bookings(pending)
    if len(pending) == 0:
        return

    booking_id = ask_number("Enter the booking ID: ")
    free_drivers = system.get_available_drivers(booking_id)
    if len(free_drivers) == 0:
        print("No drivers are free at that time (or the booking ID is wrong).")
        return

    print("\nDrivers free at that time:")
    print_users(free_drivers)
    driver_id = ask_number("Enter the driver ID: ")
    try:
        driver = system.assign_driver(booking_id, driver_id, admin.user_id)
        print(f"{driver.name} has been assigned to booking #{booking_id}.")
    except ValidationError as e:
        print("Error:", e)


def add_driver(system):
    print_title("ADD A NEW DRIVER")
    name = input("Driver's full name: ")
    phone = input("Phone number: ")
    email = input("Email: ")
    licence_number = input("Driving licence number: ")
    vehicle_reg = input("Vehicle registration number: ")
    username = input("Username: ")
    password = getpass("Password (min 6 characters): ")
    try:
        driver = system.add_driver(username, password, name, phone, email,
                                   licence_number, vehicle_reg)
        print(f"Driver '{driver.name}' added. They can now log in as '{driver.username}'.")
    except ValidationError as e:
        print("Error:", e)


def main():
    try:
        system = TaxiSystem()
    except DatabaseError as e:
        print(e)
        return

    while True:
        print_title("TAXI BOOKING SYSTEM")
        print("1. Login")
        print("2. Register as a new customer")
        print("3. Exit")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            login(system)
        elif choice == "2":
            register(system)
        elif choice == "3":
            print("Goodbye! All data has been saved.")
            break
        else:
            print("Invalid option, please try again.")

    system.close()


if __name__ == "__main__":
    main()
