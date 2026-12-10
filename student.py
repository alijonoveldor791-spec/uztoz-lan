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
from monitor import StudentMonitor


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
    sharing = tk.Label(window, text='Ulashish o‘chirilgan', fg='#8a4400', wraplength=480)
    sharing.pack(pady=10)
    monitor = StudentMonitor(on_status=lambda text: window.after(0, lambda: sharing.config(text=text)))
    controls = tk.Frame(window)
    controls.pack(pady=10)

    def start_monitoring():
        if messagebox.askyesno('Sinfga ekran ulashish',
                'Asosiy ekraningiz, faol dastur nomi va oyna sarlavhasi Teacher’da ko‘rinadi. '
                'Brauzer kengaytmasi ulangan bo‘lsa, faol sahifa havolasi ham yuboriladi. Boshlaysizmi?'):
            monitor.start()

    start_button = tk.Button(controls, text='Ekran va faoliyatni ulashish', command=start_monitoring, state='disabled')
    start_button.pack(side='left', padx=5)
    tk.Button(controls, text='Ulashishni to‘xtatish', command=monitor.stop).pack(side='left', padx=5)
    tk.Label(window, text='Ulashish faqat yuqoridagi tugma orqali yoqiladi.\n'
             'To‘xtatilganda ekran, faol dastur va havola yuborilishi to‘xtaydi.', wraplength=480).pack(pady=5)

    def copy_extension_token():
        window.clipboard_clear()
        window.clipboard_append(monitor.token)
        messagebox.showinfo('Brauzerni ulash', 'Token nusxalandi. Ustoz LAN brauzer kengaytmasiga joylang.\n'
                            'Token faqat shu Student oynasi ochiq turganida amal qiladi.')

    try:
        monitor.serve_extension()
        tk.Button(window, text='Brauzer kengaytmasi uchun tokenni nusxalash', command=copy_extension_token).pack(pady=10)
    except OSError:
        tk.Label(window, text='Brauzer ulanish porti band. Boshqa Student nusxasini yoping.').pack()

    def finish(url=None, error=None):
        if error:
            label.config(text=error)
            return
        label.config(text='Teacher tasdiqlandi. Sinfga avtomatik kirilmoqda.\n'
                     'Ulanish ishlashi uchun ushbu oynani ochiq qoldiring.')
        start_button.config(state='normal')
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
            bridge, url = create_bridge(host, port, expected, join_password=password, on_login=monitor.attach_session)
            threading.Thread(target=bridge.serve_forever, daemon=True).start()
            window.after(0, lambda: finish(url=url))
        except Exception as exc:
            error = str(exc)
            window.after(0, lambda: finish(error=error))
    threading.Thread(target=connect, daemon=True).start()
    window.mainloop()
    monitor.close()


if __name__ == '__main__':
    main()
