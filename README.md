# Wireless Massage Chair

## Overview

This project uses a Raspberry Pi Pico W to provide a web interface for a massage chair controller over a 2.4 GHz Wi-Fi network. The Pico controls two outputs, GP0 and GP3, which switch external loads through MOSFETs. A linear voltage regulator allows the Pico to share the loads' 9 V supply.

## Features

### Software Features

- Control GP0 and GP3 individually or together from a browser on a device that can reach the Pico on the network.
- Turn outputs on or off, or pulse them for approximately three seconds.

### Hardware Features

- Use MOSFETs to switch external loads powered by a 9 V supply.
- Regulate the shared 9 V supply to 5 V for the Pico W.

## Technologies & Components

| Category | Technology |
|---|---|
| Hardware | Raspberry Pi Pico W, BS170 MOSFETs, 5 V linear voltage regulator (model to be confirmed) |
| Software | MicroPython |
| Tools | VS Code, KiCad |
| Other | Codex |

## Setup

### Hardware

1. Open [the communication schematic](schematics/CommunicationSchematic.kicad_sch) in KiCad and use it as the reference for component values and connections. The design includes a Pico W, two BS170 MOSFETs, a 5 V regulator, resistors, capacitors, LEDs, and a 9 V DC supply.
2. Before building, resolve a discrepancy: the schematic specifies an `L78L05_SOT89` regulator, while this README previously identified an LM7805C. These parts have different packages and ratings; confirm the actual part and its pinout, current capacity, and required capacitors before wiring. The repository does not establish which was used in the completed hardware.
3. With power disconnected, assemble and check the circuit against the confirmed schematic and component datasheets. Verify supply polarity, grounds, MOSFET pinouts, load current, and protection for the actual loads. Confirm the regulated voltage before connecting it to Pico W VSYS. Review the Pico's power-source arrangements before connecting USB and external power together.

The schematic and the information in this repository do not yet specify the chair's load connections or resolve the regulator discrepancy, so they are not sufficient to reproduce the complete physical build exactly.

### Software

1. Install Pico W-compatible MicroPython firmware on the board and connect to its serial console using a MicroPython-capable editor such as Thonny.
2. Copy `pico.py` to the Pico's filesystem. Create a file named `.env` in the working directory with the following contents, replacing the example values with your 2.4 GHz Wi-Fi credentials. Do not surround the values with quotes; the loader treats them as literal characters.

   ```text
   WIFI_SSID=your-network-name
   WIFI_PASSWORD=your-password
   ```

   Both values must be nonempty. Keep the credentials private; the file is not encrypted.
3. The script sets the Wi-Fi country code to `US`. Change `rp2.country("US")` in `pico.py` if another code is appropriate for your location.
4. Run `pico.py` on the Pico. Once it connects, open the printed `http://` address in a browser on a device that can reach the Pico on the same network.
5. Test the on, off, and pulse controls for GP0 and GP3. Refresh the page to update the displayed states. To start automatically on boot, save the script on the Pico as `main.py` and keep `.env` alongside it.

## Design & Implementation

### Hardware Design

The Raspberry Pi Pico W is the main controller. GP0 and GP3 control BS170 MOSFETs, which switch current from the 9 V DC supply to external loads. The MOSFETs do not automatically protect the Pico from every fault. Load current, 3.3 V gate drive, heat, and transient protection must be considered for the connected devices, especially inductive loads.

A linear regulator reduces the same 9 V supply to 5 V for the Pico W's VSYS input. The regulator model needs confirmation as described in Setup. Its input and output capacitors should follow its datasheet recommendations. Power-source wiring needs to be considered when USB and the external supply are connected at the same time.

### Software Design

MicroPython runs on the Pico W. The `network` module connects it to Wi-Fi, `machine` controls the GPIO pins, and `socket` and `select` support the web server. The browser page displays the output states and provides controls; refresh it to update the displayed states.

The server has no authentication. Use it only on a trusted network.

#### Functions

| Function | Inputs | Output | Description |
|---|---|---|---|
| `load_env(filename)` | File name; defaults to `.env` | Dictionary | Reads `KEY=value` entries from a file, including Wi-Fi credentials. |
| `set_outputs(names, action)` | Iterable of output names and an action (`on`, `off`, or `pulse`) | `None` | Sets the selected outputs and schedules a three-second deadline for a pulse. |
| `expire_pulses()` | None | `None` | Turns off outputs whose pulse deadlines have passed. |
| `connect_wifi()` | None; uses the loaded SSID and password | IP address string | Connects to Wi-Fi and returns the Pico's IP address. |
| `page()` | None | HTML string | Builds the control page with the current output states. |
| `serve()` | None | Does not normally return | Connects to Wi-Fi, serves requests, and checks pulse deadlines in a loop. |

## Media

🚧 Please Stand By 🚧

## Challenges & Lessons Learned

- **Relays and MOSFETs:** I learned how to switch current from a higher-voltage supply to an actuator or other device using a low-voltage control signal.
- **Voltage regulation:** I learned how to configure a linear voltage regulator and use capacitors to support stable operation.

## Future Improvements

- Expand pin functionality.
- Create the design for the rest of the chair.

## Project Status

The controller is complete. The design for the rest of the chair is future work.

## Author

Aiden Harrison

[GitHub Profile](https://github.com/missingno22)
