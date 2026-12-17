import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, messagebox
from datetime import datetime, timedelta

import config
from database import DatabaseError
from models import Booking
from taxi_system import TaxiSystem
from validation import ValidationError


BG = "#F3F4F6"
CARD = "#FFFFFF"
STRIPE = "#F9FAFB"
BORDER = "#E5E7EB"
INK = "#111827"
MUTED = "#6B7280"
DARK = "#1F2937"
DARK_HOVER = "#374151"
ACCENT = "#F5B800"
ACCENT_HOVER = "#E0A800"
ACCENT_SOFT = "#FFF4CC"
FOCUS = "#B98A00"
DANGER = "#DC2626"
SUCCESS = "#065F46"

STATUS_SYMBOLS = {
    Booking.PENDING: "○",
    Booking.ASSIGNED: "●",
    Booking.COMPLETED: "✓",
    Booking.CANCELLED: "✕",
}
STATUS_COLOURS = {
    Booking.PENDING: "#D97706",
    Booking.ASSIGNED: "#2563EB",
    Booking.COMPLETED: "#059669",
    Booking.CANCELLED: "#9CA3AF",
}


def apply_theme(root):
    base = tkfont.nametofont("TkDefaultFont")
    family = base.actual("family")
    size = abs(base.actual("size")) or 10
    root.fonts = []
    for name, scale, weight in [("Body", 1.0, "normal"), ("Bold", 1.0, "bold"),
                                ("Small", 0.92, "normal"), ("SmallBold", 0.92, "bold"),
                                ("Heading", 1.3, "bold"), ("Title", 1.9, "bold"),
                                ("PageTitle", 1.6, "bold"), ("Stat", 1.8, "bold"), ("Logo", 1.15, "bold")]:
        root.fonts.append(tkfont.Font(root, name=name, family=family,
                                      size=round(size * scale), weight=weight))
    row_height = tkfont.nametofont("Body").metrics("linespace") * 2 + 4

    root.configure(background=BG)
    root.option_add("*TCombobox*Listbox.font", "Body")
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT_SOFT)
    root.option_add("*TCombobox*Listbox.selectForeground", INK)

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=INK, font="Body",
                    bordercolor=BORDER, focuscolor=FOCUS, troughcolor=BG)

    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=CARD)
    style.configure("Dark.TFrame", background=DARK)
    style.configure("TLabel", background=BG, foreground=INK)
    style.configure("Card.TLabel", background=CARD)
    style.configure("Muted.TLabel", background=BG, foreground=MUTED)
    style.configure("CardMuted.TLabel", background=CARD, foreground=MUTED, font="Small")
    style.configure("Field.TLabel", background=CARD, font="SmallBold")
    style.configure("Heading.TLabel", background=CARD, font="Heading")
    style.configure("Title.TLabel", background=CARD, font="Title")
    style.configure("PageTitle.TLabel", background=BG, font="PageTitle")
    style.configure("Stat.TLabel", background=CARD, font="Stat")
    style.configure("Dark.TLabel", background=DARK, foreground="white", font="Logo")
    style.configure("DarkTitle.TLabel", background=DARK, foreground="white", font="Title")
    style.configure("DarkMuted.TLabel", background=DARK, foreground="#D1D5DB")

    def button_style(name, bg, fg, hover, border):
        style.configure(name, background=bg, foreground=fg, font="Bold", padding=(16, 8),
                        borderwidth=1, relief="flat", bordercolor=border,
                        lightcolor=bg, darkcolor=bg, focuscolor=fg, anchor="center")
        style.map(name,
                  background=[("disabled", BG), ("pressed", hover), ("active", hover)],
                  lightcolor=[("disabled", BG), ("pressed", hover), ("active", hover)],
                  darkcolor=[("disabled", BG), ("pressed", hover), ("active", hover)],
                  foreground=[("disabled", "#9CA3AF")],
                  bordercolor=[("disabled", BORDER)])

    button_style("TButton", CARD, INK, STRIPE, "#D1D5DB")
    button_style("Primary.TButton", ACCENT, INK, ACCENT_HOVER, ACCENT)
    button_style("Danger.TButton", CARD, DANGER, "#FEF2F2", "#FCA5A5")
    button_style("Dark.TButton", DARK, "white", DARK_HOVER, "#4B5563")

    style.configure("Segment.Toolbutton", background=CARD, foreground=MUTED, font="SmallBold",
                    padding=(14, 6), relief="flat", borderwidth=1, bordercolor=BORDER,
                    lightcolor=CARD, darkcolor=CARD, anchor="center")
    style.map("Segment.Toolbutton",
              background=[("selected", DARK), ("active", STRIPE)],
              lightcolor=[("selected", DARK), ("active", STRIPE)],
              darkcolor=[("selected", DARK), ("active", STRIPE)],
              foreground=[("selected", "white"), ("active", INK)])

    style.configure("TEntry", fieldbackground=CARD, foreground=INK, padding=(8, 6),
                    bordercolor="#D1D5DB", lightcolor=CARD, darkcolor=CARD, insertcolor=INK)
    style.map("TEntry", bordercolor=[("focus", FOCUS)], lightcolor=[("focus", FOCUS)])
    style.configure("TCombobox", fieldbackground=CARD, background=CARD, foreground=INK,
                    padding=(8, 5), arrowcolor=INK, bordercolor="#D1D5DB",
                    lightcolor=CARD, darkcolor=CARD)
    style.map("TCombobox",
              fieldbackground=[("readonly", CARD)], background=[("readonly", CARD)],
              selectbackground=[("readonly", CARD)], selectforeground=[("readonly", INK)],
              bordercolor=[("focus", FOCUS)], lightcolor=[("focus", FOCUS)])

    style.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=INK,
                    rowheight=row_height, borderwidth=0, bordercolor=BORDER,
                    lightcolor=CARD, darkcolor=CARD)
    style.map("Treeview", background=[("selected", ACCENT_SOFT)],
              foreground=[("selected", INK)])
    style.configure("Treeview.Heading", background=STRIPE, foreground=MUTED,
                    font="SmallBold", relief="flat", padding=(8, 8), borderwidth=0,
                    bordercolor=BORDER, lightcolor=STRIPE, darkcolor=BORDER)
    style.map("Treeview.Heading", background=[("active", BG)], lightcolor=[("active", BG)])
    style.configure("TScrollbar", background=BORDER, troughcolor=CARD,
                    bordercolor=CARD, lightcolor=BORDER, darkcolor=BORDER,
                    arrowcolor=MUTED, gripcount=0)

    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", background=BG, foreground=MUTED, font="Bold",
                    padding=(20, 8), borderwidth=0, bordercolor=BORDER,
                    lightcolor=BG, darkcolor=BG)
    style.map("TNotebook.Tab",
              background=[("selected", CARD), ("active", "#E5E7EB")],
              lightcolor=[("selected", ACCENT)],
              foreground=[("selected", INK), ("active", INK)])


