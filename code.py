"""CO2 monitor: reads an SCD4x sensor and shows the CO2 level on the NeoPixel."""

import json
import ssl
import time

import board
import microcontroller
import neopixel
import socketpool
import wifi
from watchdog import WatchDogMode

import feathers3
import scd4

MEASURE_INTERVAL_S = 15
HTTP_TIMEOUT_S = 5
# The board resets itself when the loop has not completed for this long.
# Must be longer than one worst-case pass (sensor wait + Wi-Fi + HTTP + sleep).
WATCHDOG_TIMEOUT_S = 90


def load_env(file_path=".env"):
    """Read KEY=VALUE lines from the settings file. A missing file gives no settings."""
    env_vars = {}
    try:
        with open(file_path, "r") as file:
            for line in file:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    env_vars[key.strip()] = value.strip()
    except OSError:
        print(f"No {file_path} file found, continuing without Wi-Fi")
    return env_vars


def ensure_wifi():
    """Connect to Wi-Fi unless already connected. Raises when that fails."""
    if wifi.radio.ipv4_address is not None:
        return
    ssid = env_vars.get("WIFI_SSID")
    if not ssid:
        raise RuntimeError("WIFI_SSID is not set in .env")
    wifi.radio.connect(ssid, env_vars.get("WIFI_PASSWORD"))
    print(f"Connected to WIFI {ssid}")


def post_json(url, payload):
    """Send payload as an HTTP(S) POST and return the response status code."""
    scheme, rest = url.split("://", 1)
    slash = rest.find("/")
    host_port, path = (rest, "/") if slash < 0 else (rest[:slash], rest[slash:])
    if ":" in host_port:
        host, port = host_port.split(":", 1)
        port = int(port)
    else:
        host, port = host_port, 443 if scheme == "https" else 80

    body = json.dumps(payload)
    request = (
        "POST {} HTTP/1.1\r\n"
        "Host: {}\r\n"
        "Content-Type: application/json\r\n"
        "Content-Length: {}\r\n"
        "Connection: close\r\n\r\n"
        "{}"
    ).format(path, host_port, len(body), body).encode()

    sock = pool.socket(pool.AF_INET, pool.SOCK_STREAM)
    try:
        sock.settimeout(HTTP_TIMEOUT_S)
        if scheme == "https":
            sock = ssl_context.wrap_socket(sock, server_hostname=host)
        sock.connect((host, port))
        sent = 0
        while sent < len(request):
            sent += sock.send(request[sent:])
        reply = bytearray(32)
        count = sock.recv_into(reply)
        # Status line looks like "HTTP/1.1 200 OK"
        return int(bytes(reply[:count]).split(b" ")[1])
    finally:
        sock.close()


def report(co2, temperature, relative_humidity):
    """Send one reading to Home Assistant. Returns False (and warns) when that fails."""
    if not webhook_url:
        return False
    try:
        ensure_wifi()
        status = post_json(
            webhook_url,
            {
                "co2": co2,
                "temperature": round(temperature, 2),
                "humidity": round(relative_humidity, 2),
            },
        )
        if status != 200:
            raise RuntimeError(f"HTTP {status}")
        return True
    except Exception as e:
        print(f"WARNING - reading not sent to Home Assistant: {e}")
        return False


def get_rgb_values(co2):
    if co2 < 800:
        return (0, 255, 0)  # green
    elif co2 < 1200:
        return (255, 255, 0)  # yellow
    else:
        return (255, 0, 0)  # red


env_vars = load_env()
webhook_url = env_vars.get("HA_WEBHOOK_URL")
if not webhook_url:
    print("HA_WEBHOOK_URL is not set in .env, readings are not sent anywhere")
pool = socketpool.SocketPool(wifi.radio)
ssl_context = ssl.create_default_context()

pixel = neopixel.NeoPixel(
    board.NEOPIXEL, 1, brightness=0.3, auto_write=True, pixel_order="GRB"
)

# Turn on the power to the NeoPixel
feathers3.set_ldo2_power(True)

device = None


def start_sensor():
    """(Re)start measuring. Safe to call after the sensor lost power or was unplugged."""
    global device
    if device is None:
        device = scd4.SCD4X(quiet=False)
    else:
        device.stop_periodic_measurement()
    device.start_periodic_measurement()


watchdog = microcontroller.watchdog
watchdog.timeout = WATCHDOG_TIMEOUT_S
watchdog.mode = WatchDogMode.RESET

measuring = False
while True:
    watchdog.feed()
    try:
        if not measuring:
            start_sensor()
            measuring = True

        co2, temperature, relative_humidity, timestamp = device.measure()
        print(
            f"co2:{co2} ppm, T:{temperature} C, humid: {relative_humidity} %, timestamp: {timestamp} s"
        )

        pixel[0] = get_rgb_values(co2)

        # Blue LED on means the last reading did not reach Home Assistant
        delivered = report(co2, temperature, relative_humidity)
        feathers3.led_set(not delivered)

    except Exception as e:
        # The sensor forgets it was measuring when it loses power, so start it
        # again on the next pass instead of polling a sensor that sits idle.
        print(f"ERROR - {e}")
        print("Restarting the sensor on the next attempt...")
        measuring = False

    time.sleep(MEASURE_INTERVAL_S)
