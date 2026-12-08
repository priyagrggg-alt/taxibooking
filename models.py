# The classes for users and bookings.

from datetime import timedelta

import config


# Parent class for every kind of user
class User:
    def __init__(self, user_id, username, name, phone, email):
        self.user_id = user_id
        self.username = username
        self.name = name
        self.phone = phone
        self.email = email
        self.role = "user"

    # Each child class gives its own details (polymorphism)
    def details(self):
        return ""

    def __str__(self):
        return f"{self.name} ({self.role})"


class Customer(User):
    def __init__(self, user_id, username, name, phone, email, address):
        super().__init__(user_id, username, name, phone, email)
        self.role = "customer"
        self.address = address

    def details(self):
        return self.address


class Driver(User):
    def __init__(self, user_id, username, name, phone, email, licence_number, vehicle_reg):
        super().__init__(user_id, username, name, phone, email)
        self.role = "driver"
        self.licence_number = licence_number
        self.vehicle_reg = vehicle_reg

    def details(self):
        return f"Licence {self.licence_number}, Vehicle {self.vehicle_reg}"


class Admin(User):
    def __init__(self, user_id, username, name, phone, email):
        super().__init__(user_id, username, name, phone, email)
        self.role = "admin"

    def details(self):
        return "Administrator"


class Booking:
    PENDING = "Pending"
    ASSIGNED = "Assigned"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"

    def __init__(self, booking_id, customer_id, pickup_location, dropoff_location,
                 pickup_datetime, status, driver_id, customer_name, driver_name):
        self.booking_id = booking_id
        self.customer_id = customer_id
        self.pickup_location = pickup_location
        self.dropoff_location = dropoff_location
        self.pickup_datetime = pickup_datetime
        self.status = status
        self.driver_id = driver_id
        self.customer_name = customer_name
        if driver_name is None:
            self.driver_name = "Not assigned"
        else:
            self.driver_name = driver_name

    def end_datetime(self):
        return self.pickup_datetime + timedelta(minutes=config.TRIP_DURATION_MINUTES)

    # Two trips overlap if each one starts before the other one ends
    def overlaps(self, other):
        if self.pickup_datetime < other.end_datetime() and other.pickup_datetime < self.end_datetime():
            return True
        return False

    # Only Pending or Assigned bookings can still be changed
    def is_active(self):
        if self.status == Booking.PENDING or self.status == Booking.ASSIGNED:
            return True
        return False

    def date_text(self):
        return self.pickup_datetime.strftime(config.DATE_FORMAT)

    def time_text(self):
        return self.pickup_datetime.strftime(config.TIME_FORMAT)

    def __str__(self):
        return (f"#{self.booking_id}: {self.pickup_location} -> {self.dropoff_location} "
                f"on {self.date_text()} at {self.time_text()} [{self.status}]")


# Makes the right kind of user object from a database row
def make_user(row):
    if row["role"] == "customer":
        return Customer(row["user_id"], row["username"], row["name"], row["phone"],
                        row["email"], row["address"])
    if row["role"] == "driver":
        return Driver(row["user_id"], row["username"], row["name"], row["phone"],
                      row["email"], row["licence_number"], row["vehicle_reg"])
    return Admin(row["user_id"], row["username"], row["name"], row["phone"], row["email"])


def make_booking(row):
    return Booking(row["booking_id"], row["customer_id"], row["pickup_location"],
                   row["dropoff_location"], row["pickup_datetime"], row["status"],
                   row["driver_id"], row["customer_name"], row["driver_name"])
