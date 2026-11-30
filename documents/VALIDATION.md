# Validation plan and initial software evidence — 27/11/2026
Software tests: python3 -B -m unittest discover -v — 10/10 PASS. Covers ECG/IMU codec, power byte vector, signed current, charge/no runtime, unconfigured/invalid gauge, synthetic ingest + 20-column CSV, ECG gap. GUI import OK. Tk GUI smoke test on xiaoxin DISPLAY=:0 using session X authority PASS: launched real Tk window, synthetic data >500 ECG samples, power status SIMULATED, forced stale power rejected, clean disconnect/close. No screenshot or human visual review. BLE physical connection untested; system Python previously lacked Bleak. Arduino core 3.3.11 installed; BLE API declarations inspected; compiler frontend not found on PATH; full firmware build/flash unverified.
## Commissioning
BQ27441-G1A read-only driver only. Set battery design capacity, design energy, terminate voltage and taper rate from real cell, charger and boost requirements following TI SLUUAC9A / quickstart; verify config readback, BAT_DET, ITPOR and CFGUPMODE; only then enable CELL_CONFIG_VERIFIED. On reset re-commission if required. Do not label unconfigured SOC as reliable. No automatic data-flash writes yet.
## Bench tests (no human)
- Continuity and shorts, safe charger interlock and USB backfeed, rail stability across battery state, peak current and converter ripple.
- ECG simulator, independent CH1/CH2 acquisition, clipping/calibration, noise with radio off/on, dual RLD interaction reviewed by responsible engineer.
- Verify sample interval, dropped samples, IMU time alignment and BLE throughput under load; compare with logic analyzer/host timestamps.
- Compare gauge voltage and signed current against calibrated meter, charge/discharge SOC and capacity against reference battery test; runtime predictions compared to actual cutoff; no fabricated metrics.
- Check UI reconnect, stale telemetry (>4s), gauge fault, low battery warning, CSV export; GUI smoke and forced stale PASS; actual BLE device, manual visual review, reconnect and live CSV export pending.
- Human acquisition blocked until safety review and applicable lab approvals. This is a research prototype, not medical-grade.
