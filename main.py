import tkinter as tk

from qr_checker.gui import QRLinkCheckApp


def main():
    root = tk.Tk()
    app = QRLinkCheckApp(root)
    app.run()


if __name__ == "__main__":
    main()
