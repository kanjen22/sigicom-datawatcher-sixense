# Version History

---

### v2.4.0 — 2026/05/14 — High
**Status:** Released

**Changes:**
- **[Critical Bug Fix]** Fixed data file overwrite caused by duplicate push notifications 
  from Sigicom. When the same sensor triggers two notifications within seconds, the second 
  export was overwriting the first file with battery-only data, resulting in silent data 
  loss. Root cause: `export_data` used the last data point timestamp as the filename 
  regardless of whether new interval data was actually written — so both exports produced 
  the same filename. Fixed by tracking `intervals_written` count and using current time 
  in sensor timezone as the filename fallback when no new intervals are written, preventing 
  collision with the existing good file.
- **[Bug Fix]** `last_t_dict` is now only updated when interval data was actually written. 
  Previously it was updated whenever `data` was non-empty, even if all rows were filtered 
  out by the deduplication logic — causing the next fetch window to incorrectly advance 
  past data that was never written.
- **[Bug Fix]** Fixed misleading log message — `exported successfully with data` was 
  logged even when all interval rows were filtered out and only battery data was written. 
  Log now accurately reflects whether interval data was written.
- **[Improvement]** `export_data` now returns `(filename, has_interval_data)` tuple 
  instead of filename alone, giving callers precise information about what was actually 
  exported.
- **[Improvement]** Filename fallback timestamp now uses current time converted to sensor 
  timezone via `SERVER_TZ` → `ID_tz` conversion, consistent with all other filename 
  timestamps in the codebase.

**Known Issues:**
- `last_t_dict` persistence across restarts deferred to v2.5.0. Duplicate data downloads 
  may still occur after an unplanned restart.
- `read_serial.py` validation improvements deferred to v2.5.0. Missing fields in 
  `serial.txt` may produce unclear error messages.
- Allowed IPs for socket connections still hardcoded as `212.13.201.42`. Configurable 
  `allowed_ips` field in `serial.txt` deferred to v2.5.0.
- Duplicate notification cooldown to avoid unnecessary API calls deferred to v2.5.0.

**Resolved from v2.3.3:**
- Silent data loss from duplicate Sigicom push notifications overwriting good files — resolved
- Incorrect `last_t_dict` update when no new interval data was written — resolved
- Misleading log message claiming data export when only battery data was written — resolved

---

### v2.3.3 — 2026/05/08 — Medium
**Status:** Released

**Changes:**
- **[Improvement]** Refactor `SIGICOM_IP` to `config.py` and `.env` files to follow single-source-of-truth principle.
- **[Bug Fix]** Added boolean input parameter `aggregator` in `get_data`, passed through to the INFRANET API search request body. Previously, the `aggregator` field was omitted from the request entirely, causing INFRANET to aggregate data by default and discard higher-frequency data points. Explicitly sending `aggregator: 1` in the request now disables server-side aggregation. Data files downloaded with v2.3.2 and prior may have lost higher-frequency data as a result.

**Known Issues:**
- `last_t_dict` persistence across restarts deferred to v2.4.0. Duplicate data downloads may still occur after an unplanned restart.
- `read_serial.py` validation improvements deferred to v2.4.0. Missing fields in `serial.txt` may produce unclear error messages.
- Allowed IPs for socket connections still hardcoded as `212.13.201.42`. Configurable `allowed_ips` field in `serial.txt` deferred to v2.4.0.

**Resolved from v2.3.2:**
- Data fetched from INFRANET API might be automatically aggregated, losing higher frequency data — resolved

---

### v2.3.2 — 2026/05/04 — Critical
**Status:** Released

**Changes:**
- **[Critical Bug Fix]** Fixed incorrect data fetch window in `dataWatcher`. Previously, `st` and `et` were computed in PST and passed directly to `get_data` which expected sensor timezone — causing the search window to be offset by the difference between PST and the sensor's local timezone. For sensors in non-PST timezones this resulted in fetching the wrong time range or missing data entirely. Fixed by explicitly converting `st` and `et` to sensor timezone (`ID_tz`) before passing to `get_data`, and renaming variables to reflect their timezone (e.g. `st_PST`, `st_ID_tz`) to prevent recurrence.
- **[Bug Fix]** Log messages for search start and end times now display in sensor timezone with explicit timezone label rather than PST. Ensures log timestamps are directly comparable to exported data file contents, which are also in sensor timezone.
- **[Improvement]** Renamed internal time variables in `DataWatcher_helper.py` to explicitly indicate their timezone (`st_PST`, `et_PST`, `st_ID_tz`, `et_ID_tz`). Eliminates timezone ambiguity in the codebase.
- **[Improvement]** `export_data` in `exporter.py` now returns the exported filename instead of `True`. Callers can log the exact filename with full context. Last timestamp logic refactored — `last_t_ID_tz` is computed once before the loop rather than redundantly inside it.
- **[Improvement]** Variable naming and docstrings updated across `api_client.py` and `exporter.py` to explicitly document timezone expectations for all datetime parameters.

**Known Issues:**
- `last_t_dict` persistence across restarts deferred to v2.4.0. Duplicate data downloads may still occur after an unplanned restart.
- `read_serial.py` validation improvements deferred to v2.4.0. Missing fields in `serial.txt` may produce unclear error messages.
- Allowed IPs for socket connections still hardcoded as `212.13.201.42`. Configurable `allowed_ips` field in `serial.txt` deferred to v2.4.0.

