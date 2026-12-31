# Speed cameras

`radars/<CC>.json` and `radars/index.json` are downloaded by the TachoX apps: the index once a day, a country file
only when the truck is within about 200 km of it and its hash changed. The format is described in `tools/radars.py`.
The nightly workflow `.github/workflows/radars.yml` renews them.

Data: © OpenStreetMap contributors, Open Database License 1.0 (https://opendatacommons.org/licenses/odbl/1-0/). These
files are a database derived from OpenStreetMap and are offered under the same licence.

Added where the map has no camera within 300 m (31 Dec, the user); position, limit and kind only, direction and a missing
limit come from the road on the map:

- NO: contains data under the Norwegian licence for Open Government data (NLOD) distributed by Statens vegvesen (NVDB, object 162).
- FR: Ministère de l'Intérieur, "Liste des radars fixes en France", data.gouv.fr, Licence Ouverte 2.0. Renewed once a year.
- UA: National Police of Ukraine, "Місцезнаходження камер автоматичної фіксації швидкості руху", data.gov.ua, Creative Commons Attribution.

The last good state lists lie in `radars/official/`; the apps do not read them.

Cameras under a limit above 90 km/h (55 mph in GB) are left out: a truck does not go that fast (31 Dec, the user).