def safe_call(action, *args):
    try:
        return action(*args)
    except ValidationError as e:
        messagebox.showerror("Please check your input", str(e))
    except DatabaseError as e:
        messagebox.showerror("Database error", str(e))
    return None


def make_card(parent, title=None, subtitle=None, padding=20):
    card = tk.Frame(parent, background=CARD, highlightbackground=BORDER,
                    highlightcolor=BORDER, highlightthickness=1)
    inner = ttk.Frame(card, style="Card.TFrame", padding=padding)
    inner.pack(fill="both", expand=True)
    card.title_label = None
    if title:
        card.title_label = ttk.Label(inner, text=title, style="Heading.TLabel")
        card.title_label.pack(anchor="w")
    if subtitle:
        ttk.Label(inner, text=subtitle, style="CardMuted.TLabel").pack(anchor="w", pady=(2, 0))
    content = ttk.Frame(inner, style="Card.TFrame")
    content.pack(fill="both", expand=True, pady=(16 if (title or subtitle) else 0, 0))
    return card, content


def make_field(parent, label, row=0, column=0, show=None, hint=None, width=22,
               columnspan=1):
    cell = ttk.Frame(parent, style="Card.TFrame")
    cell.grid(row=row, column=column, columnspan=columnspan, sticky="ew",
              padx=(0 if column == 0 else 16, 0), pady=(0, 14))
    ttk.Label(cell, text=label, style="Field.TLabel").pack(anchor="w")
    entry = ttk.Entry(cell, width=width, show=show)
    entry.pack(fill="x", pady=(4, 0))
    if hint:
        ttk.Label(cell, text=hint, style="CardMuted.TLabel").pack(anchor="w", pady=(2, 0))
    return entry


def make_logo(parent):
    logo = ttk.Frame(parent, style="Dark.TFrame")
    tk.Label(logo, text="TAXI", background=ACCENT, foreground=INK, font="Logo",
             padx=8, pady=2).pack(side="left")
    ttk.Label(logo, text="Booking System", style="Dark.TLabel").pack(side="left", padx=(10, 0))
    return logo


def set_entry(entry, text):
    entry.delete(0, tk.END)
    entry.insert(0, text)


def set_enabled(widget, enabled):
    widget.state(["!disabled"] if enabled else ["disabled"])


def greeting(user):
    hour = datetime.now().hour
    part = "morning" if hour < 12 else "afternoon" if hour < 18 else "evening"
    return f"Good {part}, {user.name.split()[0]}"


class StatRow(ttk.Frame):
    def __init__(self, parent, items):
        super().__init__(parent)
        self.values = {}
        for i, (key, label, colour) in enumerate(items):
            self.columnconfigure(i, weight=1, uniform="stat")
            card = tk.Frame(self, background=CARD, highlightbackground=BORDER,
                            highlightthickness=1)
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 12, 0))
            tk.Frame(card, background=colour, width=4).pack(side="left", fill="y")
            inner = ttk.Frame(card, style="Card.TFrame", padding=(16, 8))
            inner.pack(side="left", fill="both", expand=True)
            value = ttk.Label(inner, text="0", style="Stat.TLabel")
            value.pack(anchor="w")
            ttk.Label(inner, text=label, style="CardMuted.TLabel").pack(anchor="w")
            self.values[key] = value

    def set(self, key, number):
        self.values[key].config(text=str(number))


