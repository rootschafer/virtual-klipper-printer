[![License](https://img.shields.io/github/license/mainsail-crew/virtual-klipper-printer.svg)](https://github.com/mainsail-crew/virtual-klipper-printer/blob/master/LICENSE 'License')
---
# Virtual-Klipper-Printer

This project provides a Docker container that simulates a Klipper 3D printer,
allowing you to test and develop Klipper Components without needing a physical
printer. It also includes Moonraker, a dummy webcam, and a pre-configured
Klipper instance.

---

## Setup Instructions
There are two ways to set up the Virtual-Klipper-Printer. You can use the
pre-built Docker image from GitHub Container Registry or build the image
yourself using the provided Dockerfile.

### Prerequisites
* Docker and Docker Compose installed on your system (see
  [Docker Installation Guide](https://docs.docker.com/get-docker/))
* A terminal or command line interface to run Docker commands

### Option 1: Using Pre-built Docker Image (Recommended)
The recommended way to set up the Virtual-Klipper-Printer is to use the
pre-built Docker image available on GitHub Container Registry. This method is
simpler and faster, as it does not require building the image yourself.

1. Clone this repository
2. Open a terminal in the cloned folder
3. Run `docker compose up -d` to build the docker image and start the container
   in detached mode

### Option 2: Building the Docker Image Yourself
This option allows you to build the Docker image from the provided Dockerfile.
This is useful if you want to customize the image or if you prefer to build it
yourself. It's possible to change the Klipper Repo URL with this method.

1. Clone this repository
2. Rename the `docker-compose.build.yml` file to `docker-compose.override.yml`
3. Edit the `docker-compose.override.yml` file to change the `KLIPPER_REPO_URL`
   variable to your desired Klipper repository URL (default is the official
   Klipper repository)
4. Open a terminal in the cloned folder
5. Run `docker compose up -d --build` to build the docker image and start the
   container in detached mode

---

## Configure a Dummy-Webcam
To configure a dummy-webcam, use the following URLs:
   * Stream: `http://localhost:8110/?action=stream`
   * Snapshot: `http://localhost:8110/?action=snapshot`

---

## Virtual Thermistor Sensors

The virtual-klipper-printer includes virtual thermistor sensors that provide realistic temperature simulation for heaters. These sensors can be linked to extruders and heated beds to simulate accurate thermal behavior without physical hardware.

### Features

- **Realistic thermal modeling**: First-order thermal response based on heater power
- **Configurable parameters**: Tune ambient temperature, heater power, thermal time constant, and noise
- **Heater linkage**: Automatically reads power from linked heaters (extruder/heater_bed)
- **Temperature bounds**: Clamps temperatures to realistic ranges (-20°C to 400°C)

### Configuration

Add virtual thermistor sensors to your `printer.cfg`:

```ini
# Virtual hotend sensor
[temperature_sensor virtual_hotend]
sensor_type: virtual_thermistor
ambient: 25.0           # °C ambient temperature
watts: 40.0             # effective heater power in watts
tau: 15.0               # thermal time constant in seconds
noise: 0.2              # ±°C random noise (0 = off)
sample_rate: 10.0       # update rate in Hz
heater: extruder        # link to specific heater (optional)

# Virtual bed sensor
[temperature_sensor virtual_bed]
sensor_type: virtual_thermistor
ambient: 25.0
watts: 120.0            # bed heaters are typically more powerful
tau: 40.0               # beds have slower thermal response
noise: 0.1
sample_rate: 5.0        # slower update rate for bed
heater: heater_bed

# Use virtual sensors in heater configurations
[extruder]
...
sensor_type: temperature_sensor
sensor_pin: virtual_hotend
...

[heater_bed]
...
sensor_type: temperature_sensor
sensor_pin: virtual_bed
...
```

### Parameter Tuning

- **`ambient`**: Starting temperature when heater is off (typically 25°C)
- **`watts`**: Effective heating power - higher values make heating faster
- **`tau`**: Thermal time constant - higher values make temperature changes slower
- **`noise`**: Random temperature variation - adds realism to readings
- **`sample_rate`**: How often to update temperature (Hz) - higher for more responsive simulation
- **`heater`**: Link to a specific heater to automatically read its power level

### Example Usage

1. Include the virtual thermistor configuration in your printer.cfg
2. Configure your heaters to use the virtual sensors
3. Start the printer and test with G-code commands:

```gcode
SET_HEATER_TEMPERATURE HEATER=extruder TARGET=210
SET_HEATER_TEMPERATURE HEATER=heater_bed TARGET=60
```

The virtual sensors will simulate realistic temperature ramps based on your heater power settings.

### Testing

Run the smoke test to verify the module works correctly:

```bash
# From the container
python3 /home/printer/klipper/klippy/scripts/smoke_test_virtual_thermistor.py

# Or from the host
docker exec -it printer python3 /home/printer/klipper/klippy/scripts/smoke_test_virtual_thermistor.py
```

---

## Common Docker commands
* Get all container IDs: `docker ps -a`
* Get only the ID of running containers: `docker ps`
* Access a containers shell: `docker exec -it <CONTAINER ID> bash`
* Start/Restart/Stop a container: `docker container start/restart/stop <CONTAINER ID>`
* Remove a container: `docker container rm <CONTAINER ID>`



# My Notes

To list all the important parts of the klippy.log file use:
```

$ docker exec -it printer bash

$ cat /home/printer/printer_data/logs/klippy.log | grep -v '^Stats ' | grep -v '^Resetting prediction variance ' | tail -n 100
```
