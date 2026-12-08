# The Tkinter (window) version of the Taxi Booking System.

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta

import config
from database import DatabaseError
from models import Booking
from taxi_system import TaxiSystem
from validation import ValidationError

BOOKING_COLUMNS = ["ID", "Date", "Time", "Pickup", "Drop-off", "Customer", "Driver", "Status"]
BOOKING_WIDTHS = [40, 85, 50, 200, 200, 130, 130, 80]
USER_COLUMNS = ["ID", "Name", "Username", "Phone", "Email", "Details"]
USER_WIDTHS = [40, 150, 100, 110, 180, 280]


def show_error(error):
    messagebox.showerror("Error", str(error))


# Puts a label and a text box on one row and gives back the text box
def add_entry(parent, row, label, column=0, show=None, width=30):
    ttk.Label(parent, text=label).grid(row=row, column=column, sticky="w", padx=8, pady=4)
    entry = ttk.Entry(parent, width=width, show=show)
    entry.grid(row=row, column=column + 1, sticky="ew", pady=4)
    return entry


def set_entry(entry, text):
    entry.delete(0, tk.END)
    entry.insert(0, text)


def make_table(parent, columns, widths, height=12):
    table = ttk.Treeview(parent, columns=columns, show="headings", height=height,
                         selectmode="browse")
    for i in range(len(columns)):
        table.heading(columns[i], text=columns[i])
        table.column(columns[i], width=widths[i], anchor="w")
    return table


def clear_table(table):
    for row in table.get_children():
        table.delete(row)


def show_bookings(table, bookings):
    clear_table(table)
    for b in bookings:
        table.insert("", tk.END, iid=str(b.booking_id),
                     values=(b.booking_id, b.date_text(), b.time_text(), b.pickup_location,
                             b.dropoff_location, b.customer_name, b.driver_name, b.status))


def show_users(table, users):
    clear_table(table)
    for u in users:
        table.insert("", tk.END, iid=str(u.user_id),
                     values=(u.user_id, u.name, u.username, u.phone, u.email, u.details()))


# Gives back the id of the selected row, or None if nothing is selected
def selected_id(table):
    selection = table.selection()
    if len(selection) == 0:
        return None
    return int(selection[0])


class TaxiApp(tk.Tk):
    def __init__(self, system):
        super().__init__()
        self.system = system
        self.title("Taxi Booking System")
        self.geometry("1200x650")

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Title.TLabel", font=("Helvetica", 20, "bold"))
        style.configure("Treeview", rowheight=24)

        self.screen = None
        self.show_login()
        self.protocol("WM_DELETE_WINDOW", self.close)

    # Removes the old screen and shows the new one
    def change_screen(self, new_screen):
        if self.screen is not None:
            self.screen.destroy()
        self.screen = new_screen
        self.screen.pack(fill="both", expand=True)

    def show_login(self):
        self.change_screen(LoginScreen(self))

    def show_register(self):
        self.change_screen(RegisterScreen(self))

    def show_dashboard(self, user):
        if user.role == "customer":
            self.change_screen(CustomerScreen(self, user))
        elif user.role == "driver":
            self.change_screen(DriverScreen(self, user))
        else:
            self.change_screen(AdminScreen(self, user))

    def close(self):
        self.system.close()
        self.destroy()


class LoginScreen(ttk.Frame):
    def __init__(self, app):
        super().__init__(app, padding=40)
        self.app = app

        box = ttk.Frame(self)
        box.place(relx=0.5, rely=0.45, anchor="center")

        ttk.Label(box, text="Taxi Booking System", style="Title.TLabel").grid(
            row=0, column=0, columnspan=2, pady=20)
        self.username = add_entry(box, 1, "Username")
        self.password = add_entry(box, 2, "Password", show="*")

        ttk.Button(box, text="Login", command=self.login).grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=10)
        ttk.Button(box, text="New customer? Register here", command=app.show_register).grid(
            row=4, column=0, columnspan=2, sticky="ew")
        ttk.Label(box, text="Demo logins: admin / admin123   driver1 / driver123",
                  foreground="grey").grid(row=5, column=0, columnspan=2, pady=20)

        self.username.focus()
        self.password.bind("<Return>", self.login)

    def login(self, event=None):
        try:
            user = self.app.system.login(self.username.get(), self.password.get())
            self.app.show_dashboard(user)
        except ValidationError as e:
            show_error(e)


