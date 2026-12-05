![alt text](assets/header.png "Sensor and Microcontroller")

# About

## Hardware Setup

- [Sensirion SCD40](https://sensirion.com/products/catalog/SCD40) - a photoacoustic sensor measuring CO2 levels with an accuracy of ±50 ppm in the range 0-40000 ppm
- [Feather S3](https://learn.adafruit.com/adafruit-esp32-s3-feather/overview) - a microcontroller with WiFi and Bluetooth support
  - https://esp32s3.com/getting-started.html
  - https://esp32s3.com/index.html#faq

## Software

The board runs CircuitPython. `code.py` reads the sensor every 15 seconds and sets the NeoPixel colour (green below 800 ppm, yellow below 1200 ppm, red above). It also sends each reading to a Home Assistant webhook (`HA_WEBHOOK_URL` in `.env`); if that fails it logs a warning, turns the blue LED on and keeps measuring. The sensor driver is in `lib/scd4`.

## Development information

Wi-Fi settings live in a `.env` file that is not committed. Create it once:

```bash
cp .env.template .env   # then fill in WIFI_SSID and WIFI_PASSWORD
```

Edit the code in this repo, then copy it to the board (it shows up as the `CIRCUITPY` drive and reloads on its own):

```bash
./macos_sync.sh
```

On Linux the drive is mounted somewhere else (e.g. `/media/$USER/CIRCUITPY`); adjust `dest` in the script.

## CO2 levels

[Source](https://www.kane.co.uk/knowledge-centre/what-are-safe-levels-of-co-and-co2-in-rooms)

| CO₂ Concentration | Effects                                                                                                                                                  |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 250-400 ppm       | Normal background concentration in outdoor ambient air                                                                                                   |
| 400-1,000 ppm     | Concentrations typical of occupied indoor spaces with good air exchange                                                                                  |
| 1,000-2,000 ppm   | Complaints of drowsiness and poor air                                                                                                                    |
| 2,000-5,000 ppm   | Headaches, sleepiness and stagnant, stale, stuffy air. Poor concentration, loss of attention, increased heart rate and slight nausea may also be present |
| 5,000 ppm         | Workplace exposure limit (as 8-hour TWA) in most jurisdictions                                                                                           |
| >40,000 ppm       | Exposure may lead to serious oxygen deprivation resulting in permanent brain damage, coma, even death                                                    |
