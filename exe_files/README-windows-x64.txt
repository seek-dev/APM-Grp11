APM Windows x64
===============

This package is for 64-bit Windows. It is not a Raspberry Pi ARM build.

Build on Windows
----------------

Copy the full v3 folder to a 64-bit Windows computer with Python 3 installed.
Open PowerShell in that folder and run:

  powershell -ExecutionPolicy Bypass -File .\exe_files\build_windows.ps1

The script creates exe_files\dist\windows-x64\APM-windows-x64.zip.

Run
---

Extract the ZIP and double-click APM.exe. It starts the local web server and
opens the APM connection display in your default browser. If Windows Firewall
asks, allow access on the private Wi-Fi network so phones can reach the portal.

The app listens on port 5000. The laptop display is at
http://127.0.0.1:5000/display. Other devices on the same Wi-Fi use the address
shown on that page.

Included functions
------------------

- PDF upload, six-digit code lookup, print configuration, coin monitoring,
  payment status, and the Wi-Fi/portal QR display.
- Serial coin acceptors are detected through USB; set COIN_SERIAL_PORT if more
  than one serial device is connected.
- Printing uses the Windows default printer. Copies, A4/Letter paper, and
  color/monochrome are passed to SumatraPDF.

Requirements and notes
----------------------

- Select and configure a default printer in Windows before printing.
- Install SumatraPDF separately from its official website. It is not bundled
  with APM. The app searches standard install folders and PATH; set
  APM_SUMATRA_PATH to SumatraPDF.exe if installed elsewhere.
- The folder containing APM.exe must be writable; the app creates apm.db and
  uploads/ beside the executable.
- A coin acceptor connected to a Raspberry Pi GPIO is not supported by this
  Windows build; Arduino USB serial is supported.
- Windows Wi-Fi name detection uses netsh wlan. The SSID is shown only when
  Windows reports an active Wi-Fi connection.