class RegisterScreen(ttk.Frame):
    def __init__(self, app):
        super().__init__(app, padding=40)
        self.app = app

        box = ttk.Frame(self)
        box.place(relx=0.5, rely=0.45, anchor="center")

        ttk.Label(box, text="Customer Registration", style="Title.TLabel").grid(
            row=0, column=0, columnspan=2, pady=20)
        self.name = add_entry(box, 1, "Full name")
        self.address = add_entry(box, 2, "Address")
        self.phone = add_entry(box, 3, "Phone number")
        self.email = add_entry(box, 4, "Email")
        self.username = add_entry(box, 5, "Username")
        self.password = add_entry(box, 6, "Password", show="*")
        self.confirm = add_entry(box, 7, "Confirm password", show="*")

        ttk.Button(box, text="Register", command=self.register).grid(
            row=8, column=0, columnspan=2, sticky="ew", pady=10)
        ttk.Button(box, text="Back to login", command=app.show_login).grid(
            row=9, column=0, columnspan=2, sticky="ew")
        self.name.focus()

    def register(self):
        if self.password.get() != self.confirm.get():
            show_error("The passwords do not match.")
            return
        try:
            customer = self.app.system.register_customer(
                self.username.get(), self.password.get(), self.name.get(),
                self.address.get(), self.phone.get(), self.email.get())
        except ValidationError as e:
            show_error(e)
            return
        messagebox.showinfo("Registered", f"Welcome {customer.name}! You can now log in.")
        self.app.show_login()


# Parent class for the three dashboards. It makes the top bar with the Logout button.
class Dashboard(ttk.Frame):
    def __init__(self, app, user, title):
        super().__init__(app)
        self.app = app
        self.system = app.system
        self.user = user

        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        ttk.Label(top, text=f"{title}  -  {user.name}", font=("Helvetica", 14, "bold")).pack(side="left")
        ttk.Button(top, text="Logout", command=app.show_login).pack(side="right")

        self.body = ttk.Frame(self, padding=15)
        self.body.pack(fill="both", expand=True)


class CustomerScreen(Dashboard):
    def __init__(self, app, user):
        super().__init__(app, user, "Customer Dashboard")

        form = ttk.LabelFrame(self.body, text="Book / Update a Taxi", padding=12)
        form.pack(side="left", fill="y", padx=10)
        self.pickup = add_entry(form, 0, "Pickup location", width=24)
        self.dropoff = add_entry(form, 1, "Drop-off location", width=24)
        self.date = add_entry(form, 2, "Date (YYYY-MM-DD)", width=24)
        self.time = add_entry(form, 3, "Time (HH:MM)", width=24)

        ttk.Button(form, text="Book Taxi", command=self.book).grid(
            row=4, column=0, columnspan=2, sticky="ew", pady=4)
        ttk.Button(form, text="Update Selected Booking", command=self.update_booking).grid(
            row=5, column=0, columnspan=2, sticky="ew", pady=4)
        ttk.Button(form, text="Clear Form", command=self.clear_form).grid(
            row=6, column=0, columnspan=2, sticky="ew", pady=4)
        ttk.Label(form, text="Tip: click a booking in the table\nto load it into this form.",
                  foreground="grey").grid(row=7, column=0, columnspan=2, pady=15)

        right = ttk.LabelFrame(self.body, text="My Bookings", padding=12)
        right.pack(side="left", fill="both", expand=True)
        self.table = make_table(right, BOOKING_COLUMNS, BOOKING_WIDTHS)
        self.table.pack(fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.load_selected)
        ttk.Button(right, text="Cancel Selected Booking", command=self.cancel).pack(
            anchor="e", pady=10)

        self.clear_form()
        self.refresh()

    def refresh(self):
        show_bookings(self.table, self.system.get_customer_bookings(self.user.user_id))

    def clear_form(self):
        tomorrow = datetime.now() + timedelta(days=1)
        set_entry(self.pickup, "")
        set_entry(self.dropoff, "")
        set_entry(self.date, tomorrow.strftime(config.DATE_FORMAT))
        set_entry(self.time, "09:00")
        self.table.selection_remove(self.table.selection())

    # Fills the form with the booking that was clicked
    def load_selected(self, event=None):
        booking_id = selected_id(self.table)
        if booking_id is None:
            return
        booking = self.system.get_booking(booking_id)
        set_entry(self.pickup, booking.pickup_location)
        set_entry(self.dropoff, booking.dropoff_location)
        set_entry(self.date, booking.date_text())
        set_entry(self.time, booking.time_text())

    def book(self):
        try:
            booking = self.system.create_booking(self.user.user_id, self.pickup.get(),
                                                 self.dropoff.get(), self.date.get(),
                                                 self.time.get())
        except ValidationError as e:
            show_error(e)
            return
        messagebox.showinfo("Booked", f"Booking #{booking.booking_id} created.\n"
                                      "An administrator will assign a driver soon.")
        self.clear_form()
        self.refresh()

    def update_booking(self):
        booking_id = selected_id(self.table)
        if booking_id is None:
            messagebox.showwarning("No booking selected", "Select a booking in the table first.")
            return
        try:
            message = self.system.update_booking(self.user.user_id, booking_id,
                                                 self.pickup.get(), self.dropoff.get(),
                                                 self.date.get(), self.time.get())
        except ValidationError as e:
            show_error(e)
            return
        messagebox.showinfo("Updated", message)
        self.refresh()

    def cancel(self):
        booking_id = selected_id(self.table)
        if booking_id is None:
            messagebox.showwarning("No booking selected", "Select a booking in the table first.")
            return
        if not messagebox.askyesno("Cancel booking", f"Cancel booking #{booking_id}?"):
            return
        try:
            self.system.cancel_booking(self.user.user_id, booking_id)
        except ValidationError as e:
            show_error(e)
            return
        messagebox.showinfo("Cancelled", f"Booking #{booking_id} has been cancelled.")
        self.clear_form()
        self.refresh()