class Table(ttk.Frame):
    def __init__(self, parent, columns, widths, height=5, empty_text="Nothing to show yet."):
        super().__init__(parent, style="Card.TFrame")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=height,
                                 selectmode="browse")
        for col, width in zip(columns, widths):
            self.tree.heading(col, text=col, anchor="w",
                              command=lambda c=col: self.sort_by(c))
            self.tree.column(col, width=width, minwidth=40, anchor="w", stretch=width > 100)
        self.tree.tag_configure("stripe", background=STRIPE)
        y_scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        x_scroll = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scroll.set,
                            xscrollcommand=lambda first, last: self._auto_hide(x_scroll, first, last))
        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.empty_label = ttk.Label(self, text=empty_text, style="CardMuted.TLabel")
        self.sort_column = None
        self.sort_reverse = False

    @staticmethod
    def _auto_hide(scrollbar, first, last):
        if float(first) <= 0 and float(last) >= 1:
            scrollbar.grid_remove()
        else:
            scrollbar.grid()
        scrollbar.set(first, last)

    def clear(self):
        self.tree.delete(*self.tree.get_children())

    def add_row(self, row_id, values, tags=()):
        self.tree.insert("", tk.END, iid=str(row_id), values=values, tags=tags)

    def finish(self):
        if self.sort_column:
            self._sort()
        self._stripe()
        if self.tree.get_children():
            self.empty_label.place_forget()
        else:
            self.empty_label.place(in_=self.tree, relx=0.5, rely=0.5, anchor="center")

    def selected_id(self):
        selection = self.tree.selection()
        if not selection:
            return None
        return int(selection[0])

    def select(self, row_id):
        if self.tree.exists(str(row_id)):
            self.tree.selection_set(str(row_id))
            self.tree.see(str(row_id))

    def sort_by(self, column):
        if self.sort_column == column:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column, self.sort_reverse = column, False
        self.finish()

    def _sort(self):
        def key(value):
            try:
                return (0, int(value), "")
            except ValueError:
                return (1, 0, str(value).lower())

        rows = [(key(self.tree.set(iid, self.sort_column)), iid)
                for iid in self.tree.get_children()]
        rows.sort(reverse=self.sort_reverse)
        for index, (_, iid) in enumerate(rows):
            self.tree.move(iid, "", index)
        for col in self.tree["columns"]:
            arrow = ""
            if col == self.sort_column:
                arrow = "  ▼" if self.sort_reverse else "  ▲"
            self.tree.heading(col, text=col + arrow)

    def _stripe(self):
        for index, iid in enumerate(self.tree.get_children()):
            tags = [t for t in self.tree.item(iid, "tags") if t != "stripe"]
            if index % 2:
                tags.append("stripe")
            self.tree.item(iid, tags=tags)


class BookingTable(Table):
    COLUMNS = ("ID", "Date", "Time", "Pickup", "Drop-off", "Customer", "Driver", "Status")
    WIDTHS = (44, 96, 60, 150, 150, 120, 120, 110)

    def __init__(self, parent, height=5, hide=(), empty_text="No bookings to show."):
        super().__init__(parent, self.COLUMNS, self.WIDTHS, height, empty_text)
        self.tree["displaycolumns"] = [c for c in self.COLUMNS if c not in hide]
        for status, colour in STATUS_COLOURS.items():
            self.tree.tag_configure(status, foreground=colour)
        self.tree.tag_configure("finished", foreground=MUTED)
        self.bookings = {}

    def show_bookings(self, bookings):
        self.clear()
        self.bookings = {b.booking_id: b for b in bookings}
        for b in bookings:
            status = f"{STATUS_SYMBOLS.get(b.status, '')} {b.status}"
            tags = () if b.is_active() else ("finished",)
            self.add_row(b.booking_id, (b.booking_id, b.date_text(), b.time_text(),
                                        b.pickup_location, b.dropoff_location,
                                        b.customer_name, b.driver_name, status), tags)
        self.finish()

    def selected_booking(self):
        booking_id = self.selected_id()
        return self.bookings.get(booking_id) if booking_id is not None else None


class UserTable(Table):
    COLUMNS = ("ID", "Name", "Username", "Phone", "Email", "Details")
    WIDTHS = (44, 150, 100, 110, 190, 260)

    def __init__(self, parent, height=5, empty_text="No accounts yet."):
        super().__init__(parent, self.COLUMNS, self.WIDTHS, height, empty_text)

    def show_users(self, users):
        self.clear()
        for u in users:
            self.add_row(u.user_id, (u.user_id, u.name, u.username, u.phone,
                                     u.email, u.details()))
        self.finish()


