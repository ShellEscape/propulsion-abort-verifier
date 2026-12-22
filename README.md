# Propulsion Abort Verifier
A lightweight, deterministic state-machine verifier that evaluates rocket propulsion telemetry against YAML-defined redline requirements (`requirements/redlines.yaml`). It detects chamber over-pressure, stale or skewed sensor data, and stuck-open valves with configurable debounce windows, enforces abort latching before safing, and writes SHA-256–hashed manifests and tick-by-tick trace logs for reproducible verification.
you will be able to run this by CD into the directory folder itself. "py -m src_propulsion_verifier.harness"

# Result customizability

If you can change the properties such as floating point integer with PSI, you will be able to get some amazing and different scenarios in propulsion systems.

# testing all protocols
In Windows PowerShell you should be able to write "py -m unittest discover -s tests -v"
