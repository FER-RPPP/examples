# FITS plate solving with Docker volumes

This example uses [Twirl](https://github.com/lgrcia/twirl) to match stars in
the FITS images against Gaia and calculate the sky coordinates at each image
center. The Python application is in `plate_solving_app`.

The provided images contain the camera pixel size and image dimensions, but not
the pointing or telescope focal length. The Compose configuration is prepared
with the supplied pointing (RA `04h 43m 54.0s`, Dec `+23° 00' 32.6"`) and
240 mm focal length. The app estimates the field of view from that focal length
and the FITS metadata. For a stationary telescope, the sky position changes as
Earth rotates. The solver uses each FITS exposure time to predict the pointing's
sidereal RA shift, queries Gaia near that predicted center, and rejects solutions
outside the image's estimated half-diagonal.

Twirl queries Gaia over the internet, so the first solve requires an internet
connection. Solved coordinates are written to `output_files/solutions.csv`;
`output_files/sky_locations.html` contains links to open each point in
[Aladin Lite](https://aladin.cds.unistra.fr/AladinLite/) and [Stellarium
Web](https://stellarium-web.org/). The Stellarium link opens the solved frame
center at its FITS capture time, from the configured observing location.

The Compose default is the approximate center of Bjelovar, Croatia
(latitude `45.89861`, longitude `16.84889`, elevation `0` m). To use a different
location, set these values in the shell before starting Compose:

```powershell
$env:STELLARIUM_LAT_DEG = "<latitude in decimal degrees>"
$env:STELLARIUM_LON_DEG = "<longitude in decimal degrees>"
$env:STELLARIUM_ELEVATION_M = "<elevation in metres>"
docker compose -f compose.yml up --build
```

Stellarium links include the configured site, FITS UTC capture time, and the
solved field-center direction converted to azimuth/altitude. The link opens the
actual sky view for that location and time.
If Gaia rejects a query because its synchronous queue is full, the app retries
up to `GAIA_QUERY_RETRIES` times, waiting `GAIA_RETRY_DELAY_SECONDS` initially
and backing off between attempts (capped at 60 seconds). The image defaults and
Compose configuration set these to `5` retries and `10` seconds. Other Gaia
errors are not retried.

## Run with Docker CLI

Run these commands from this directory. Build the image:

```powershell
docker build --tag 07-volumes-plate-solver --file plate_solving_app/Dockerfile plate_solving_app
```

Run the solver with the input directory mounted read-only and the output
directory mounted read-write:

```powershell
docker run --rm `
  --mount "type=bind,source=$((Get-Location).Path)\input_files,target=/input,readonly" `
  --mount "type=bind,source=$((Get-Location).Path)\output_files,target=/output" `
  --env CENTER_RA_DEG=70.975 `
  --env CENTER_DEC_DEG=23.0090556 `
  --env FOCAL_LENGTH_MM=240 `
  --env GAIA_QUERY_RETRIES=5 `
  --env GAIA_RETRY_DELAY_SECONDS=10 `
  --env STELLARIUM_LAT_DEG=45.89861 `
  --env STELLARIUM_LON_DEG=16.84889 `
  --env STELLARIUM_ELEVATION_M=0 `
  07-volumes-plate-solver
```

The container exits after processing all FITS files. The CSV and HTML files
remain in the host's `output_files` directory because it is bind-mounted.

## Run with Docker Compose

The Compose file has the image build, pointing, and mounts already configured.
From this directory, run:

```powershell
docker compose -f compose.yml up --build
```

Compose mounts `input_files` read-only at `/input` and `output_files` at
`/output`. The solver runs once and exits; the generated files remain in
`output_files`. A failed image is reported and skipped so the next FITS file
still gets processed. Successful solutions are written to `solutions.csv` and
`sky_locations.html`; skipped-image details are recorded in `failures.csv`.

The service uses relative bind-mount paths from this Compose file's directory:
`./input_files` is mounted read-only at `/input`, and `./output_files` is
mounted read-write at `/output`. These host folders remain available after the
container exits or is removed. Since these are bind mounts rather than
Docker-managed named volumes, they do not have separate names in `docker volume ls`.

## Alternative: named volumes backed by the host directories

`compose_alt.yml` demonstrates explicitly named Docker
volumes, `experiment-input` and `experiment-output`, while still using the
existing `input_files` and `output_files` directories on the host. Unlike a
service-level bind mount, a named volume's local-driver `device` option needs
an absolute host path. Set `VOLUME_BASE_DIR` to this example directory in
PowerShell before starting Compose:

```powershell
$env:VOLUME_BASE_DIR = (Get-Location).Path
docker compose -f compose_alt.yml up --build
```

Run these commands from `07_volumes2`. The Compose file appends
`\input_files` and `\output_files` to the absolute base path. The named volumes
are mounted read-only at `/input` and read-write at `/output`; the volume names
can be seen with `docker volume ls`. Removing the Docker volumes does not remove
the files in the host directories.
