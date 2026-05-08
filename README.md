# DataWatcher — Sigicom C22 Data Utility

A Python-based tool for extracting and managing data from Sigicom C22 vibration sensors. Designed to run 24/7 on a shared server, supporting both automatic real-time data collection and manual historical data downloads across multiple projects and sensors.

---

## Overview

DataWatcher enables users to:

- Look up sensors under a project by providing a project ID
- Look up which project a sensor belongs to by providing a sensor ID
- Automatically download sensor data in real time using a socket-based webhook mechanism
- Manually download and plot historical data for any configured sensor

The tool is compiled to a `.exe` and operated via a terminal window on a shared Windows server.

---

## Requirements

- Python 3.10+
- Dependencies (install via `pip install -r requirements.txt`):
  - `requests`
  - `pandas`
  - `matplotlib`
  - `pytz`
  - `python-dotenv`
  - `tzlocal`

---

## Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd <repo-folder>
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Create your `.env` file

Copy `.env.example` to `.env` and fill in your API credentials. This file is excluded from version control and must be created manually on each deployment machine.

```
SIGICOM_USER=user
SIGICOM_TOKEN=your_api_token_here
SIGICOM_IP=sigicom_server_ip_address_listened
```

Never commit `.env` to git. The `.gitignore` already excludes it.

### 4. Configure `serial.txt`

Copy `serial.example.txt` to `serial.txt` and fill in your deployment settings.

```
IP Address: <your server external IP>
Port Number: <your port>
Output Path: <full path to output folder>
Include Frequency: 0

####### Project Name #######
123456
123457
```

Field descriptions:

| Field | Description |
|---|---|
| `IP Address` | External IP of the server running DataWatcher |
| `Port Number` | Port the socket listener binds to |
| `Output Path` | Full path where exported data files are saved |
| `Include Frequency` | Set to `1` to include frequency data in exports, `0` to exclude |
| Sensor IDs | One sensor serial number per line, grouped by project using `#` comments |

> **Note:** Server timezone is auto-detected from the machine running the tool. Any changes to `serial.txt` require a tool restart to take effect.

### 5. Run the tool

```bash
python main.py
```

Or run the compiled `.exe` directly from the terminal.

---

## Architecture

The diagram below shows how the source files relate to each other, the external Infranet API, and the runtime config files.

![DataWatcher Architecture](assets/architecture.png)

---

## How the Socket + select() Mechanism Works

DataWatcher uses a TCP socket to receive real-time push notifications from the Sigicom API server. Understanding why this is designed with `select()` is important for anyone maintaining the tool.

**The problem with a naive implementation** is a pattern called a busy-wait loop — where the program checks for incoming connections thousands of times per second with no pause, causing 100% CPU usage even when idle. This was the root cause of the server slowdown in v2.2.0.

**The fix** uses Python's `select()` function, which hands the waiting responsibility to the operating system. Python pauses completely until either a connection arrives or a 1-second timeout expires — whichever comes first. CPU usage drops to near zero while idle.

When multiple sensors send notifications at the same time, the OS handles this via a connection queue — connections wait in line and are served one at a time by `s.accept()`.

![Socket and select() Mechanism](assets/socket_select.png)

---

## Project Structure

```
├── main.py                  # Entry point and dispatch loop
├── menu_handlers.py         # Menu handler functions for all 4 options
├── DataWatcher_helper.py    # Socket listener, select() loop, hourly trigger
├── api_client.py            # All HTTP requests to Infranet API
├── exporter.py              # Data file writing with atomic tmp folder pattern
├── utils.py                 # Timezone conversion, data parsing, plotting
├── models.py                # Sensor, Project, WatcherConfig data models
├── read_serial.py           # Parses serial.txt into WatcherConfig
├── config.py                # Loads credentials from .env, auto-detects SERVER_TZ
├── logger.py                # Centralized logging configuration
├── requirements.txt         # Python dependencies
├── serial.example.txt       # Template for serial.txt (copy and fill in)
├── .env.example             # Template for .env (copy and fill in)
├── .gitignore               # Excludes serial.txt, .env, log_file/, output/
├── CHANGELOG.md             # Full version history
├── log_file/                # Rotating daily log files (auto-created)
└── output/                  # Default exported data file location
```

---

## Usage

On launch, the tool fetches all projects and sensors from the Sigicom API and displays the main menu:

```
========== Main Menu ===========
0    Look up sensors (please enter project #)
1    Look up projects (please enter sensor #)
2    Automatic data downloading
3    Plot and export historical data
```

### Menu 0 — Look up sensors by project

Enter a project ID to list all sensors associated with that project.

### Menu 1 — Look up project by sensor

Enter a sensor serial number to see which project it belongs to.

### Menu 2 — Automatic data downloading (DataWatcher)

Reads `serial.txt` and starts the socket listener. The tool will:

- Register your server's webhook URL with the Sigicom API
- Listen for real-time push notifications from Sigicom server IP configured in `.env` when new interval data is available
- Automatically download and export data files containing **non-aggregated** data on each notification
- Run an hourly fallback download at minute 10 of each hour for any sensor that has not received a push notification recently

Press `Ctrl+C` to stop the watcher and return to the main menu.

### Menu 3 — Plot and export historical data

Manually enter one or more sensor IDs and a time range. The tool will fetch, plot, and optionally export the data to the configured output path.

---

## Logs

Log files are written to `./log_file/error_log.txt` and rotate daily, retaining the last 10 days. Operational events are logged at `INFO` level. Errors include full stack traces for debugging. Only `ERROR` level messages are printed to the terminal — routine operations are silent in the console.

---

## Known Limitations

- Changes to `serial.txt` require a manual restart to take effect.
- `last_t_dict` (last downloaded timestamp per sensor) is not yet persisted to disk. An unplanned restart will cause duplicate data downloads on the next run. Full persistence is planned for v2.4.0.
- `read_serial.py` validation improvements are planned for v2.4.0. Missing fields in `serial.txt` may currently produce unclear error messages.
- The Sigicom server IP for socket filtering is configured via `SIGICOM_IP` in `.env`. Support for multiple allowed IPs via `serial.txt` is planned for v2.4.0.
- Load balancer health check pings from internal IPs (`10.151.230.x`) are silently ignored but still establish TCP connections.

---

## Contributing

This tool is maintained internally. If you encounter a bug or want to request a feature, please open a GitHub issue or contact the maintainer directly.

---

## Security

API credentials must never be committed to version control. If a token is accidentally exposed, rotate it immediately via the Sigicom Infranet portal and update your `.env` file on all deployment machines.