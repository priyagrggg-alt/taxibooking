from datetime import timedelta

import config


class User:
    role = "user"

    def __init__(self, user_id, username, name, phone, email):
        self.user_id = user_id
        self.username = username
        self.name = name
        self.phone = phone
        self.email = email

    def details(self):
        return ""

    def __str__(self):
        return f"{self.name} ({self.role})"

    @staticmethod
    def from_row(row):
        common = (row["user_id"], row["username"], row["name"], row["phone"], row["email"])
        if row["role"] == "customer":
            return Customer(*common, address=row.get("address"))
        if row["role"] == "driver":
            return Driver(*common, licence_number=row.get("licence_number"),
                          vehicle_reg=row.get("vehicle_reg"))
        return Admin(*common)


class Customer(User):
    role = "customer"

    def __init__(self, user_id, username, name, phone, email, address=None):
        super().__init__(user_id, username, name, phone, email)
        self.address = address

    def details(self):
        return self.address or ""


class Driver(User):
    role = "driver"

    def __init__(self, user_id, username, name, phone, email,
                 licence_number=None, vehicle_reg=None):
        super().__init__(user_id, username, name, phone, email)
        self.licence_number = licence_number
        self.vehicle_reg = vehicle_reg

    def details(self):
        return f"Licence {self.licence_number}, Vehicle {self.vehicle_reg}"


class Admin(User):
    role = "admin"

    def details(self):
        return "Administrator"


class Booking:
    PENDING = "Pending"
    ASSIGNED = "Assigned"
    COMPLETED = "Completed"
    CANCELLED = "Cancelled"

    def __init__(self, booking_id, customer_id, pickup_location, dropoff_location,
                 pickup_datetime, status=PENDING, driver_id=None,
                 customer_name="", driver_name=""):
        self.booking_id = booking_id
        self.customer_id = customer_id
        self.driver_id = driver_id
        self.pickup_location = pickup_location
        self.dropoff_location = dropoff_location
        self.pickup_datetime = pickup_datetime
        self.status = status
        self.customer_name = customer_name
        self.driver_name = driver_name or "Not assigned"

    @staticmethod
    def from_row(row):
        return Booking(row["booking_id"], row["customer_id"],
                       row["pickup_location"], row["dropoff_location"],
                       row["pickup_datetime"], row["status"], row.get("driver_id"),
                       row.get("customer_name", ""), row.get("driver_name", ""))

    def end_datetime(self):
        return self.pickup_datetime + timedelta(minutes=config.TRIP_DURATION_MINUTES)

    def overlaps(self, other):
        return (self.pickup_datetime < other.end_datetime()
                and other.pickup_datetime < self.end_datetime())

    def is_active(self):
        return self.status in (Booking.PENDING, Booking.ASSIGNED)

    def date_text(self):
        return self.pickup_datetime.strftime(config.DATE_FORMAT)

    def time_text(self):
        return self.pickup_datetime.strftime(config.TIME_FORMAT)

    def __str__(self):
        return (f"#{self.booking_id}: {self.pickup_location} -> {self.dropoff_location} "
                f"on {self.date_text()} at {self.time_text()} [{self.status}]")