class TaxiApp(tk.Tk):
    def __init__(self, system):
        super().__init__()
        self.system = system
        self.title("Taxi Booking System")
        apply_theme(self)

        width = min(1280, self.winfo_screenwidth() - 40)
        height = min(800, self.winfo_screenheight() - 60)
        x = (self.winfo_screenwidth() - width) // 2
        y = max(0, (self.winfo_screenheight() - height) // 3)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(1100, 700)

        self.current_screen = None
        self.toast = None
        self.show_screen(LoginScreen)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    def show_screen(self, screen_class, *args):
        if self.current_screen is not None:
            self.current_screen.destroy()
        self.current_screen = screen_class(self, *args)
        self.current_screen.pack(fill="both", expand=True)
        if self.toast is not None and self.toast.winfo_exists():
            self.toast.lift()

    def open_dashboard(self, user):
        dashboards = {"customer": CustomerScreen, "driver": DriverScreen,
                      "admin": AdminScreen}
        self.show_screen(dashboards[user.role], user)

    def notify(self, message):
        self.hide_toast()
        toast = tk.Label(self, text="✓  " + message, background=SUCCESS,
                         foreground="white", font="Bold", padx=18, pady=10)
        toast.place(relx=0.5, rely=1.0, y=-24, anchor="s")
        self.toast = toast
        self.after(4000, lambda: self.hide_toast(toast))

    def hide_toast(self, toast=None):
        if toast is not None and toast is not self.toast:
            if toast.winfo_exists():
                toast.destroy()
            return
        if self.toast is not None and self.toast.winfo_exists():
            self.toast.destroy()
        self.toast = None

    def on_close(self):
        self.system.close()
        self.destroy()


class WelcomeScreen(ttk.Frame):
    def __init__(self, app, headline, text):
        super().__init__(app)
        self.app = app
        self.columnconfigure(0, weight=2, uniform="half")
        self.columnconfigure(1, weight=3, uniform="half")
        self.rowconfigure(0, weight=1)

        side = ttk.Frame(self, style="Dark.TFrame", padding=48)
        side.grid(row=0, column=0, sticky="nsew")
        make_logo(side).pack(anchor="w")
        message = ttk.Frame(side, style="Dark.TFrame")
        message.pack(anchor="w", expand=True)
        ttk.Label(message, text=headline, style="DarkTitle.TLabel",
                  justify="left").pack(anchor="w")
        ttk.Label(message, text=text, style="DarkMuted.TLabel", justify="left",
                  wraplength=360).pack(anchor="w", pady=(14, 0))
        ttk.Label(side, text="Kathmandu · Pokhara · Lalitpur · Bhaktapur",
                  style="DarkMuted.TLabel").pack(anchor="w")

        right = ttk.Frame(self)
        right.grid(row=0, column=1, sticky="nsew")
        self.card, self.form = make_card(right, padding=32)
        self.card.place(relx=0.5, rely=0.5, anchor="center")


class LoginScreen(WelcomeScreen):
    def __init__(self, app, username=""):
        super().__init__(app, "Your ride,\nbooked in minutes.",
                         "Book a taxi, follow your trips and manage drivers "
                         "from one place.")
        form = self.form
        form.columnconfigure(0, weight=1)
        ttk.Label(form, text="Welcome back", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(form, text="Log in to your account to continue.",
                  style="CardMuted.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 24))

        fields = ttk.Frame(form, style="Card.TFrame")
        fields.grid(row=2, column=0, sticky="ew")
        fields.columnconfigure(0, weight=1)
        self.username = make_field(fields, "Username", row=0, width=32)
        self.password = make_field(fields, "Password", row=1, show="•", width=32)

        ttk.Button(form, text="Log in", style="Primary.TButton", command=self.login).grid(
            row=3, column=0, sticky="ew", pady=(6, 10))
        ttk.Button(form, text="New customer? Create an account",
                   command=lambda: app.show_screen(RegisterScreen)).grid(
            row=4, column=0, sticky="ew")

        ttk.Separator(form).grid(row=5, column=0, sticky="ew", pady=(24, 12))
        ttk.Label(form, text="Demo logins:  admin / admin123   ·   driver1 / driver123",
                  style="CardMuted.TLabel").grid(row=6, column=0)

        self.username.bind("<Return>", lambda event: self.password.focus())
        self.password.bind("<Return>", lambda event: self.login())
        if username:
            set_entry(self.username, username)
            self.password.focus()
        else:
            self.username.focus()

    def login(self):
        user = safe_call(self.app.system.login, self.username.get(), self.password.get())
        if user:
            self.app.open_dashboard(user)
        else:
            set_entry(self.password, "")
            self.password.focus()


class RegisterScreen(WelcomeScreen):
    def __init__(self, app):
        super().__init__(app, "Create your\ncustomer account.",
                         "Once you are registered you can book taxis and change "
                         "or cancel them at any time before the trip.")
        form = self.form
        form.columnconfigure(0, weight=1)
        ttk.Label(form, text="Create an account", style="Title.TLabel").grid(
            row=0, column=0, sticky="w")
        ttk.Label(form, text="All fields are required.", style="CardMuted.TLabel").grid(
            row=1, column=0, sticky="w", pady=(4, 20))

        fields = ttk.Frame(form, style="Card.TFrame")
        fields.grid(row=2, column=0, sticky="ew")
        fields.columnconfigure((0, 1), weight=1, uniform="col")
        self.name = make_field(fields, "Full name", row=0, column=0)
        self.phone = make_field(fields, "Phone number", row=0, column=1)
        self.email = make_field(fields, "Email", row=1, column=0)
        self.address = make_field(fields, "Address", row=1, column=1)
        self.username = make_field(fields, "Username", row=2, column=0)
        self.password = make_field(fields, "Password", row=3, column=0, show="•")
        self.confirm = make_field(fields, "Confirm password", row=3, column=1, show="•")

        buttons = ttk.Frame(form, style="Card.TFrame")
        buttons.grid(row=3, column=0, sticky="ew", pady=(6, 0))
        buttons.columnconfigure((0, 1), weight=1, uniform="btn")
        ttk.Button(buttons, text="Back to login",
                   command=lambda: app.show_screen(LoginScreen)).grid(
            row=0, column=0, sticky="ew", padx=(0, 8))
        ttk.Button(buttons, text="Create account", style="Primary.TButton",
                   command=self.register).grid(row=0, column=1, sticky="ew", padx=(8, 0))

        self.confirm.bind("<Return>", lambda event: self.register())
        self.name.focus()

    def register(self):
        if self.password.get() != self.confirm.get():
            messagebox.showerror("Please check your input", "The passwords do not match.")
            return
        customer = safe_call(self.app.system.register_customer,
                             self.username.get(), self.password.get(), self.name.get(),
                             self.address.get(), self.phone.get(), self.email.get())
        if customer:
            self.app.show_screen(LoginScreen, customer.username)
            self.app.notify(f"Welcome {customer.name}! You can now log in.")


class Dashboard(ttk.Frame):
    def __init__(self, app, user, title, subtitle):
        super().__init__(app)
        self.app = app
        self.system = app.system
        self.user = user

        header = ttk.Frame(self, style="Dark.TFrame", padding=(24, 12))
        header.pack(fill="x")
        make_logo(header).pack(side="left")
        ttk.Button(header, text="Log out", style="Dark.TButton",
                   command=lambda: app.show_screen(LoginScreen)).pack(side="right")
        ttk.Label(header, text=f"{user.name}  ·  {title}",
                  style="DarkMuted.TLabel").pack(side="right", padx=16)

        self.body = ttk.Frame(self, padding=(24, 18, 24, 24))
        self.body.pack(fill="both", expand=True)
        ttk.Label(self.body, text=greeting(user), style="PageTitle.TLabel").pack(anchor="w")
        ttk.Label(self.body, text=subtitle, style="Muted.TLabel").pack(anchor="w", pady=(2, 14))


class CustomerScreen(Dashboard):
    def __init__(self, app, user):
        super().__init__(app, user, "Customer",
                         "Book a taxi, or click one of your bookings to change or cancel it.")

        self.stats = StatRow(self.body, [
            ("upcoming", "Upcoming bookings", STATUS_COLOURS[Booking.ASSIGNED]),
            ("completed", "Completed trips", STATUS_COLOURS[Booking.COMPLETED]),
            ("cancelled", "Cancelled", STATUS_COLOURS[Booking.CANCELLED]),
        ])
        self.stats.pack(fill="x", pady=(0, 14))

        main = ttk.Frame(self.body)
        main.pack(fill="both", expand=True)

        form_card, form = make_card(main, "Book a taxi", "Where and when should we pick you up?")
        form_card.pack(side="left", fill="y", padx=(0, 16))
        self.form_title = form_card.title_label
        form.columnconfigure((0, 1), weight=1, uniform="col")
        self.pickup = make_field(form, "Pickup location", row=0, columnspan=2)
        self.dropoff = make_field(form, "Drop-off location", row=1, columnspan=2)
        self.date = make_field(form, "Date (YYYY-MM-DD)", row=2, column=0, width=12)
        self.time = make_field(form, "Time (HH:MM)", row=2, column=1, width=10)

        self.book_button = ttk.Button(form, text="Book Taxi", style="Primary.TButton",
                                      command=self.book)
        self.book_button.grid(row=3, column=0, sticky="ew", padx=(0, 4), pady=(4, 8))
        ttk.Button(form, text="Clear Form", command=self.clear_form).grid(
            row=3, column=1, sticky="ew", padx=(4, 0), pady=(4, 8))
        self.update_button = ttk.Button(form, text="Save Changes", command=self.update_booking)
        self.update_button.grid(row=4, column=0, sticky="ew", padx=(0, 4))
        self.cancel_button = ttk.Button(form, text="Cancel Booking", style="Danger.TButton",
                                        command=self.cancel)
        self.cancel_button.grid(row=4, column=1, sticky="ew", padx=(4, 0))
        self.form_note = ttk.Label(form, style="CardMuted.TLabel", wraplength=280,
                                   justify="left")
        self.form_note.grid(row=5, column=0, columnspan=2, sticky="w", pady=(14, 0))

        table_card, right = make_card(main, "My bookings")
        table_card.pack(side="left", fill="both", expand=True)
        self.table = BookingTable(right, hide=("Customer",),
                                  empty_text="You have no bookings yet. "
                                             "Use the form on the left to book your first taxi.")
        self.table.pack(fill="both", expand=True)
        self.table.tree.bind("<<TreeviewSelect>>", self.load_selected)
        self.bind_all("<Escape>", lambda event: self.clear_form())

        self.clear_form()
        self.refresh()

    def destroy(self):
        self.unbind_all("<Escape>")
        super().destroy()

    def refresh(self, select_id=None):
        bookings = self.system.get_customer_bookings(self.user.user_id)
        self.table.show_bookings(bookings)
        self.stats.set("upcoming", sum(b.is_active() for b in bookings))
        self.stats.set("completed", sum(b.status == Booking.COMPLETED for b in bookings))
        self.stats.set("cancelled", sum(b.status == Booking.CANCELLED for b in bookings))
        if select_id is not None:
            self.table.select(select_id)
        else:
            self.load_selected()

    def clear_form(self):
        tomorrow = datetime.now() + timedelta(days=1)
        for entry in (self.pickup, self.dropoff):
            set_entry(entry, "")
        set_entry(self.date, tomorrow.strftime(config.DATE_FORMAT))
        set_entry(self.time, "09:00")
        self.table.tree.selection_remove(self.table.tree.selection())
        self.show_form_mode(None)
        self.pickup.focus()

    def show_form_mode(self, booking):
        if booking is None:
            self.form_title.config(text="Book a taxi")
            self.form_note.config(text="Tip: click a booking in the table to load it "
                                       "into this form.")
        elif booking.is_active():
            self.form_title.config(text=f"Booking #{booking.booking_id}")
            self.form_note.config(text="Change the details and press Save Changes, "
                                       "or press Book Taxi to make a new booking with them.")
        else:
            self.form_title.config(text=f"Booking #{booking.booking_id}")
            self.form_note.config(text=f"This booking is {booking.status.lower()} and "
                                       "cannot be changed. Press Book Taxi to book the "
                                       "same trip again.")
        active = booking is not None and booking.is_active()
        set_enabled(self.update_button, active)
        set_enabled(self.cancel_button, active)

    def load_selected(self, event=None):
        booking = self.table.selected_booking()
        self.show_form_mode(booking)
        if booking is None:
            return
        set_entry(self.pickup, booking.pickup_location)
        set_entry(self.dropoff, booking.dropoff_location)
        set_entry(self.date, booking.date_text())
        set_entry(self.time, booking.time_text())

    def form_values(self):
        return (self.pickup.get(), self.dropoff.get(), self.date.get(), self.time.get())

    def book(self):
        booking = safe_call(self.system.create_booking, self.user.user_id, *self.form_values())
        if booking:
            self.clear_form()
            self.refresh()
            self.app.notify(f"Booking #{booking.booking_id} created. "
                            "An administrator will assign a driver soon.")

    def update_booking(self):
        booking_id = self.table.selected_id()
        if booking_id is None:
            messagebox.showwarning("No booking selected", "Select a booking in the table first.")
            return
        message = safe_call(self.system.update_booking, self.user.user_id, booking_id,
                            *self.form_values())
        if message:
            self.refresh(select_id=booking_id)
            self.app.notify(message)

    def cancel(self):
        booking_id = self.table.selected_id()
        if booking_id is None:
            messagebox.showwarning("No booking selected", "Select a booking in the table first.")
            return
        if not messagebox.askyesno("Cancel booking",
                                   f"Cancel booking #{booking_id}? This cannot be undone."):
            return
        if safe_call(self.system.cancel_booking, self.user.user_id, booking_id):
            self.clear_form()
            self.refresh()
            self.app.notify(f"Booking #{booking_id} has been cancelled.")


class DriverScreen(Dashboard):
    def __init__(self, app, user):
        super().__init__(app, user, "Driver",
                         "These are the trips you have been given. "
                         "Mark each one as completed when you finish it.")

        self.stats = StatRow(self.body, [
            ("upcoming", "Upcoming trips", STATUS_COLOURS[Booking.ASSIGNED]),
            ("completed", "Completed trips", STATUS_COLOURS[Booking.COMPLETED]),
            ("total", "All trips", MUTED),
        ])
        self.stats.pack(fill="x", pady=(0, 14))

        card, content = make_card(self.body)
        card.pack(fill="both", expand=True)

        toolbar = ttk.Frame(content, style="Card.TFrame")
        toolbar.pack(fill="x", pady=(0, 12))
        ttk.Label(toolbar, text="My trips", style="Heading.TLabel").pack(side="left")
        ttk.Button(toolbar, text="Refresh", command=self.refresh).pack(side="right")
        self.show_all = tk.BooleanVar(value=False)
        for text, value in (("All trips (history)", True), ("Upcoming", False)):
            ttk.Radiobutton(toolbar, text=text, variable=self.show_all, value=value,
                            style="Segment.Toolbutton", command=self.refresh).pack(
                side="right", padx=(0, 8 if value else 0))

        footer = ttk.Frame(content, style="Card.TFrame")
        footer.pack(side="bottom", fill="x", pady=(12, 0))
        self.selection_label = ttk.Label(footer, style="CardMuted.TLabel")
        self.selection_label.pack(side="left")
        self.complete_button = ttk.Button(footer, text="Mark Trip as Completed",
                                          style="Primary.TButton", command=self.complete)
        self.complete_button.pack(side="right")

        self.table = BookingTable(content, hide=("Driver",), empty_text="No trips to show.")
        self.table.pack(fill="both", expand=True)
        self.table.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.refresh()

    def refresh(self):
        upcoming_only = not self.show_all.get()
        self.table.show_bookings(self.system.get_driver_trips(self.user.user_id, upcoming_only))
        all_trips = self.system.get_driver_trips(self.user.user_id, upcoming_only=False)
        now = datetime.now()
        self.stats.set("upcoming", sum(t.status == Booking.ASSIGNED and t.pickup_datetime >= now
                                       for t in all_trips))
        self.stats.set("completed", sum(t.status == Booking.COMPLETED for t in all_trips))
        self.stats.set("total", len(all_trips))
        if upcoming_only:
            self.table.empty_label.config(text="No upcoming trips. New trips appear here "
                                               "when an administrator assigns them to you.")
        else:
            self.table.empty_label.config(text="You have not been given any trips yet.")
        self.on_select()

    def on_select(self, event=None):
        trip = self.table.selected_booking()
        set_enabled(self.complete_button, trip is not None and trip.status == Booking.ASSIGNED)
        if trip is None:
            self.selection_label.config(text="Select a trip to mark it as completed.")
        else:
            self.selection_label.config(
                text=f"Trip #{trip.booking_id}: {trip.pickup_location} → "
                     f"{trip.dropoff_location}, {trip.date_text()} at {trip.time_text()}")

    def complete(self):
        booking_id = self.table.selected_id()
        if booking_id is None:
            messagebox.showwarning("No trip selected", "Select a trip in the table first.")
            return
        if safe_call(self.system.complete_trip, self.user.user_id, booking_id):
            self.refresh()
            self.app.notify(f"Trip #{booking_id} marked as completed.")


class AdminScreen(Dashboard):
    def __init__(self, app, user):
        super().__init__(app, user, "Administrator",
                         "Assign drivers to new bookings and manage accounts.")

        self.stats = StatRow(self.body, [
            ("pending", "Waiting for a driver", STATUS_COLOURS[Booking.PENDING]),
            ("assigned", "Assigned", STATUS_COLOURS[Booking.ASSIGNED]),
            ("completed", "Completed", STATUS_COLOURS[Booking.COMPLETED]),
            ("drivers", "Drivers", MUTED),
        ])
        self.stats.pack(fill="x", pady=(0, 14))

        tabs = ttk.Notebook(self.body)
        tabs.pack(fill="both", expand=True)

        self.bookings_tab = ttk.Frame(tabs, style="Card.TFrame", padding=16)
        self.drivers_tab = ttk.Frame(tabs, style="Card.TFrame", padding=16)
        self.customers_tab = ttk.Frame(tabs, style="Card.TFrame", padding=16)
        tabs.add(self.bookings_tab, text="Bookings")
        tabs.add(self.drivers_tab, text="Drivers")
        tabs.add(self.customers_tab, text="Customers")

        self.build_bookings_tab()
        self.build_drivers_tab()
        self.build_customers_tab()

    def update_stats(self):
        bookings = self.system.get_all_bookings()
        for key, status in (("pending", Booking.PENDING), ("assigned", Booking.ASSIGNED),
                            ("completed", Booking.COMPLETED)):
            self.stats.set(key, sum(b.status == status for b in bookings))
        self.stats.set("drivers", len(self.system.get_drivers()))

    def build_bookings_tab(self):
        top = ttk.Frame(self.bookings_tab, style="Card.TFrame")
        top.pack(fill="x", pady=(0, 12))
        ttk.Label(top, text="Show:", style="CardMuted.TLabel").pack(side="left", padx=(0, 8))
        self.status_filter = tk.StringVar(value="All")
        for status in ("All", Booking.PENDING, Booking.ASSIGNED, Booking.COMPLETED,
                       Booking.CANCELLED):
            ttk.Radiobutton(top, text=status, value=status, variable=self.status_filter,
                            style="Segment.Toolbutton",
                            command=self.refresh_bookings).pack(side="left")
        ttk.Button(top, text="Refresh", command=self.refresh_bookings).pack(side="right")

        assign = tk.Frame(self.bookings_tab, background=STRIPE, highlightthickness=1,
                          highlightbackground=BORDER)
        assign.pack(side="bottom", fill="x", pady=(12, 0))
        inner = tk.Frame(assign, background=STRIPE, padx=14, pady=10)
        inner.pack(fill="x")
        self.assign_label = tk.Label(inner, background=STRIPE, foreground=INK,
                                     font="Bold", anchor="w")
        self.assign_label.pack(side="left")
        self.assign_button = ttk.Button(inner, text="Assign Driver", style="Primary.TButton",
                                        command=self.assign)
        self.assign_button.pack(side="right")
        self.driver_choice = ttk.Combobox(inner, state="readonly", width=30)
        self.driver_choice.pack(side="right", padx=10)
        self.driver_choice.bind("<<ComboboxSelected>>", lambda e: self.update_assign_button())
        tk.Label(inner, text="Free drivers:", background=STRIPE,
                 foreground=MUTED).pack(side="right")
        self.free_drivers = []

        self.booking_table = BookingTable(self.bookings_tab)
        self.booking_table.pack(fill="both", expand=True)
        self.booking_table.tree.bind("<<TreeviewSelect>>", self.load_free_drivers)
        self.refresh_bookings()

    def refresh_bookings(self):
        status = self.status_filter.get()
        if status == "All":
            status = None
        self.booking_table.show_bookings(self.system.get_all_bookings(status))
        self.clear_driver_choice("Select a booking above to assign a driver.")
        self.update_stats()

    def clear_driver_choice(self, message):
        self.free_drivers = []
        self.driver_choice.set("")
        self.driver_choice["values"] = []
        set_enabled(self.driver_choice, False)
        self.assign_label.config(text=message)
        self.update_assign_button()

    def load_free_drivers(self, event=None):
        booking = self.booking_table.selected_booking()
        if booking is None:
            self.clear_driver_choice("Select a booking above to assign a driver.")
            return
        if not booking.is_active():
            self.clear_driver_choice(f"Booking #{booking.booking_id} is "
                                     f"{booking.status.lower()}, so it needs no driver.")
            return
        self.free_drivers = self.system.get_available_drivers(booking.booking_id)
        self.driver_choice["values"] = [f"{d.name}  ({d.vehicle_reg})"
                                        for d in self.free_drivers]
        self.driver_choice.set("")
        set_enabled(self.driver_choice, bool(self.free_drivers))
        action = "Change the driver for" if booking.status == Booking.ASSIGNED else "Assign"
        self.assign_label.config(
            text=f"{action} booking #{booking.booking_id}  ·  "
                 f"{len(self.free_drivers)} driver(s) free at that time")
        if self.free_drivers:
            self.driver_choice.current(0)
        self.update_assign_button()

    def update_assign_button(self):
        set_enabled(self.assign_button, self.booking_table.selected_id() is not None
                    and self.driver_choice.current() >= 0)

    def assign(self):
        booking_id = self.booking_table.selected_id()
        index = self.driver_choice.current()
        if booking_id is None or index < 0:
            messagebox.showwarning("Missing choice", "Select a booking and a driver first.")
            return
        driver = safe_call(self.system.assign_driver, booking_id,
                           self.free_drivers[index].user_id, self.user.user_id)
        if driver:
            self.refresh_bookings()
            self.app.notify(f"{driver.name} has been assigned to booking #{booking_id}.")

    def build_drivers_tab(self):
        form_card, form = make_card(self.drivers_tab, "Add a new driver",
                                    "The driver logs in with the username and password "
                                    "you choose here.", padding=16)
        form_card.pack(side="bottom", fill="x", pady=(16, 0))
        form.columnconfigure((0, 1, 2, 3), weight=1, uniform="col")
        self.d_name = make_field(form, "Full name", row=0, column=0, width=14)
        self.d_phone = make_field(form, "Phone", row=0, column=1, width=14)
        self.d_email = make_field(form, "Email", row=0, column=2, width=14)
        self.d_licence = make_field(form, "Licence number", row=0, column=3, width=14)
        self.d_vehicle = make_field(form, "Vehicle registration", row=1, column=0, width=14)
        self.d_username = make_field(form, "Username", row=1, column=1, width=14)
        self.d_password = make_field(form, "Password", row=1, column=2, show="•",
                                     width=14)
        ttk.Button(form, text="Add Driver", style="Primary.TButton",
                   command=self.add_driver).grid(row=1, column=3, sticky="sew",
                                                 padx=(16, 0), pady=(0, 14))
        self.d_password.bind("<Return>", lambda event: self.add_driver())

        self.driver_table = UserTable(self.drivers_tab,
                                      empty_text="No drivers yet. Add one below.")
        self.driver_table.pack(fill="both", expand=True)
        self.refresh_drivers()

    def refresh_drivers(self):
        self.driver_table.show_users(self.system.get_drivers())

    def add_driver(self):
        driver = safe_call(self.system.add_driver, self.d_username.get(),
                           self.d_password.get(), self.d_name.get(),
                           self.d_phone.get(), self.d_email.get(),
                           self.d_licence.get(), self.d_vehicle.get())
        if driver:
            for entry in (self.d_name, self.d_phone, self.d_email, self.d_licence,
                          self.d_vehicle, self.d_username, self.d_password):
                set_entry(entry, "")
            self.refresh_drivers()
            self.update_stats()
            self.app.notify(f"{driver.name} can now log in as '{driver.username}'.")

    def build_customers_tab(self):
        top = ttk.Frame(self.customers_tab, style="Card.TFrame")
        top.pack(fill="x", pady=(0, 12))
        self.customer_count = ttk.Label(top, style="CardMuted.TLabel")
        self.customer_count.pack(side="left")
        ttk.Button(top, text="Refresh", command=self.refresh_customers).pack(side="right")
        self.customer_table = UserTable(self.customers_tab,
                                        empty_text="No customers have registered yet.")
        self.customer_table.pack(fill="both", expand=True)
        self.refresh_customers()

    def refresh_customers(self):
        customers = self.system.get_customers()
        self.customer_table.show_users(customers)
        self.customer_count.config(text=f"{len(customers)} registered customer(s)")


def main():
    try:
        system = TaxiSystem()
    except DatabaseError as e:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Cannot start", str(e))
        root.destroy()
        return
    app = TaxiApp(system)
    app.mainloop()


if __name__ == "__main__":
    main()
