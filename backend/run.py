"""
Start everything with one command (or double-click start.bat):

    venv\\Scripts\\python.exe -m backend.run            (--no-browser: do not open the dashboard)

  http://localhost:8000    dashboard, this PC only
  https://<PC address>:8443  camera page for a phone on the same WiFi (link and QR code are on the dashboard)
"""

import ipaddress
import secrets
import socket
import sys
import threading
import webbrowser
from datetime import datetime, timedelta, timezone

import segno
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

from .app import ROOT, create_app
from .live import Live, create_phone_app

PORT, PHONE_PORT = 8000, 8443


def lan_ip():
    """Address of the interface that leads to the router. connect() on UDP sends nothing."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def certificate(folder, ip):
    """Self-signed, made again when the PC's address changes."""
    cert, key = folder / f"phone_{ip}.crt", folder / "phone.key"
    if cert.exists() and key.exists():
        return cert, key
    for old in folder.glob("phone_*.crt"):
        old.unlink()
    k = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Biodiversity Monitor")])
    now = datetime.now(timezone.utc)
    c = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(k.public_key())
         .serial_number(x509.random_serial_number())
         .not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=365))
         .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(ip))]), False)
         .sign(k, hashes.SHA256()))
    key.write_bytes(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                    serialization.NoEncryption()))
    cert.write_bytes(c.public_bytes(serialization.Encoding.PEM))
    return cert, key


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", PORT)) == 0:
            sys.exit(f"Port {PORT} is in use: the project is probably running already, open http://localhost:{PORT}")
    folder = ROOT / "data" / "app"
    folder.mkdir(parents=True, exist_ok=True)
    ip, key = lan_ip(), secrets.token_urlsafe(9)
    cert, cert_key = certificate(folder, ip)
    url = f"https://{ip}:{PHONE_PORT}/?k={key}"
    live = Live()
    phone = uvicorn.Server(uvicorn.Config(create_phone_app(live, key), host=ip, port=PHONE_PORT, access_log=False,
                                          log_level="warning", ssl_certfile=str(cert), ssl_keyfile=str(cert_key)))
    threading.Thread(target=live.start, daemon=True).start()
    threading.Thread(target=phone.run, daemon=True).start()
    if "--no-browser" not in sys.argv:
        threading.Timer(2, webbrowser.open, [f"http://localhost:{PORT}"]).start()
    print(f"Dashboard: http://localhost:{PORT}\nPhone:     {url}\nCtrl+C stops it.", flush=True)
    app = create_app(live=live, phone={"url": url, "qr": segno.make(url).svg_data_uri(scale=5, border=2, light="white")})
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
