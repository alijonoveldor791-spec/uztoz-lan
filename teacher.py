import datetime
import hashlib
import os
import secrets
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import messagebox, simpledialog

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from werkzeug.security import generate_password_hash

from pairing import advertise, key_for, valid_join_code
from bridge import create_bridge


def main():
    window = tk.Tk()
    window.withdraw()
    directory = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'UstozLAN'
    directory.mkdir(parents=True, exist_ok=True)
    config = directory / 'teacher.json'
    import json
    settings = json.loads(config.read_text(encoding='utf-8')) if config.exists() else {}
    if not 2 <= settings.get('code_length', 0) <= 6:
        password = simpledialog.askstring('Teacher sozlash', 'Sinf uchun umumiy kod (2–6 belgi):', show='*')
        if not password:
            return
        if not valid_join_code(password):
            messagebox.showerror('Kod', 'Kod 2 tadan 6 tagacha belgidan iborat bo‘lishi kerak.')
            return
        confirm = simpledialog.askstring('Tasdiqlash', 'Umumiy parolni qayta kiriting:', show='*')
        if confirm != password:
            messagebox.showerror('Parol', 'Parollar mos kelmadi.')
            return
        config.write_text(json.dumps({'join_hash': generate_password_hash(password), 'discovery_key': key_for(password).hex(), 'secret': secrets.token_hex(32), 'code_length': len(password)}), encoding='utf-8')
    settings = json.loads(config.read_text(encoding='utf-8'))
    cert_path, key_path = directory / 'teacher.crt', directory / 'teacher.key'
    if not cert_path.exists() or not key_path.exists():
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'Ustoz LAN Teacher')])
        now = datetime.datetime.now(datetime.timezone.utc)
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
                .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(minutes=5))
                .not_valid_after(now + datetime.timedelta(days=3650)).sign(key, hashes.SHA256()))
        key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    cert = x509.load_pem_x509_certificate(cert_path.read_bytes())
    fingerprint = hashlib.sha256(cert.public_bytes(serialization.Encoding.DER)).hexdigest()
    import server
    server.app.secret_key = settings['secret']
    server.app.config['JOIN_HASH'] = settings['join_hash']
    server.root = directory / 'shared'
    server.root.mkdir(exist_ok=True)
    from werkzeug.serving import make_server
    httpd = make_server('0.0.0.0', 8765, server.app, threaded=True, ssl_context=(str(cert_path), str(key_path)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    threading.Thread(target=advertise, args=(bytes.fromhex(settings['discovery_key']), fingerprint), daemon=True).start()
    bridge, browser_url = create_bridge('127.0.0.1', 8765, fingerprint)
    threading.Thread(target=bridge.serve_forever, daemon=True).start()
    window.deiconify()
    window.title('Ustoz LAN — Teacher')
    tk.Label(window, text='Teacher ishlamoqda. Student dasturiga umumiy parolni kiriting.', padx=25, pady=15).pack()
    tk.Label(window, text='Teacher kirish kodi: ' + server.PIN).pack()
    tk.Button(window, text='Teacher oynasini ochish', command=lambda: webbrowser.open(browser_url)).pack(pady=15)
    window.mainloop()
    httpd.shutdown()
    bridge.shutdown()


if __name__ == '__main__':
    main()
