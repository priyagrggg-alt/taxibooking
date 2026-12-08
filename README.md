# Taxi Booking System

A Python taxi booking system for customers, drivers and administrators.

* **Backend:** plain Python classes (`taxi_system.py`, `models.py`, `validation.py`)
* **Database:** MySQL, accessed with PyMySQL (`database.py`). Five tables, normalised to 3NF
* **Interfaces:** a text menu (`cli.py`) and a Tkinter GUI (`gui.py`). Both use the same backend.

## Project files

| File | What it does |
|------|--------------|
| `main.py` | Starts the program and asks: text menu or GUI |
| `config.py` | Database login details and settings (edit this first) |
| `database.py` | Connects to MySQL, creates the five tables, runs queries and transactions |
| `models.py` | `User`, `Customer`, `Driver`, `Admin` and `Booking` classes |
| `validation.py` | Checks user input (email, phone, date, time, ...) |
| `taxi_system.py` | All the system's rules: register, login, book, update, cancel, assign driver, overlap check |
| `cli.py` | Text-based menu |
| `gui.py` | Tkinter graphical interface |
| `test_taxi_system.py` | 29 automated tests |
| `schema.sql` | The table design, for reference (the program creates the tables itself) |
| `diagrams/` | UML use case, activity and class diagrams, and the ERD (PlantUML source + PNG images) |
| `seed_demo_data.py` | Adds example customers and bookings for a demo |
| `test_evidence/` | Saved output of the automated tests and a full text-menu test transcript |

## Setup (macOS)

1. **Install and start MySQL**
   ```bash
   brew install mysql
   brew services start mysql
   ```
   A new Homebrew MySQL has user `root` with **no password**, which matches `config.py`.
   If your MySQL root user has a password, put it in `DB_PASSWORD` in `config.py`.

2. **Make sure Python has Tkinter** (needed only for the GUI)
   ```bash
   brew install python-tk@3.14
   ```

3. **Install the Python packages**
   ```bash
   cd ~/Desktop/taxibooking
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. **Run it**
   ```bash
   python main.py         # asks which version
   python main.py --cli   # text menu
   python main.py --gui   # Tkinter window
   ```

The database `taxi_booking` and its tables are created automatically the first time you run the program.

## Default logins

| Role | Username | Password |
|------|----------|----------|
| Administrator | `admin` | `admin123` |
| Driver | `driver1` | `driver123` |
| Driver | `driver2` | `driver123` |

Customers create their own accounts with "Register".

## Running the tests

```bash
python -m unittest -v test_taxi_system
```

The tests use a separate database called `taxi_booking_test`, so your real data is never changed.

## How the main rules work

* **Login:** one `login()` method for all three roles. It returns a `Customer`, `Driver` or `Admin` object, and the role decides which menu opens.
* **Booking status:** `Pending` (no driver yet), then `Assigned`, then `Completed`. A customer can also set it to `Cancelled`.
* **No overlapping trips:** every trip is assumed to last `TRIP_DURATION_MINUTES` (60, set in `config.py`). Two trips overlap when each one starts before the other ends. Before assigning, `find_clash()` checks the driver's other assigned trips. The admin is only shown drivers who are free at that time.
* **Updating a booking:** if a customer moves an assigned trip to a time when their driver is busy, the driver is removed and the booking goes back to `Pending` so the admin can choose again.
* **Saving data:** every change is written to MySQL straight away (autocommit), so the data is kept when the program closes and is loaded again when it starts.
* **All-or-nothing saves:** registering a user writes to two tables (`users` + `customers`/`drivers`), and assigning a driver writes to `driver_assignments` and `bookings`. Each of these runs in a transaction, so if one part fails nothing is saved.

## Database design (3NF)

| Table | Holds | Keys |
|-------|-------|------|
| `users` | Details every account has: username, password hash, role, name, phone, email | PK `user_id` |
| `customers` | Details only customers have: address | PK/FK `customer_id` -> `users` |
| `drivers` | Details only drivers have: licence number, vehicle registration (both unique) | PK/FK `driver_id` -> `users` |
| `bookings` | One trip: pickup, drop-off, date/time, status | PK `booking_id`, FK `customer_id` -> `customers` |
| `driver_assignments` | Which driver an admin gave a booking, and when | PK `assignment_id`, FK `booking_id` (unique) -> `bookings`, `driver_id` -> `drivers`, `assigned_by` -> `users` |

The ERD is in `diagrams/erd.png`.