class DriverScreen(Dashboard):
    def __init__(self, app, user):
        super().__init__(app, user, "Driver Dashboard")

        options = ttk.Frame(self.body)
        options.pack(fill="x", pady=10)
        self.show_all = tk.BooleanVar(value=False)
        ttk.Radiobutton(options, text="Upcoming trips", variable=self.show_all,
                        value=False, command=self.refresh).pack(side="left")
        ttk.Radiobutton(options, text="All my trips (history)", variable=self.show_all,
                        value=True, command=self.refresh).pack(side="left", padx=15)
        ttk.Button(options, text="Refresh", command=self.refresh).pack(side="right")

        self.table = make_table(self.body, BOOKING_COLUMNS, BOOKING_WIDTHS, 15)
        self.table.pack(fill="both", expand=True)
        ttk.Button(self.body, text="Mark Selected Trip as Completed",
                   command=self.complete).pack(anchor="e", pady=10)
        self.refresh()

    def refresh(self):
        if self.show_all.get():
            trips = self.system.get_driver_trips(self.user.user_id, False)
        else:
            trips = self.system.get_driver_trips(self.user.user_id, True)
        show_bookings(self.table, trips)

    def complete(self):
        booking_id = selected_id(self.table)
        if booking_id is None:
            messagebox.showwarning("No trip selected", "Select a trip in the table first.")
            return
        try:
            self.system.complete_trip(self.user.user_id, booking_id)
        except ValidationError as e:
            show_error(e)
            return
        messagebox.showinfo("Completed", f"Trip #{booking_id} marked as completed.")
        self.refresh()


