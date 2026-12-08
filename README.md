# Taxi Booking System

This is my taxi booking system made in Python. It has three types of users:
customers, drivers and an admin. The data is saved in a MySQL database.

## Files

- `main.py` - run this to start the program
- `cli.py` - the text menu
- `gui.py` - the window version (made with Tkinter)
- `taxi_system.py` - the main code for booking, login, assigning drivers etc.
- `models.py` - the classes (User, Customer, Driver, Admin, Booking)
- `database.py` - connects to MySQL and makes the tables
- `validation.py` - checks the user input is correct
- `config.py` - database settings
- `test_taxi_system.py` - the tests
- `test_evidence/` - saved results of my tests

## How to run it

Make sure MySQL is running, then:

```bash
pip install -r requirements.txt
python main.py
```

Choose 1 for the text menu or 2 for the window.

## Logins

- Admin: `admin` / `admin123`
- Driver: `driver1` / `driver123`
- Driver: `driver2` / `driver123`

Customers can make their own account with Register.

## What it can do

- Customers can register, book a taxi, see their bookings, change a booking and cancel a booking.
- Drivers can see their trips and mark a trip as done.
- The admin can see all bookings, give a booking to a driver and add new drivers.
- A driver can't be given two trips at the same time. Every trip counts as 1 hour.

## Tests

```bash
python -m unittest -v test_taxi_system
```

The tests use a different database (`taxi_booking_test`) so the real data is not changed.
