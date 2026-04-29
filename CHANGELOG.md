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