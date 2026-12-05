"""CO2 monitor: reads an SCD4x sensor and shows the CO2 level on the NeoPixel."""

import time

import board
import neopixel
import wifi

import feathers3
import scd4

MEASURE_INTERVAL_S = 15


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


def connect_wifi(env_vars):
    ssid = env_vars.get("WIFI_SSID")
    if not ssid:
        return
    try:
        wifi.radio.connect(ssid, env_vars.get("WIFI_PASSWORD"))
        print(f"Connected to WIFI {ssid}")
    except Exception as e:
        print("Failed to connect to WIFI!", e)


def get_rgb_values(co2):
    if co2 < 800:
        return (0, 255, 0)  # green
    elif co2 < 1200:
        return (255, 255, 0)  # yellow
    else:
        return (255, 0, 0)  # red


connect_wifi(load_env())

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


measuring = False
while True:
    try:
        if not measuring:
            start_sensor()
            measuring = True

        co2, temperature, relative_humidity, timestamp = device.measure()
        print(
            f"co2:{co2} ppm, T:{temperature} C, humid: {relative_humidity} %, timestamp: {timestamp} s"
        )

        pixel[0] = get_rgb_values(co2)
        feathers3.led_blink()

    except Exception as e:
        # The sensor forgets it was measuring when it loses power, so start it
        # again on the next pass instead of polling a sensor that sits idle.
        print(f"ERROR - {e}")
        print("Restarting the sensor on the next attempt...")
        measuring = False

    time.sleep(MEASURE_INTERVAL_S)
