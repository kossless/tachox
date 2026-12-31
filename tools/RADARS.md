# Speed cameras

`radars/<CC>.json` and `radars/index.json` are downloaded by the TachoX apps: the index once a day, a country file
only when the truck is within about 200 km of it and its hash changed. The format is described in `tools/radars.py`.
The nightly workflow `.github/workflows/radars.yml` renews them.

Data: © OpenStreetMap contributors, Open Database License 1.0 (https://opendatacommons.org/licenses/odbl/1-0/). These
files are a database derived from OpenStreetMap and are offered under the same licence.

Cameras under a limit above 90 km/h (55 mph in GB) are left out: a truck does not go that fast (31 Dec, the user).
