"""
gui.py
------
The Tkinter (graphical) version of the Taxi Booking System.
Run it with:  python gui.py

The window shows one "screen" (a Frame) at a time: Login, Register, and a
dashboard for each role. All the real work is done by TaxiSystem, exactly
like the text menu, so the GUI only deals with buttons and tables.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta

import config
from database import DatabaseError
from models import Booking
from taxi_system import TaxiSystem
from validation import ValidationError


# ----------------------------------------------------------------------
# Helpers shared by every screen
# ----------------------------------------------------------------------
def safe_call(action, *args):
    """Run a TaxiSystem method and show a pop-up if something goes wrong."""
    try:
        return action(*args)
    except ValidationError as e:
        messagebox.showerror("Please check your input", str(e))
    except DatabaseError as e:
        messagebox.showerror("Database error", str(e))
    return None


def make_form_row(parent, row, label, show=None, width=30, column=0):
    """
    Put a label and a text box on one row of a grid and return the text box.
    column=1 puts the pair in a second column (used by wider forms).
    """
    ttk.Label(parent, text=label).grid(row=row, column=column * 2, sticky="w",
                                       pady=4, padx=(20 if column else 0, 8))
    entry = ttk.Entry(parent, width=width, show=show)
    entry.grid(row=row, column=column * 2 + 1, sticky="ew", pady=4)
    return entry


def set_entry(entry, text):
    entry.delete(0, tk.END)
    entry.insert(0, text)


class Table(ttk.Frame):
    """A Treeview with a scrollbar. Used for bookings, drivers and customers."""

    def __init__(self, parent, columns, widths, height=12):
        super().__init__(parent)
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=height,
                                 selectmode="browse")
        for col, width in zip(columns, widths):
            self.tree.heading(col, text=col)
            self.tree.column(col, width=width, anchor="w")
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def clear(self):
        self.tree.delete(*self.tree.get_children())

    def add_row(self, row_id, values):
        self.tree.insert("", tk.END, iid=str(row_id), values=values)

    def selected_id(self):
        """Return the id of the selected row as an int, or None."""
        selection = self.tree.selection()
        if not selection:
            return None
        return int(selection[0])


class BookingTable(Table):
    COLUMNS = ("ID", "Date", "Time", "Pickup", "Drop-off", "Customer", "Driver", "Status")
    WIDTHS = (40, 85, 50, 200, 200, 130, 130, 80)

    def __init__(self, parent, height=12):
        super().__init__(parent, self.COLUMNS, self.WIDTHS, height)

    def show_bookings(self, bookings):
        self.clear()
        for b in bookings:
            self.add_row(b.booking_id, (b.booking_id, b.date_text(), b.time_text(),
                                        b.pickup_location, b.dropoff_location,
                                        b.customer_name, b.driver_name, b.status))


class UserTable(Table):
    COLUMNS = ("ID", "Name", "Username", "Phone", "Email", "Details")
    WIDTHS = (40, 150, 100, 110, 180, 280)

    def __init__(self, parent, height=12):
        super().__init__(parent, self.COLUMNS, self.WIDTHS, height)

    def show_users(self, users):
        self.clear()
        for u in users:
            # u.details() gives the address for a customer and the licence and
            # vehicle for a driver - the same call works for every kind of user
            self.add_row(u.user_id, (u.user_id, u.name, u.username, u.phone,
                                     u.email, u.details()))


# ----------------------------------------------------------------------
# Main window
# ----------------------------------------------------------------------
class TaxiApp(tk.Tk):
    def __init__(self, system):
        super().__init__()
        self.system = system
        self.title("Taxi Booking System")
        self.geometry("1200x650")
        self.minsize(900, 550)

        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Title.TLabel", font=("Helvetica", 20, "bold"))
        style.configure("Header.TFrame", background="#1f4e79")
        style.configure("Header.TLabel", background="#1f4e79", foreground="white",
                        font=("Helvetica", 14, "bold"))
        style.configure("Treeview", rowheight=24)

        self.current_screen = None
        self.show_screen(LoginScreen)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def show_screen(self, screen_class, *args):
        """Remove the current screen and show a new one."""
        if self.current_screen is not None:
            self.current_screen.destroy()
        self.current_screen = screen_class(self, *args)
        self.current_screen.pack(fill="both", expand=True)

    def open_dashboard(self, user):
        """Same login for everyone; the role decides which dashboard opens."""
        dashboards = {"customer": CustomerScreen, "driver": DriverScreen,
                      "admin": AdminScreen}
        self.show_screen(dashboards[user.role], user)

    def on_close(self):
        self.system.close()
        self.destroy()


# ----------------------------------------------------------------------
# Login and Register screens
# ----------------------------------------------------------------------
class LoginScreen(ttk.Frame):
    def __init__(self, app):
        super().__init__(app, padding=40)
        self.app = app

        box = ttk.Frame(self)
        box.place(relx=0.5, rely=0.45, anchor="center")

        ttk.Label(box, text="Taxi Booking System", style="Title.TLabel").grid(
            row=0, column=0, columnspan=2, pady=(0, 20))
        self.username = make_form_row(box, 1, "Username")
        self.password = make_form_row(box, 2, "Password", show="*")

        ttk.Button(box, text="Login", command=self.login).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(15, 5))
        ttk.Button(box, text="New customer? Register here",
                   command=lambda: app.show_screen(RegisterScreen)).grid(
            row=4, column=0, columnspan=2, sticky="ew")

        ttk.Label(box, text="Demo logins: admin / admin123   driver1 / driver123",
                  foreground="grey").grid(row=5, column=0, columnspan=2, pady=(20, 0))

        self.username.focus()
        # Pressing Enter in the password box logs in
        self.password.bind("<Return>", lambda event: self.login())

    def login(self):
        user = safe_call(self.app.system.login, self.username.get(), self.password.get())
        if user:
            self.app.open_dashboard(user)


class RegisterScreen(ttk.Frame):
    def __init__(self, app):
        super().__init__(app, padding=40)
        self.app = app

        box = ttk.Frame(self)
        box.place(relx=0.5, rely=0.45, anchor="center")

        ttk.Label(box, text="Customer Registration", style="Title.TLabel").grid(
            row=0, column=0, columnspan=2, pady=(0, 20))
        self.name = make_form_row(box, 1, "Full name")
        self.address = make_form_row(box, 2, "Address")
        self.phone = make_form_row(box, 3, "Phone number")
        self.email = make_form_row(box, 4, "Email")
        self.username = make_form_row(box, 5, "Username")
        self.password = make_form_row(box, 6, "Password", show="*")
        self.confirm = make_form_row(box, 7, "Confirm password", show="*")

        ttk.Button(box, text="Register", command=self.register).grid(
            row=8, column=0, columnspan=2, sticky="ew", pady=(15, 5))
        ttk.Button(box, text="Back to login",
                   command=lambda: app.show_screen(LoginScreen)).grid(
            row=9, column=0, columnspan=2, sticky="ew")
        self.name.focus()

    def register(self):
        if self.password.get() != self.confirm.get():
            messagebox.showerror("Please check your input", "The passwords do not match.")
            return
        customer = safe_call(self.app.system.register_customer,
                             self.username.get(), self.password.get(), self.name.get(),
                             self.address.get(), self.phone.get(), self.email.get())
        if customer:
            messagebox.showinfo("Registered",
                                f"Welcome {customer.name}! You can now log in.")
            self.app.show_screen(LoginScreen)


# ----------------------------------------------------------------------
# Dashboards (one per role). They all share the same header + logout.
# ----------------------------------------------------------------------
class Dashboard(ttk.Frame):
    """Parent class for the three dashboards: draws the blue header bar."""

    def __init__(self, app, user, title):
        super().__init__(app)
        self.app = app
        self.system = app.system
        self.user = user

        header = ttk.Frame(self, style="Header.TFrame", padding=(15, 10))
        header.pack(fill="x")
        ttk.Label(header, text=f"{title}  -  {user.name}", style="Header.TLabel").pack(side="left")
        ttk.Button(header, text="Logout",
                   command=lambda: app.show_screen(LoginScreen)).pack(side="right")

        self.body = ttk.Frame(self, padding=15)
        self.body.pack(fill="both", expand=True)


class CustomerScreen(Dashboard):
    def __init__(self, app, user):
        super().__init__(app, user, "Customer Dashboard")

        # --- Left: booking form ---
        form = ttk.LabelFrame(self.body, text="Book / Update a Taxi", padding=12)
        form.pack(side="left", fill="y", padx=(0, 15))

        self.pickup = make_form_row(form, 0, "Pickup location", width=24)
        self.dropoff = make_form_row(form, 1, "Drop-off location", width=24)
        self.date = make_form_row(form, 2, "Date (YYYY-MM-DD)", width=24)
        self.time = make_form_row(form, 3, "Time (HH:MM)", width=24)

        ttk.Button(form, text="Book Taxi", command=self.book).grid(
            row=4, column=0, columnspan=2, sticky="ew", pady=(15, 4))
        ttk.Button(form, text="Update Selected Booking", command=self.update_booking).grid(
            row=5, column=0, columnspan=2, sticky="ew", pady=4)
        ttk.Button(form, text="Clear Form", command=self.clear_form).grid(
            row=6, column=0, columnspan=2, sticky="ew", pady=4)
        ttk.Label(form, text="Tip: click a booking in the table\nto load it into this form.",
                  foreground="grey").grid(row=7, column=0, columnspan=2, pady=(15, 0))

        # --- Right: my bookings ---
        right = ttk.LabelFrame(self.body, text="My Bookings", padding=12)
        right.pack(side="left", fill="both", expand=True)
        self.table = BookingTable(right)
        self.table.pack(fill="both", expand=True)
        self.table.tree.bind("<<TreeviewSelect>>", self.load_selected)
        ttk.Button(right, text="Cancel Selected Booking", command=self.cancel).pack(
            anchor="e", pady=(10, 0))

        self.clear_form()
        self.refresh()

    def refresh(self):
        self.table.show_bookings(self.system.get_customer_bookings(self.user.user_id))

    def clear_form(self):
        tomorrow = datetime.now() + timedelta(days=1)
        for entry in (self.pickup, self.dropoff):
            set_entry(entry, "")
        set_entry(self.date, tomorrow.strftime(config.DATE_FORMAT))
        set_entry(self.time, "09:00")
        self.table.tree.selection_remove(self.table.tree.selection())

    def load_selected(self, event=None):
        booking_id = self.table.selected_id()
        if booking_id is None:
            return
        booking = self.system.get_booking(booking_id)
        set_entry(self.pickup, booking.pickup_location)
        set_entry(self.dropoff, booking.dropoff_location)
        set_entry(self.date, booking.date_text())
        set_entry(self.time, booking.time_text())

    def form_values(self):
        return (self.pickup.get(), self.dropoff.get(), self.date.get(), self.time.get())

    def book(self):
        booking = safe_call(self.system.create_booking, self.user.user_id, *self.form_values())
        if booking:
            messagebox.showinfo("Booked", f"Booking #{booking.booking_id} created.\n"
                                          "An administrator will assign a driver soon.")
            self.clear_form()
            self.refresh()

    def update_booking(self):
        booking_id = self.table.selected_id()
        if booking_id is None:
            messagebox.showwarning("No booking selected", "Select a booking in the table first.")
            return
        message = safe_call(self.system.update_booking, self.user.user_id, booking_id,
                            *self.form_values())
        if message:
            messagebox.showinfo("Updated", message)
            self.refresh()

    def cancel(self):
        booking_id = self.table.selected_id()
        if booking_id is None:
            messagebox.showwarning("No booking selected", "Select a booking in the table first.")
            return
        if not messagebox.askyesno("Cancel booking", f"Cancel booking #{booking_id}?"):
            return
        if safe_call(self.system.cancel_booking, self.user.user_id, booking_id):
            messagebox.showinfo("Cancelled", f"Booking #{booking_id} has been cancelled.")
            self.clear_form()
            self.refresh()


class DriverScreen(Dashboard):
    def __init__(self, app, user):
        super().__init__(app, user, "Driver Dashboard")

        options = ttk.Frame(self.body)
        options.pack(fill="x", pady=(0, 10))
        self.show_all = tk.BooleanVar(value=False)
        ttk.Radiobutton(options, text="Upcoming trips", variable=self.show_all,
                        value=False, command=self.refresh).pack(side="left")
        ttk.Radiobutton(options, text="All my trips (history)", variable=self.show_all,
                        value=True, command=self.refresh).pack(side="left", padx=15)
        ttk.Button(options, text="Refresh", command=self.refresh).pack(side="right")

        self.table = BookingTable(self.body, height=15)
        self.table.pack(fill="both", expand=True)
        ttk.Button(self.body, text="Mark Selected Trip as Completed",
                   command=self.complete).pack(anchor="e", pady=(10, 0))
        self.refresh()

    def refresh(self):
        upcoming_only = not self.show_all.get()
        self.table.show_bookings(self.system.get_driver_trips(self.user.user_id, upcoming_only))

    def complete(self):
        booking_id = self.table.selected_id()
        if booking_id is None:
            messagebox.showwarning("No trip selected", "Select a trip in the table first.")
            return
        if safe_call(self.system.complete_trip, self.user.user_id, booking_id):
            messagebox.showinfo("Completed", f"Trip #{booking_id} marked as completed.")
            self.refresh()


class AdminScreen(Dashboard):
    def __init__(self, app, user):
        super().__init__(app, user, "Administrator Dashboard")

        tabs = ttk.Notebook(self.body)
        tabs.pack(fill="both", expand=True)

        self.bookings_tab = ttk.Frame(tabs, padding=10)
        self.drivers_tab = ttk.Frame(tabs, padding=10)
        self.customers_tab = ttk.Frame(tabs, padding=10)
        tabs.add(self.bookings_tab, text="Bookings")
        tabs.add(self.drivers_tab, text="Drivers")
        tabs.add(self.customers_tab, text="Customers")

        self.build_bookings_tab()
        self.build_drivers_tab()
        self.build_customers_tab()

    # ---------------- Bookings tab ----------------
    def build_bookings_tab(self):
        top = ttk.Frame(self.bookings_tab)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text="Show:").pack(side="left")
        self.status_filter = ttk.Combobox(
            top, state="readonly", width=12,
            values=["All", Booking.PENDING, Booking.ASSIGNED, Booking.COMPLETED,
                    Booking.CANCELLED])
        self.status_filter.current(0)
        self.status_filter.pack(side="left", padx=5)
        self.status_filter.bind("<<ComboboxSelected>>", lambda e: self.refresh_bookings())
        ttk.Button(top, text="Refresh", command=self.refresh_bookings).pack(side="right")

        self.booking_table = BookingTable(self.bookings_tab)
        self.booking_table.pack(fill="both", expand=True)
        self.booking_table.tree.bind("<<TreeviewSelect>>", self.load_free_drivers)

        assign = ttk.LabelFrame(self.bookings_tab, text="Assign a Driver", padding=10)
        assign.pack(fill="x", pady=(10, 0))
        self.assign_label = ttk.Label(assign, text="Select a booking above.")
        self.assign_label.pack(side="left")
        ttk.Button(assign, text="Assign Driver", command=self.assign).pack(side="right")
        self.driver_choice = ttk.Combobox(assign, state="readonly", width=30)
        self.driver_choice.pack(side="right", padx=8)
        ttk.Label(assign, text="Free drivers:").pack(side="right")
        self.free_drivers = []

        self.refresh_bookings()

    def refresh_bookings(self):
        status = self.status_filter.get()
        if status == "All":
            status = None
        self.booking_table.show_bookings(self.system.get_all_bookings(status))
        self.driver_choice.set("")
        self.driver_choice["values"] = []
        self.assign_label.config(text="Select a booking above.")

    def load_free_drivers(self, event=None):
        """When a booking is clicked, list only the drivers free at that time."""
        booking_id = self.booking_table.selected_id()
        if booking_id is None:
            return
        self.free_drivers = self.system.get_available_drivers(booking_id)
        self.driver_choice["values"] = [f"{d.user_id} - {d.name}" for d in self.free_drivers]
        self.driver_choice.set("")
        self.assign_label.config(
            text=f"Booking #{booking_id}: {len(self.free_drivers)} driver(s) free at that time")

    def assign(self):
        booking_id = self.booking_table.selected_id()
        index = self.driver_choice.current()
        if booking_id is None or index < 0:
            messagebox.showwarning("Missing choice", "Select a booking and a driver first.")
            return
        driver = safe_call(self.system.assign_driver, booking_id,
                           self.free_drivers[index].user_id, self.user.user_id)
        if driver:
            messagebox.showinfo("Driver assigned",
                                f"{driver.name} has been assigned to booking #{booking_id}.")
            self.refresh_bookings()

    # ---------------- Drivers tab ----------------
    def build_drivers_tab(self):
        self.driver_table = UserTable(self.drivers_tab, height=8)
        self.driver_table.pack(fill="both", expand=True)

        form = ttk.LabelFrame(self.drivers_tab, text="Add a New Driver", padding=10)
        form.pack(fill="x", pady=(10, 0))
        self.d_name = make_form_row(form, 0, "Full name")
        self.d_phone = make_form_row(form, 1, "Phone")
        self.d_email = make_form_row(form, 2, "Email")
        self.d_licence = make_form_row(form, 0, "Licence number", column=1)
        self.d_vehicle = make_form_row(form, 1, "Vehicle registration", column=1)
        self.d_username = make_form_row(form, 2, "Username", column=1)
        self.d_password = make_form_row(form, 3, "Password", show="*", column=1)
        ttk.Button(form, text="Add Driver", command=self.add_driver).grid(
            row=3, column=1, sticky="w", pady=(8, 0))

        self.refresh_drivers()

    def refresh_drivers(self):
        self.driver_table.show_users(self.system.get_drivers())

    def add_driver(self):
        driver = safe_call(self.system.add_driver, self.d_username.get(),
                           self.d_password.get(), self.d_name.get(),
                           self.d_phone.get(), self.d_email.get(),
                           self.d_licence.get(), self.d_vehicle.get())
        if driver:
            messagebox.showinfo("Driver added", f"{driver.name} can now log in as "
                                                f"'{driver.username}'.")
            for entry in (self.d_name, self.d_phone, self.d_email, self.d_licence,
                          self.d_vehicle, self.d_username, self.d_password):
                set_entry(entry, "")
            self.refresh_drivers()

    # ---------------- Customers tab ----------------
    def build_customers_tab(self):
        table = UserTable(self.customers_tab, height=15)
        table.pack(fill="both", expand=True)
        table.show_users(self.system.get_customers())


def main():
    try:
        system = TaxiSystem()
    except DatabaseError as e:
        # Show the error in a small window, since there is no terminal in a GUI app
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Cannot start", str(e))
        root.destroy()
        return
    app = TaxiApp(system)
    app.mainloop()


if __name__ == "__main__":
    main()
