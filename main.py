"""
main.py
-------
Start the Taxi Booking System.

    python main.py          -> asks which version you want
    python main.py --cli    -> text menu
    python main.py --gui    -> Tkinter window
"""

import sys


def start_cli():
    import cli
    cli.main()


def start_gui():
    import gui
    gui.main()


if __name__ == "__main__":
    if "--cli" in sys.argv:
        start_cli()
    elif "--gui" in sys.argv:
        start_gui()
    else:
        print("Taxi Booking System")
        print("1. Text menu")
        print("2. Graphical interface (Tkinter)")
        choice = input("Choose 1 or 2: ").strip()
        if choice == "2":
            start_gui()
        else:
            start_cli()
