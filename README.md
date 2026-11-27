# APM V3

A headless, coin-operated PDF printing web application.

## Run

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Flask automatically detects a connected Arduino USB serial device and retries
if it is unplugged or not yet connected. Open `http://<raspberry-pi-ip>:5000`.
On the host laptop, open `http://127.0.0.1:5000/display` for the Wi-Fi name and
current address to share with users.

## USB coin controller

Upload `hardware/arduino_coin_controller.ino` to an Arduino Uno or Nano. It
groups the acceptor's pulse train and sends one `C:<amount>` line over USB at
9600 baud. The default is one peso per pulse; change `PESOS_PER_PULSE` in the
sketch to match the coin acceptor's configuration.

Connect the acceptor's pulse output to Arduino D2 through an optocoupler or
another suitable level shifter. The Arduino input uses its internal pull-up and
expects an active-low pulse. Do not connect a 12 V coin-acceptor output directly
to an Arduino pin. Connect the Arduino to the computer with its USB cable.

If multiple USB serial devices are connected, set `COIN_SERIAL_PORT` to select
the Arduino (for example, `/dev/ttyACM0` on Linux or `COM3` on Windows). The
app starts the serial monitor in the background, so you do not need to launch
`coin_monitor.py` separately:

```bash
COIN_SERIAL_PORT=/dev/ttyACM0 python app.py
```

Set `COIN_SERIAL_BAUD` if you change the sketch's baud rate. Keep the Arduino
IDE Serial Monitor closed while the app is running. `COIN_VALUE` is used only
as a fallback for older controllers that send an empty or invalid `C:` value.

## GPIO coin monitor

Set a GPIO coin input:

```bash
COIN_GPIO=5 COIN_VALUE=1 python hardware/coin_monitor.py
```

The monitor sends each accepted coin to the backend. Printing is enabled only after the backend receives enough payment.
