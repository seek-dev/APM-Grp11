from flask import Flask, render_template, request, jsonify, send_file, abort
from werkzeug.utils import secure_filename
from pathlib import Path
from datetime import datetime
from io import BytesIO
from pypdf import PdfReader
import os
import sys
import sqlite3
import secrets
import subprocess
import socket
import threading
import uuid
import shutil
import time
import webbrowser

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
    RESOURCE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent
    RESOURCE_DIR = BASE_DIR

UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
DB_PATH = BASE_DIR / "apm.db"

app = Flask(
    __name__,
    template_folder=str(RESOURCE_DIR / "templates"),
    static_folder=str(RESOURCE_DIR / "static"),
)
app.config.update(MAX_CONTENT_LENGTH=25 * 1024 * 1024)

PRICE_PER_PAGE = 1.0
active_session_id = None


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            code TEXT UNIQUE,
            filename TEXT,
            stored_name TEXT,
            pages INTEGER DEFAULT 0,
            copies INTEGER DEFAULT 1,
            color TEXT DEFAULT 'Black and White',
            paper_size TEXT DEFAULT 'A4',
            cost REAL DEFAULT 0,
            paid REAL DEFAULT 0,
            status TEXT DEFAULT 'configured',
            print_progress INTEGER DEFAULT 0,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS print_jobs (
            id TEXT PRIMARY KEY,
            session_id TEXT,
            state TEXT,
            message TEXT,
            created_at TEXT
        );
        """)


def valid_pdf(path):
    try:
        if path.read_bytes()[:5] != b"%PDF-":
            return False
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            return False
        return len(reader.pages)
    except Exception:
        return False


def get_network_info():
    ssid = ""
    if sys.platform == "win32":
        try:
            result = subprocess.run(
                ["netsh", "wlan", "show", "interfaces"],
                capture_output=True,
                text=True,
                timeout=3,
            )
            for line in result.stdout.splitlines():
                key, separator, value = line.partition(":")
                if separator and key.strip() == "SSID":
                    ssid = value.strip()
                    break
        except (OSError, subprocess.SubprocessError):
            pass
    else:
        try:
            result = subprocess.run(["iwgetid", "-r"], capture_output=True, text=True, timeout=2)
            ssid = result.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass
        if not ssid:
            try:
                result = subprocess.run(["nmcli", "-t", "-f", "ACTIVE,SSID", "dev", "wifi"], capture_output=True, text=True, timeout=2)
                ssid = next((line.split(":", 1)[1] for line in result.stdout.splitlines() if line.startswith("yes:")), "")
            except (OSError, subprocess.SubprocessError):
                pass
    ip_address = ""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route_socket:
            route_socket.connect(("192.0.2.1", 80))
            ip_address = route_socket.getsockname()[0]
    except OSError:
        pass
    port = os.getenv("APM_PORT", "5000")
    return {
        "ssid": ssid or "Wi-Fi not detected",
        "ip": ip_address or "Not connected",
        "url": f"http://{ip_address}:{port}" if ip_address else "Network address unavailable",
    }


def generate_code():
    while True:
        code = f"{secrets.randbelow(1000000):06d}"
        with db() as conn:
            if conn.execute("SELECT 1 FROM sessions WHERE code=?", (code,)).fetchone() is None:
                return code


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/display")
def network_display():
    return render_template("network_display.html", network=get_network_info())


@app.route("/api/network-info")
def network_info():
    return jsonify(get_network_info())


@app.route("/api/network-qr")
def network_qr():
    network = get_network_info()
    if not network["url"].startswith("http://"):
        return jsonify({"error": "Network address unavailable."}), 503

    return qr_svg_response(network["url"])


@app.route("/api/wifi-qr")
def wifi_qr():
    ssid = get_network_info()["ssid"]
    if ssid == "Wi-Fi not detected":
        return jsonify({"error": "Wi-Fi network unavailable."}), 503

    escaped_ssid = ssid.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace(":", "\\:").replace('"', '\\"')
    return qr_svg_response(f"WIFI:T:nopass;S:{escaped_ssid};;")


def qr_svg_response(payload):
    import qrcode
    from qrcode.image.svg import SvgPathImage

    image = qrcode.make(payload, image_factory=SvgPathImage, box_size=8, border=4)
    output = BytesIO()
    image.save(output)
    output.seek(0)
    return send_file(output, mimetype="image/svg+xml", max_age=0)


def windows_sumatra_path():
    configured = os.getenv("APM_SUMATRA_PATH")
    candidates = [Path(configured)] if configured else []
    candidates.extend((RESOURCE_DIR / "SumatraPDF.exe", BASE_DIR / "SumatraPDF.exe"))
    for variable in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        root = os.getenv(variable)
        if root:
            candidates.append(Path(root) / "SumatraPDF" / "SumatraPDF.exe")
    located = shutil.which("SumatraPDF.exe")
    if located:
        candidates.append(Path(located))
    return next((candidate for candidate in candidates if candidate.is_file()), None)


def printer_backend_available():
    if sys.platform == "win32":
        return windows_sumatra_path() is not None
    return shutil.which("lp") is not None


def build_print_command(path, row):
    if sys.platform == "win32":
        sumatra = windows_sumatra_path()
        if sumatra is None:
            raise FileNotFoundError("Bundled SumatraPDF.exe is missing.")
        paper_size = {"A4": "A4", "Letter": "letter"}.get(row["paper_size"], "A4")
        settings = [f"{row['copies']}x", "fit", f"paper={paper_size}"]
        settings.append("color" if row["color"] == "Colored" else "monochrome")
        return [
            str(sumatra),
            "-print-to-default",
            "-silent",
            "-print-settings",
            ",".join(settings),
            str(path),
        ]

    lp = shutil.which("lp")
    if not lp:
        raise FileNotFoundError("The CUPS lp command is unavailable.")
    command = [lp, "-n", str(row["copies"]), "-o", "media=" + row["paper_size"]]
    command.extend(["-o", "ColorModel=Gray"] if row["color"] == "Black and White" else ["-o", "ColorModel=RGB"])
    command.append(str(path))
    return command


@app.route("/api/upload", methods=["POST"])
def upload():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify({"error": "Please choose a PDF file."}), 400
    filename = secure_filename(file.filename)
    if not filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only PDF files are accepted."}), 400
    stored_name = f"{uuid.uuid4().hex}.pdf"
    path = UPLOAD_DIR / stored_name
    file.save(path)
    pages = valid_pdf(path)
    if not pages:
        path.unlink(missing_ok=True)
        return jsonify({"error": "The PDF is invalid or corrupted."}), 400
    session_id = uuid.uuid4().hex
    code = generate_code()
    now = datetime.now().isoformat(timespec="seconds")
    with db() as conn:
        conn.execute("""INSERT INTO sessions
            (id, code, filename, stored_name, pages, created_at)
            VALUES (?, ?, ?, ?, ?, ?)""", (session_id, code, filename, stored_name, pages, now))
    return jsonify({"session_id": session_id, "code": code, "filename": filename, "pages": pages})


@app.route("/api/session/<session_id>/configure", methods=["POST"])
def configure(session_id):
    global active_session_id
    data = request.get_json(silent=True) or {}
    try:
        copies = max(1, min(99, int(data.get("copies", 1))))
    except (TypeError, ValueError):
        copies = 1
    paper_size = str(data.get("paper_size", "A4"))
    color = str(data.get("color", "Black and White"))
    if color not in ("Black and White", "Colored"):
        color = "Black and White"
    if paper_size not in ("A4", "Letter"):
        paper_size = "A4"
    with db() as conn:
        row = conn.execute("SELECT pages FROM sessions WHERE id=?", (session_id,)).fetchone()
        if not row:
            return jsonify({"error": "Session not found."}), 404
        price_per_page = PRICE_PER_PAGE if color == "Black and White" else PRICE_PER_PAGE * 2
        cost = row["pages"] * copies * price_per_page
        conn.execute("""UPDATE sessions SET copies=?, paper_size=?, color=?, cost=?, paid=0,
                        status='ready' WHERE id=?""", (copies, paper_size, color, cost, session_id))
        session = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
    active_session_id = session_id
    return jsonify(dict(session))


@app.route("/api/session/<session_id>")
def session_status(session_id):
    with db() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
    if not row:
        return jsonify({"error": "Session not found."}), 404
    data = dict(row)
    remaining = max(0.0, round(data["cost"] - data["paid"], 2))
    data.update({"inserted": data["paid"], "remaining": remaining,
                 "payment_status": "READY TO PRINT" if remaining == 0 else "STILL PAYING"})
    return jsonify(data)


@app.route("/api/coins/add", methods=["POST"])
def add_coin():
    global active_session_id
    data = request.get_json(silent=True) or {}
    try:
        amount = max(0.0, float(data.get("amount", 1.0)))
    except (TypeError, ValueError):
        amount = 0.0
    if not active_session_id:
        return jsonify({"error": "No active printing session."}), 409
    with db() as conn:
        row = conn.execute("SELECT cost, paid, status FROM sessions WHERE id=?", (active_session_id,)).fetchone()
        if not row or row["status"] not in ("ready",):
            return jsonify({"error": "Payment is not currently accepting coins."}), 409
        inserted = min(row["cost"], round(row["paid"] + amount, 2))
        conn.execute("UPDATE sessions SET paid=? WHERE id=?", (inserted, active_session_id))
    return jsonify({"inserted": inserted, "remaining": max(0.0, round(row["cost"] - inserted, 2)),
                    "status": "READY TO PRINT" if inserted >= row["cost"] else "STILL PAYING"})


@app.route("/api/session/<session_id>/print", methods=["POST"])
def print_session(session_id):
    if not printer_backend_available():
        return jsonify({"error": "The printer service is unavailable."}), 503
    with db() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        if not row:
            return jsonify({"error": "Session not found."}), 404
        if row["paid"] + 1e-9 < row["cost"]:
            return jsonify({"error": "Payment is incomplete."}), 409
        if row["status"] in ("printing", "completed"):
            return jsonify(dict(row)), 409
        conn.execute("UPDATE sessions SET status='printing', print_progress=0 WHERE id=?", (session_id,))

    job_id = uuid.uuid4().hex
    now = datetime.now().isoformat(timespec="seconds")
    with db() as conn:
        conn.execute("INSERT INTO print_jobs (id, session_id, state, message, created_at) VALUES (?, ?, 'printing', 'Preparing print job', ?)",
                     (job_id, session_id, now))
    threading.Thread(target=execute_print_job, args=(session_id, job_id), daemon=True).start()
    return jsonify({"job_id": job_id, "status": "printing", "message": "Your file is printing."})


def execute_print_job(session_id, job_id):
    with db() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
    path = UPLOAD_DIR / row["stored_name"]
    try:
        command = build_print_command(path, row)
        result = subprocess.run(command, capture_output=True, text=True, timeout=20)
        if result.returncode == 0:
            progress = 35
            state, message = "printing", "Print job submitted to the printer."
            with db() as conn:
                conn.execute("UPDATE sessions SET print_progress=? WHERE id=?", (progress, session_id))

            time.sleep(2)
            state, message, progress = "completed", "Printing completed successfully.", 100
        else:
            state, message, progress = "failed", result.stderr.strip() or "The printer could not complete the job.", 0
    except Exception as exc:
        state, message, progress = "failed", str(exc), 0
    with db() as conn:
        conn.execute("UPDATE sessions SET status=?, print_progress=? WHERE id=?", (state, progress, session_id))
        conn.execute("UPDATE print_jobs SET state=?, message=? WHERE id=?", (state, message, job_id))


@app.route("/api/session/<session_id>/progress")
def progress(session_id):
    with db() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
    if not row:
        return jsonify({"error": "Session not found."}), 404
    return jsonify({"status": row["status"], "progress": row["print_progress"],
                   "filename": row["filename"], "pages": row["pages"] * row["copies"],
                   "copies": row["copies"], "color": row["color"], "paper_size": row["paper_size"]})


def open_display_when_ready(port):
    url = f"http://127.0.0.1:{port}/display"
    for _ in range(40):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                break
        except OSError:
            time.sleep(0.25)
    else:
        print(f"Open {url} in a browser to view the connection display")
        return

    try:
        if not webbrowser.open(url):
            print(f"Open {url} in a browser to view the connection display")
    except webbrowser.Error as exc:
        print(f"Could not open a browser: {exc}. Open {url} manually")


if __name__ == "__main__":
    init_db()
    coin_port = os.getenv("COIN_SERIAL_PORT")
    from hardware.coin_monitor import serial_monitor

    coin_baud = int(os.getenv("COIN_SERIAL_BAUD", "9600"))
    threading.Thread(
        target=serial_monitor,
        args=(coin_port, coin_baud),
        name="coin-serial-monitor",
        daemon=True,
    ).start()
    if coin_port:
        print(f"Starting Arduino coin reader on {coin_port} at {coin_baud} baud")
    else:
        print(f"Auto-detecting Arduino USB serial port at {coin_baud} baud")
    port = int(os.getenv("APM_PORT", "5000"))
    if getattr(sys, "frozen", False):
        threading.Thread(target=open_display_when_ready, args=(port,), daemon=True).start()
    app.run(host="0.0.0.0", port=port)
