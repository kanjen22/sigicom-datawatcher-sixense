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

---

## Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd <repo-folder>
```

### 2. Create your `.env` file

Create a `.env` file in the project root. This file is excluded from version control and must be created manually on each deployment machine.

```
SIGICOM_USER=user
SIGICOM_TOKEN=your_api_token_here
```

Never commit `.env` to git. The `.gitignore` already excludes it.

### 3. Configure `serial.txt`

`serial.txt` is the main configuration file. Edit it to match your deployment environment before running the tool.

```
IP Address: <your server external IP>
Port Number: <your port>
Output Path: <full path to output folder>
Server Timezone: America/Los_Angeles
Include Frequency: 0
Allowed IPs: 212.13.201.42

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
| `Server Timezone` | Timezone of the machine running the tool (pytz format) |
| `Include Frequency` | Set to `1` to include frequency data in exports, `0` to exclude |
| `Allowed IPs` | Comma-separated list of IPs permitted to send webhook connections |
| Sensor IDs | One sensor serial number per line, grouped by project using `#` comments |

> **Note:** Any changes to `serial.txt` require a tool restart to take effect.

### 4. Run the tool

```bash
python main.py
```

Or run the compiled `.exe` directly from the terminal.

---

## Architecture

The diagram below shows how the 8 source files relate to each other, the external Infranet API, and the runtime config files.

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
├── main.py                  # Entry point and main menu
├── DataWatcher_helper.py    # Socket listener and automatic download loop
├── API_helpers.py           # API calls, data parsing, export, plotting
├── API_Update_helper.py     # Registers webhook URL with Sigicom API
├── read_serial.py           # Parses serial.txt config file
├── sensor_class.py          # Sensor data model
├── project_class.py         # Project data model
├── config.py                # Loads credentials from .env
├── serial.txt               # User configuration file
├── .env                     # API credentials (not committed to git)
├── log_file/                # Rotating daily log files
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
- Listen for real-time push notifications from Sigicom when new interval data is available
- Automatically download and export data files on each notification
- Run an hourly fallback download at minute 10 of each hour for any sensor that has not received a push notification recently

Press `Ctrl+C` to stop the watcher and return to the main menu.

### Menu 3 — Plot and export historical data

Manually enter one or more sensor IDs and a time range. The tool will fetch, plot, and optionally export the data to the configured output path.

---

## Logs

Log files are written to `./log_file/error_log.txt` and rotate daily, retaining the last 10 days. All operational events are logged at `INFO` level. Errors include full stack traces for debugging.

---

## Known Limitations

- Changes to `serial.txt` require a manual restart to take effect.
- `last_t_dict` (last downloaded timestamp per sensor) is not yet persisted to disk. An unplanned restart will cause up to the configured lookback window of duplicate data on the next download. Full persistence is planned for v2.3.1.
- `read_serial.py` validation improvements are planned for v2.3.1. Missing fields in `serial.txt` may currently produce unclear error messages.
- Load balancer health check pings from internal IPs (`10.151.230.x`) are silently ignored but still establish TCP connections.

---

## Version History

### v2.3.0 — 2026/04/20 — Critical
**Status:** Released

**Changes:**
- **[Security]** Removed hardcoded API credentials from all source files. Credentials are now loaded from `.env` and centralized in `config.py`. Token is excluded from version control via `.gitignore`.
- **[Performance / Bug Fix]** Replaced non-blocking busy-wait socket loop with `select()`-based event-driven listener. The previous implementation caused 100% CPU utilization on the server while idle. CPU usage is now near zero while the watcher is waiting for connections.
- **[Bug Fix]** Fixed hourly trigger firing multiple times within the same minute. Introduced `last_hourly_trigger` flag to ensure the on-hour download executes exactly once per hour.
- **[Improvement]** Added `KeyboardInterrupt` handling so the user can exit the watcher cleanly via `Ctrl+C` and return to the main menu. Socket is now closed cleanly on exit via `finally` block.
- **[Improvement]** Improved error handling across `dataWatcher`, `get_data`, and `export_data`. Errors are logged with full stack traces. Per-sensor failures no longer crash the entire watcher loop.
- **[Improvement]** Logger level updated from `ERROR` to `INFO` to capture normal operational messages alongside errors.

**Resolved from v2.2.0:**
- High CPU usage causing server slowdown — resolved
- Live API token exposed in source code — resolved
- Manual server reboot required due to process instability — resolved

---

### v2.2.0 — 2025/12/18 — High
**Status:** Released (known performance issue — production remained on v2.1.0)

**Changes:**
- Fixed incorrect timezone conversion for battery data that could generate future timestamps.
- Resolved issue where a failing sensor in `serial.txt` would block processing of subsequent sensors during automatic download.

**Known Issues:**
- Significant increase in CPU usage during execution — may cause server slowdown and require manual reboot.

**Workarounds:**
- Restart server if CPU usage becomes excessive.
- Revert to v2.1.0 if performance is critical.

---

### v2.1.0 — 2024/06/06 — Critical
**Status:** Released

**Known Issues:**
- Battery data timezone conversion error could produce incorrect future timestamps.
- If one sensor in `serial.txt` failed during automatic download, all subsequent sensors were skipped.

**Workarounds:**
- Use BM parser script to disqualify future timestamps after download and FTP transfer.
- Place problematic sensors at the end of the sensor list to avoid blocking others.

---

## Contributing

This tool is maintained internally. If you encounter a bug or want to request a feature, please open a GitHub issue or contact the maintainer directly.

---

## Security

API credentials must never be committed to version control. If a token is accidentally exposed, rotate it immediately via the Sigicom Infranet portal and update your `.env` file on all deployment machines.