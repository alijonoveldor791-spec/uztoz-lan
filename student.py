"""Visible student launcher; discovers and verifies the teacher before opening it."""
import hashlib
import socket
import ssl
import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox, simpledialog

from pairing import discover, valid_join_code
from bridge import create_bridge


def main():
    window = tk.Tk()
    window.withdraw()
    password = simpledialog.askstring('Ustoz LAN — Student', 'Sinfning umumiy kodini kiriting (2–6 belgi):', show='*')
    if not password:
        return
    if not valid_join_code(password):
        messagebox.showerror('Kod', 'Kod 2 tadan 6 tagacha belgidan iborat bo‘lishi kerak.')
        return
    window.deiconify()
    window.title('Ustoz LAN — Student')
    label = tk.Label(window, text='Teacher avtomatik qidirilmoqda…', padx=25, pady=25)
    label.pack()

    def finish(url=None, error=None):
        if error:
            label.config(text=error)
            return
        label.config(text='Teacher tasdiqlandi. Sinfga avtomatik kirilmoqda.\n'
                     'Ulanish ishlashi uchun ushbu oynani ochiq qoldiring.')
        tk.Button(window, text='Sinfni ochish', command=lambda: webbrowser.open(url)).pack(pady=15)
        webbrowser.open(url)

    def connect():
        try:
            host, port, expected = discover(password)
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            with socket.create_connection((host, port), timeout=5) as raw:
                with context.wrap_socket(raw, server_hostname=host) as tls:
                    actual = hashlib.sha256(tls.getpeercert(binary_form=True)).hexdigest()
            if actual != expected:
                raise RuntimeError('Teacher sertifikati mos kelmadi. Ulanish bekor qilindi.')
            bridge, url = create_bridge(host, port, expected, join_password=password)
            threading.Thread(target=bridge.serve_forever, daemon=True).start()
            window.after(0, lambda: finish(url=url))
        except Exception as exc:
            error = str(exc)
            window.after(0, lambda: finish(error=error))
    threading.Thread(target=connect, daemon=True).start()
    window.mainloop()


if __name__ == '__main__':
    main()
