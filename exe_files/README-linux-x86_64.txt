APM Linux x86_64
================

This package is for 64-bit x86 Linux. It is not a Raspberry Pi ARM build.

Run
---

Extract the ZIP, open a terminal in the extracted APM-linux-x86_64 folder, and run:

    ./install_launcher.sh

This adds an APM Printer icon to your Applications menu. Click it to start the
server and automatically open the connection display in your browser. The app
icon uses the APM red and cream identity. You can also launch it from a terminal:

    ./APM

The app listens on port 5000 by default and opens http://127.0.0.1:5000/display
on this computer. Other devices on the same Wi-Fi can use the address shown there.
To use another port, start it with APM_PORT=5001 ./APM.

Runtime requirements
--------------------

- The folder must be writable. The app creates apm.db and uploads/ beside APM.
- CUPS and the lp command are required for printing.
- The Linux user running APM needs access to the Arduino USB serial device.
- Wi-Fi name detection uses iwgetid or nmcli when available.

The executable bundles Python and project dependencies, but does not bundle the
operating system's printer service, Wi-Fi tools, or hardware permissions.