# Starts the program. Run "python main.py --cli" or "python main.py --gui", or just "python main.py".

import sys

import cli
import gui


if "--cli" in sys.argv:
    cli.main()
elif "--gui" in sys.argv:
    gui.main()
else:
    print("Taxi Booking System")
    print("1. Text menu")
    print("2. Graphical interface (Tkinter)")
    choice = input("Choose 1 or 2: ").strip()
    if choice == "2":
        gui.main()
    else:
        cli.main()