class AdminScreen(Dashboard):
    def __init__(self, app, user):
        super().__init__(app, user, "Administrator Dashboard")

        tabs = ttk.Notebook(self.body)
        tabs.pack(fill="both", expand=True)
        bookings_tab = ttk.Frame(tabs, padding=10)
        drivers_tab = ttk.Frame(tabs, padding=10)
        customers_tab = ttk.Frame(tabs, padding=10)
        tabs.add(bookings_tab, text="Bookings")
        tabs.add(drivers_tab, text="Drivers")
        tabs.add(customers_tab, text="Customers")

        self.make_bookings_tab(bookings_tab)
        self.make_drivers_tab(drivers_tab)
        self.make_customers_tab(customers_tab)

    def make_bookings_tab(self, tab):
        top = ttk.Frame(tab)
        top.pack(fill="x", pady=8)
        ttk.Label(top, text="Show:").pack(side="left")
        self.status_filter = ttk.Combobox(top, state="readonly", width=12,
                                          values=["All", Booking.PENDING, Booking.ASSIGNED,
                                                  Booking.COMPLETED, Booking.CANCELLED])
        self.status_filter.current(0)
        self.status_filter.pack(side="left", padx=5)
        self.status_filter.bind("<<ComboboxSelected>>", self.refresh_bookings)
        ttk.Button(top, text="Refresh", command=self.refresh_bookings).pack(side="right")

        self.booking_table = make_table(tab, BOOKING_COLUMNS, BOOKING_WIDTHS)
        self.booking_table.pack(fill="both", expand=True)
        self.booking_table.bind("<<TreeviewSelect>>", self.load_free_drivers)

        assign_box = ttk.LabelFrame(tab, text="Assign a Driver", padding=10)
        assign_box.pack(fill="x", pady=10)
        self.assign_label = ttk.Label(assign_box, text="Select a booking above.")
        self.assign_label.pack(side="left")
        ttk.Button(assign_box, text="Assign Driver", command=self.assign).pack(side="right")
        self.driver_choice = ttk.Combobox(assign_box, state="readonly", width=30)
        self.driver_choice.pack(side="right", padx=8)
        ttk.Label(assign_box, text="Free drivers:").pack(side="right")
        self.free_drivers = []

        self.refresh_bookings()

    def refresh_bookings(self, event=None):
        status = self.status_filter.get()
        if status == "All":
            bookings = self.system.get_all_bookings()
        else:
            bookings = self.system.get_all_bookings(status)
        show_bookings(self.booking_table, bookings)
        self.driver_choice.set("")
        self.driver_choice["values"] = []
        self.assign_label.config(text="Select a booking above.")

    # When a booking is clicked, only the drivers free at that time are listed
    def load_free_drivers(self, event=None):
        booking_id = selected_id(self.booking_table)
        if booking_id is None:
            return
        self.free_drivers = self.system.get_available_drivers(booking_id)
        names = []
        for d in self.free_drivers:
            names.append(f"{d.user_id} - {d.name}")
        self.driver_choice["values"] = names
        self.driver_choice.set("")
        self.assign_label.config(
            text=f"Booking #{booking_id}: {len(self.free_drivers)} driver(s) free at that time")

    def assign(self):
        booking_id = selected_id(self.booking_table)
        index = self.driver_choice.current()
        if booking_id is None or index < 0:
            messagebox.showwarning("Missing choice", "Select a booking and a driver first.")
            return
        driver_id = self.free_drivers[index].user_id
        try:
            driver = self.system.assign_driver(booking_id, driver_id, self.user.user_id)
        except ValidationError as e:
            show_error(e)
            return
        messagebox.showinfo("Driver assigned",
                            f"{driver.name} has been assigned to booking #{booking_id}.")
        self.refresh_bookings()

    def make_drivers_tab(self, tab):
        self.driver_table = make_table(tab, USER_COLUMNS, USER_WIDTHS, 8)
        self.driver_table.pack(fill="both", expand=True)

        form = ttk.LabelFrame(tab, text="Add a New Driver", padding=10)
        form.pack(fill="x", pady=10)
        self.d_name = add_entry(form, 0, "Full name")
        self.d_phone = add_entry(form, 1, "Phone")
        self.d_email = add_entry(form, 2, "Email")
        self.d_licence = add_entry(form, 0, "Licence number", column=2)
        self.d_vehicle = add_entry(form, 1, "Vehicle registration", column=2)
        self.d_username = add_entry(form, 2, "Username", column=2)
        self.d_password = add_entry(form, 3, "Password", column=2, show="*")
        ttk.Button(form, text="Add Driver", command=self.add_driver).grid(
            row=3, column=1, sticky="w", pady=8)

        show_users(self.driver_table, self.system.get_drivers())

    def add_driver(self):
        try:
            driver = self.system.add_driver(self.d_username.get(), self.d_password.get(),
                                            self.d_name.get(), self.d_phone.get(),
                                            self.d_email.get(), self.d_licence.get(),
                                            self.d_vehicle.get())
        except ValidationError as e:
            show_error(e)
            return
        messagebox.showinfo("Driver added",
                            f"{driver.name} can now log in as '{driver.username}'.")
        set_entry(self.d_name, "")
        set_entry(self.d_phone, "")
        set_entry(self.d_email, "")
        set_entry(self.d_licence, "")
        set_entry(self.d_vehicle, "")
        set_entry(self.d_username, "")
        set_entry(self.d_password, "")
        show_users(self.driver_table, self.system.get_drivers())

    def make_customers_tab(self, tab):
        table = make_table(tab, USER_COLUMNS, USER_WIDTHS, 15)
        table.pack(fill="both", expand=True)
        show_users(table, self.system.get_customers())


def main():
    try:
        system = TaxiSystem()
    except DatabaseError as e:
        # There is no terminal in a GUI, so show the error in a pop-up
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Cannot start", str(e))
        root.destroy()
        return
    app = TaxiApp(system)
    app.mainloop()


if __name__ == "__main__":
    main()
