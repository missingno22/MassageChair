"""Wi-Fi LED controller for a Raspberry Pi Pico W running MicroPython.

The LED anode (long leg) connects to GP0 through a current-limiting resistor;
the cathode (short leg) connects to physical pin 3 (GND).
"""

import network
import rp2
import socket
import select
from machine import Pin
from time import sleep, ticks_ms, ticks_add, ticks_diff


def load_env(filename=".env"):
    """Load simple KEY=value entries without needing an external package."""
    values = {}
    with open(filename) as env_file:
        for line in env_file:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
    return values


env = load_env()
WIFI_SSID = env.get("WIFI_SSID")
WIFI_PASSWORD = env.get("WIFI_PASSWORD")

if not WIFI_SSID or not WIFI_PASSWORD:
    raise RuntimeError("Set WIFI_SSID and WIFI_PASSWORD in .env before starting.")

outputs = {"gp0": Pin(0, Pin.OUT, value=0), "gp3": Pin(3, Pin.OUT, value=0)}
pulse_deadlines = {"gp0": None, "gp3": None}


def set_outputs(names, action):
    now = ticks_ms()
    for name in names:
        outputs[name].value(0 if action == "off" else 1)
        pulse_deadlines[name] = ticks_add(now, 3000) if action == "pulse" else None


def expire_pulses():
    now = ticks_ms()
    for name, deadline in pulse_deadlines.items():
        if deadline is not None and ticks_diff(now, deadline) >= 0:
            outputs[name].off()
            pulse_deadlines[name] = None


def connect_wifi():
    """Join the local Wi-Fi network and return the Pico W's IP address."""
    # The default worldwide-safe setting can exclude local hotspot channels.
    # This project is being used in the United States.
    rp2.country("US")
    # Identifies the board in the hotspot/router's connected-device list.
    network.hostname("pico-led")
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    # Keep the server responsive after it has connected.
    wlan.config(pm=0xA11140)

    if not wlan.isconnected():
        print("Connecting to Wi-Fi...")
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)

        for _ in range(30):  # Wait up to 30 seconds.
            if wlan.isconnected():
                break
            sleep(1)

    if not wlan.isconnected():
        raise RuntimeError(
            "Could not connect to Wi-Fi. Connection status: {}".format(
                wlan.status()
            )
        )

    ip_address = wlan.ifconfig()[0]
    print("Connected. Open http://{} in a browser".format(ip_address))
    return ip_address


def page():
    """Return the small control page shown in a web browser."""
    state0 = "ON" if outputs["gp0"].value() else "OFF"
    state3 = "ON" if outputs["gp3"].value() else "OFF"
    return """<!doctype html>
<html><head>
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
  <title>Pico W LED</title>
  <style>
    body {{ font-family: sans-serif; max-width: 28rem; margin: 3rem auto;
           text-align: center; background: #f7f7f7; }}
    button {{ border: 0; border-radius: .5rem; padding: 1rem 1.5rem;
             margin: .4rem; font-size: 1.1rem; color: white; cursor: pointer; }}
    .on {{ background: #16803c; }} .off {{ background: #a72525; }}
  </style>
</head><body>
  <h1>Pico W LED</h1>
  <h2>GP0: {}</h2>
  <a href=\"/gp0/on\"><button class=\"on\">On</button></a>
  <a href=\"/gp0/off\"><button class=\"off\">Off</button></a>
  <a href=\"/gp0/pulse\"><button class=\"on\">Pulse 3 seconds</button></a>
  <h2>GP3: {}</h2>
  <a href=\"/gp3/on\"><button class=\"on\">On</button></a>
  <a href=\"/gp3/off\"><button class=\"off\">Off</button></a>
  <a href=\"/gp3/pulse\"><button class=\"on\">Pulse 3 seconds</button></a>
  <h2>Both outputs</h2>
  <a href=\"/both/on\"><button class=\"on\">Both on</button></a>
  <a href=\"/both/off\"><button class=\"off\">Both off</button></a>
  <a href=\"/both/pulse\"><button class=\"on\">Pulse both 3 seconds</button></a>
  <p>Refresh the page to see the current state.</p>
</body></html>""".format(state0, state3)


def serve():
    connect_wifi()
    address = socket.getaddrinfo("0.0.0.0", 80)[0][-1]
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(address)
    server.listen(1)
    server.settimeout(0.1)
    print("Web server listening on port 80")

    while True:
        expire_pulses()
        try:
            client, _ = server.accept()
        except OSError:
            continue
        try:
            # Wait for the browser without delaying the pulse timers.
            poller = select.poll()
            poller.register(client, select.POLLIN)
            deadline = ticks_add(ticks_ms(), 5000)
            while not poller.poll(100):
                expire_pulses()
                if ticks_diff(ticks_ms(), deadline) >= 0:
                    raise OSError("Request timed out")
            client.settimeout(2)
            request = client.recv(1024).decode()
            request_line = request.split("\r\n", 1)[0]

            parts = request_line.split()
            if len(parts) >= 2 and parts[0] == "GET":
                path = parts[1].split("?")[0].strip("/").split("/")
                if len(path) == 2 and path[1] in ("on", "off", "pulse"):
                    target = "gp0" if path[0] == "led" else path[0]
                    if target == "both":
                        set_outputs(("gp0", "gp3"), path[1])
                    elif target in outputs:
                        set_outputs((target,), path[1])

            response = page()
            client.send("HTTP/1.1 200 OK\r\n")
            client.send("Content-Type: text/html; charset=utf-8\r\n")
            client.send("Connection: close\r\n\r\n")
            client.sendall(response)
        except Exception as error:
            print("Request error:", error)
        finally:
            client.close()


serve()
