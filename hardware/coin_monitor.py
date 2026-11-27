"""Coin acceptor monitor for APM V3.

Can automatically find a USB serial coin controller or use GPIO when run directly.
This process posts coin pulses to the Flask API so browser code never trusts payments.
"""

import os
import time
import urllib.request
import urllib.error
import json

API_URL = os.getenv("APM_API_URL", "http://127.0.0.1:5000/api/coins/add")
COIN_VALUE = float(os.getenv("COIN_VALUE", "1.0"))


def report_coin(amount=COIN_VALUE):
    data = json.dumps({"amount": amount}).encode()
    request = urllib.request.Request(API_URL, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(request, timeout=3) as response:
        response.read()


def gpio_monitor():
    from gpiozero import Button
    gpio = int(os.getenv("COIN_GPIO", "5"))
    coin = Button(gpio, pull_up=True, bounce_time=0.05)
    print(f"Watching coin signal on GPIO {gpio}")
    while True:
        coin.wait_for_press()
        report_coin()
        print(f"Coin accepted: ₱{COIN_VALUE:.2f}")


def discover_serial_port():
    from serial.tools import list_ports

    ports = [port for port in list_ports.comports() if port.vid is not None]
    if len(ports) == 1:
        return ports[0].device

    recognizable = ("arduino", "ch340", "cp210", "ftdi", "usb serial", "usb-serial")
    matches = [
        port for port in ports
        if any(name in f"{port.description} {port.manufacturer}".lower() for name in recognizable)
    ]
    if len(matches) == 1:
        return matches[0].device
    return None


def serial_monitor(port=None, baud=None):
    try:
        import serial
    except ImportError:
        print("PySerial is missing; install dependencies with .venv/bin/python -m pip install -r requirements.txt")
        return
    port = port or os.getenv("COIN_SERIAL_PORT")
    baud = baud or int(os.getenv("COIN_SERIAL_BAUD", "9600"))
    last_scan_notice = 0.0
    while True:
        selected_port = port or discover_serial_port()
        if not selected_port:
            now = time.monotonic()
            if now - last_scan_notice >= 10:
                print("No unique Arduino USB serial device found; scanning again")
                last_scan_notice = now
            time.sleep(2)
            continue
        last_scan_notice = 0.0

        try:
            with serial.Serial(selected_port, baud, timeout=0.1) as arduino:
                print(f"Watching coin controller on {selected_port}")
                while True:
                    line = arduino.readline().decode(errors="ignore").strip()
                    if not line.startswith("C:"):
                        continue
                    try:
                        amount = float(line[2:])
                    except ValueError:
                        amount = COIN_VALUE
                    if amount <= 0:
                        amount = COIN_VALUE
                    try:
                        report_coin(amount)
                        print(f"Coin accepted: ₱{amount:.2f}")
                    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
                        print(f"Could not report coin to Flask: {exc}")
        except (serial.SerialException, OSError) as exc:
            print(f"Serial connection to {selected_port} failed: {exc}; scanning again")
        time.sleep(2)


if __name__ == "__main__":
    if os.getenv("COIN_SERIAL_PORT"):
        serial_monitor()
    else:
        gpio_monitor()