**Resolved from v2.3.1:**
- Incorrect data fetch window for sensors in non-PST timezones — resolved
- Log messages displaying search window in PST instead of sensor timezone — resolved

---

### v2.3.1 — 2026/05/01 — Low
**Status:** Pre-Production

**Changes:**
- **[Refactor]** Split `API_helpers.py` into three focused modules — `api_client.py` (all HTTP requests), `exporter.py` (file writing), and `utils.py` (helpers, timezone conversion, plotting). Eliminates god-module anti-pattern.
- **[Refactor]** Merged `API_Update_helper.py` into `api_client.py`. Removed redundant single-function file.
- **[Refactor]** Merged `sensor_class.py` and `project_class.py` into `models.py`. Added `WatcherConfig` dataclass to centralize `serial.txt` config as a typed object.
- **[Refactor]** Extracted menu handler logic from `main.py` into `menu_handlers.py`. Main menu now uses a dispatch table — `main.py` reduced to startup and dispatch loop only.
- **[Refactor]** Added `logger.py` for centralized logging configuration. Logger is initialized once at startup in `main.py` and shared across all modules via `logging.getLogger("datawatcher")`.
- **[Improvement]** Server timezone is now auto-detected via `tzlocal` and exposed as `SERVER_TZ` in `config.py`. Removed `Server Timezone` field from `serial.txt` — one less config field for users to set.
- **[Improvement]** Output filename now uses the timestamp of the last data point in sensor timezone instead of server wall-clock time. Filename is now self-documenting and timezone-consistent.
- **[Improvement]** Log messages in `dataWatcher` now display timestamps in server timezone with explicit timezone label for unambiguous debugging.
- **[Improvement]** Error handling refined across `menu_handlers.py` — `read_serial` failures handled specifically with targeted `try/except` and clear user messaging.
- **[Improvement]** `generate_search_url` now uses `logger.warning` instead of `print` for API errors. `upload_url` success messages moved to `logger.info`.
- **[Chore]** Added `serial.example.txt` and `.env.example` as setup templates. Both `serial.txt` and `.env` are now gitignored and untracked. README updated with setup instructions.
- **[Chore]** Removed dead code — `plot.py` deleted.

**Known Issues:**
- `last_t_dict` persistence across restarts deferred to v2.4.0. Duplicate data downloads may still occur after an unplanned restart.
- `read_serial.py` validation improvements deferred to v2.4.0. Missing fields in `serial.txt` may produce unclear error messages.

**Resolved from v2.3.0:**
- None — this is a refactor release with no bug fixes.

---

### v2.3.0 — 2026/04/20 — Critical
**Status:** Not Released

**Changes:**
- **[Security]** Removed hardcoded API credentials from all source files. Credentials are now loaded from `.env` and centralized in `config.py`. Token is excluded from version control via `.gitignore`.
- **[Performance / Bug Fix]** Replaced non-blocking busy-wait socket loop with `select()`-based event-driven listener. The previous implementation caused 100% CPU utilization on the server while idle. CPU usage is now near zero while the watcher is waiting for connections.
- **[Bug Fix]** Fixed hourly trigger firing multiple times within the same minute. Introduced `last_hourly_trigger` flag to ensure the on-hour download executes exactly once per hour.
- **[Improvement]** Added `KeyboardInterrupt` handling so the user can exit the watcher cleanly via `Ctrl+C` and return to the main menu. Socket is now closed cleanly on exit via `finally` block.
- **[Improvement]** Improved error handling across `dataWatcher`, `get_data`, and `export_data`. Errors are logged with full stack traces. Per-sensor failures no longer crash the entire watcher loop.
- **[Improvement]** Logger level updated from `ERROR` to `INFO` to capture normal operational messages alongside errors.

**Known Issues:**
- `last_t_dict` persistence across restarts deferred to v2.4.0. Duplicate data downloads may still occur after an unplanned restart.
- `read_serial.py` validation improvements deferred to v2.4.0. Missing fields in `serial.txt` may produce unclear error messages.
- Load balancer health check pings from internal IPs (`10.151.230.x`) are silently ignored but still establish TCP connections.

**Resolved from v2.2.0:**
- High CPU usage causing server slowdown — resolved
- Live API token exposed in source code — resolved
- Manual server reboot required due to process instability — resolved

---

### v2.2.0 — 2025/12/18 — High
**Status:** Released (known performance issue — production remained on v2.1.0)

**Changes:**
- **[Bug Fix]** Fixed incorrect timezone conversion for battery data that could generate future timestamps.
- **[Bug Fix]** Resolved issue where a failing sensor in `serial.txt` would block processing of subsequent sensors during automatic download.

**Known Issues:**
- Significant increase in CPU usage during execution — may cause server slowdown and require manual reboot.

**Workarounds:**
- Restart server if CPU usage becomes excessive.
- Revert to v2.1.0 if performance is critical.

**Resolved from v2.1.0:**
- Battery data timezone conversion error — resolved
- Automatic download blocking issue — resolved

---

### v2.1.0 — 2024/06/06 — Critical
**Status:** Released

**Known Issues:**
- Battery data timezone conversion error could produce incorrect future timestamps.
- If one sensor in `serial.txt` failed during automatic download, all subsequent sensors were skipped.

**Workarounds:**
- Use BM parser script to disqualify future timestamps after download and FTP transfer.
- Place problematic sensors at the end of the sensor list to avoid blocking others.