"""Password-authenticated LAN discovery. No passwords are sent over UDP."""
import hashlib
import hmac
import json
import secrets
import socket
import time

PORT = 38765


def valid_join_code(code):
    return isinstance(code, str) and 2 <= len(code) <= 6


def key_for(password):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), b'Ustoz-LAN-discovery-v1', 200000)


def signature(key, payload):
    return hmac.new(key, json.dumps(payload, sort_keys=True, separators=(',', ':')).encode(), hashlib.sha256).hexdigest()


def advertise(key, fingerprint):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(('', PORT))
    while True:
        raw, address = sock.recvfrom(4096)
        try:
            query = json.loads(raw)
            nonce = query['nonce']
            if query.get('type') != 'ustoz-find-v1' or not isinstance(nonce, str) or len(nonce) != 64:
                continue
            body = {'nonce': nonce, 'port': 8765, 'fingerprint': fingerprint, 'type': 'ustoz-teacher-v1'}
            sock.sendto(json.dumps({'body': body, 'mac': signature(key, body)}).encode(), address)
        except (ValueError, KeyError, TypeError):
            continue


def discover(password, timeout=8):
    key = key_for(password)
    nonce = secrets.token_hex(32)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(1)
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            sock.sendto(json.dumps({'type': 'ustoz-find-v1', 'nonce': nonce}).encode(), ('255.255.255.255', PORT))
            try:
                raw, address = sock.recvfrom(4096)
                reply = json.loads(raw)
                body = reply['body']
                if (body.get('nonce') == nonce and body.get('type') == 'ustoz-teacher-v1'
                        and body.get('port') == 8765 and len(body.get('fingerprint', '')) == 64
                        and hmac.compare_digest(reply['mac'], signature(key, body))):
                    return address[0], body['port'], body['fingerprint']
            except (socket.timeout, ValueError, KeyError, TypeError):
                continue
    raise RuntimeError('Teacher topilmadi. Parol, Private tarmoq va firewall sozlamalarini tekshiring.')
