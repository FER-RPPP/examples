import csv
import html
import math
import os
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, urlencode

import astropy.units as u
import numpy as np
from requests.exceptions import RequestException
import twirl
from astropy.coordinates import AltAz, EarthLocation, SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs.utils import proj_plane_pixel_scales
from scipy.spatial import cKDTree
from twirl.geometry import sparsify

SIDEREAL_RATE_DEG_PER_HOUR = 360.98564736629 / 24
WCS_MATCH_TOLERANCE_PIXELS = 10
VALIDATION_TOLERANCE_PIXELS = 5
MIN_GAIA_MATCHES = 3


def required_float(name: str) -> float:
    value = os.environ.get(name)
    if value is None:
        raise ValueError(f"Set the {name} environment variable.")
    try:
        parsed = float(value)
    except ValueError as error:
        raise ValueError(f"{name} must be a number, got {value!r}.") from error
    if not math.isfinite(parsed):
        raise ValueError(f"{name} must be a finite number.")
    return parsed


def gaia_retry_config() -> tuple[int, float]:
    try:
        retries = int(os.environ.get("GAIA_QUERY_RETRIES", "5"))
        delay_seconds = float(os.environ.get("GAIA_RETRY_DELAY_SECONDS", "10"))
    except ValueError as error:
        raise ValueError(
            "GAIA_QUERY_RETRIES must be an integer and "
            "GAIA_RETRY_DELAY_SECONDS must be a number."
        ) from error

    if not 0 <= retries <= 10:
        raise ValueError("GAIA_QUERY_RETRIES must be between 0 and 10.")
    if not math.isfinite(delay_seconds) or not 0 < delay_seconds <= 300:
        raise ValueError(
            "GAIA_RETRY_DELAY_SECONDS must be greater than 0 and at most 300."
        )
    return retries, delay_seconds


def query_gaia_with_retry(
    center: SkyCoord,
    fov: u.Quantity,
    observed_at: datetime,
    retries: int,
    delay_seconds: float,
):
    for attempt in range(retries + 1):
        try:
            return twirl.gaia_radecs(center, fov, dateobs=observed_at)
        except RequestException as error:
            overloaded = (
                "maximum number of synchronous queued jobs" in str(error).lower()
            )
            if not overloaded or attempt == retries:
                raise

            wait_seconds = min(delay_seconds * (2**attempt), 60)
            print(
                f"Gaia synchronous queue is full; retrying in "
                f"{wait_seconds:g} seconds ({attempt + 1}/{retries}).",
                flush=True,
            )
            time.sleep(wait_seconds)


def load_image_metadata(
    path: Path,
) -> tuple[tuple[int, int], float, float, datetime]:
    with fits.open(path, memmap=False) as hdus:
        image = hdus[0].data
        header = hdus[0].header
        if image is None or image.ndim != 2:
            raise ValueError(f"{path.name} must contain a 2D primary image.")

        try:
            pixel_size_x = float(header["XPIXSZ"])
            pixel_size_y = float(header["YPIXSZ"])
            observed_at = datetime.fromisoformat(header["DATE-OBS"])
        except (KeyError, ValueError) as error:
            raise ValueError(
                f"{path.name} needs XPIXSZ, YPIXSZ, and DATE-OBS FITS metadata."
            ) from error

    return image.shape, pixel_size_x, pixel_size_y, observed_at


def estimate_fov_degrees(
    image_shape: tuple[int, int],
    pixel_size_x_um: float,
    pixel_size_y_um: float,
    focal_length_mm: float,
) -> tuple[float, float, float]:
    if pixel_size_x_um <= 0 or pixel_size_y_um <= 0 or focal_length_mm <= 0:
        raise ValueError("Pixel size and focal length must be positive.")
    pixel_scale_x = 206.264806 * pixel_size_x_um / focal_length_mm
    pixel_scale_y = 206.264806 * pixel_size_y_um / focal_length_mm
    height, width = image_shape
    width_degrees = width * pixel_scale_x / 3600
    height_degrees = height * pixel_scale_y / 3600
    fov_degrees = max(width_degrees, height_degrees)
    half_diagonal_degrees = math.hypot(width_degrees, height_degrees) / 2
    return fov_degrees, half_diagonal_degrees, (pixel_scale_x + pixel_scale_y) / 2


def solve_image(
    path: Path,
    image_shape: tuple[int, int],
    reference_stars,
    expected_center: SkyCoord,
    max_center_offset_degrees: float,
    expected_pixel_scale_arcsec: float,
) -> tuple[float, float]:
    with fits.open(path, memmap=False) as hdus:
        image = hdus[0].data
        if image is None or image.shape != image_shape:
            raise ValueError(f"{path.name} has an unexpected image shape.")
        pixel_stars = twirl.find_peaks(image)[:20]

    if len(pixel_stars) < 3:
        raise ValueError(f"Only {len(pixel_stars)} stars detected in {path.name}.")

    wcs = twirl.compute_wcs(
        pixel_stars, reference_stars[:30], tolerance=WCS_MATCH_TOLERANCE_PIXELS
    )
    if wcs is None:
        raise ValueError(f"Twirl could not find a WCS solution for {path.name}.")

    height, width = image_shape
    center = wcs.pixel_to_world((width - 1) / 2, (height - 1) / 2)
    offset_degrees = expected_center.separation(center).to_value(u.deg)
    if offset_degrees > max_center_offset_degrees:
        raise ValueError(
            f"Rejected {path.name}: solved center is {offset_degrees:.3f} degrees "
            f"from the supplied pointing (maximum plausible offset "
            f"{max_center_offset_degrees:.3f} degrees, including sidereal drift)."
        )

    pixel_scales = np.abs(proj_plane_pixel_scales(wcs)) * 3600
    if not np.all(
        (pixel_scales >= expected_pixel_scale_arcsec * 0.5)
        & (pixel_scales <= expected_pixel_scale_arcsec * 2)
    ):
        raise ValueError(
            f"Rejected {path.name}: solved pixel scale {pixel_scales} arcsec/pixel "
            f"does not agree with the expected {expected_pixel_scale_arcsec:.3f}."
        )

    projected_x, projected_y = wcs.world_to_pixel_values(
        reference_stars[:, 0], reference_stars[:, 1]
    )
    reference_pixels = np.column_stack((projected_x, projected_y))
    inside_image = (
        (reference_pixels[:, 0] >= 0)
        & (reference_pixels[:, 0] < width)
        & (reference_pixels[:, 1] >= 0)
        & (reference_pixels[:, 1] < height)
    )
    if not np.any(inside_image):
        raise ValueError(f"Rejected {path.name}: no Gaia stars project into the image.")

    distances, nearest_pixels = cKDTree(pixel_stars).query(
        reference_pixels[inside_image]
    )
    matched = distances <= VALIDATION_TOLERANCE_PIXELS
    matched_distances = distances[matched]
    unique_pixel_matches = np.unique(nearest_pixels[matched])
    if len(unique_pixel_matches) < MIN_GAIA_MATCHES:
        raise ValueError(
            f"Rejected {path.name}: only {len(unique_pixel_matches)} distinct Gaia "
            f"stars matched image stars within {VALIDATION_TOLERANCE_PIXELS} pixels; "
            f"at least {MIN_GAIA_MATCHES} are required."
        )
    print(
        f"Validated {len(unique_pixel_matches)} distinct Gaia-star matches "
        f"(median distance {np.median(matched_distances):.2f} pixels).",
        flush=True,
    )

    return float(center.ra.deg), float(center.dec.deg)


def write_results(
    output_dir: Path,
    results: list[tuple[str, float, float, datetime]],
    fov_degrees: float,
    observer_location: tuple[float, float, float],
) -> None:
    csv_path = output_dir / "solutions.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("filename", "ra_deg", "dec_deg"))
        for filename, ra, dec, _ in results:
            writer.writerow((filename, f"{ra:.8f}", f"{dec:.8f}"))

    rows = []
    latitude, longitude, elevation = observer_location
    earth_location = EarthLocation.from_geodetic(
        longitude * u.deg, latitude * u.deg, elevation * u.m
    )
    for filename, ra, dec, observed_at in results:
        target = quote(f"{ra:.8f} {dec:.8f}", safe="")
        viewer_url = (
            "https://aladin.cds.unistra.fr/AladinLite/"
            f"?target={target}&fov={fov_degrees:.4f}&survey=P%2FDSS2%2Fcolor"
        )
        horizontal = SkyCoord(ra * u.deg, dec * u.deg, frame="icrs").transform_to(
            AltAz(
                obstime=Time(observed_at, scale="utc"),
                location=earth_location,
            )
        )
        stellarium_params = {
            "date": observed_at.isoformat(timespec="milliseconds") + "Z",
            "lat": f"{latitude:.6f}",
            "lng": f"{longitude:.6f}",
            "elev": f"{elevation:.1f}",
            "az": f"{horizontal.az.deg:.4f}",
            "alt": f"{horizontal.alt.deg:.4f}",
            "fov": f"{fov_degrees:.4f}",
        }
        stellarium_url = (
            "https://stellarium-web.org/?" + urlencode(stellarium_params)
        )
        rows.append(
            "<tr>"
            f"<td>{html.escape(filename)}</td>"
            f"<td>{ra:.8f}</td>"
            f"<td>{dec:.8f}</td>"
            f"<td>{observed_at.isoformat()} UTC</td>"
            f'<td><a href="{html.escape(viewer_url, quote=True)}">Open in Aladin Lite</a></td>'
            f'<td><a href="{html.escape(stellarium_url, quote=True)}">View from site in Stellarium</a></td>'
            "</tr>"
        )

    html_path = output_dir / "sky_locations.html"
    html_path.write_text(
        """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>Solved sky locations</title></head>
<body>
  <h1>Solved sky locations</h1>
  <table>
    <thead><tr><th>Filename</th><th>RA (deg)</th><th>Dec (deg)</th>
      <th>Capture time</th><th>Aladin</th><th>Stellarium (ground view)</th></tr></thead>
    <tbody>"""
        + "\n".join(rows)
        + """</tbody>
  </table>
</body>
</html>
""",
        encoding="utf-8",
    )


def write_failures(output_dir: Path, failures: list[tuple[str, str, str]]) -> None:
    with (output_dir / "failures.csv").open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerow(("filename", "error_type", "message"))
        writer.writerows(failures)


def main() -> None:
    input_dir = Path(os.environ.get("INPUT_DIR", "/input"))
    output_dir = Path(os.environ.get("OUTPUT_DIR", "/output"))
    center_ra = required_float("CENTER_RA_DEG")
    center_dec = required_float("CENTER_DEC_DEG")
    focal_length = required_float("FOCAL_LENGTH_MM")
    gaia_retries, gaia_retry_delay = gaia_retry_config()
    observer_location = (
        required_float("STELLARIUM_LAT_DEG"),
        required_float("STELLARIUM_LON_DEG"),
        required_float("STELLARIUM_ELEVATION_M"),
    )

    if not 0 <= center_ra < 360 or not -90 <= center_dec <= 90:
        raise ValueError("Center coordinates must be valid RA/Dec values in degrees.")
    if not -90 <= observer_location[0] <= 90 or not -180 <= observer_location[1] <= 180:
        raise ValueError("Stellarium site latitude/longitude are outside valid ranges.")

    images = sorted(input_dir.glob("*.fits"))
    if not images:
        raise FileNotFoundError(f"No .fits images found in {input_dir}.")

    metadata = {}
    failures: list[tuple[str, str, str]] = []
    for path in images:
        try:
            metadata[path] = load_image_metadata(path)
        except (OSError, ValueError) as error:
            failures.append((path.name, type(error).__name__, str(error)))
            print(f"Skipping {path.name}: {error}", flush=True)

    if not metadata:
        raise RuntimeError("No readable FITS images were found.")

    first_image = next(path for path in images if path in metadata)
    image_shape, pixel_size_x_um, pixel_size_y_um, first_observation = metadata[
        first_image
    ]
    fov_degrees, half_diagonal_degrees, pixel_scale_arcsec = estimate_fov_degrees(
        image_shape, pixel_size_x_um, pixel_size_y_um, focal_length
    )
    print(
        f"Estimated field of view: {fov_degrees:.3f} degrees; "
        f"pixel scale: {pixel_scale_arcsec:.3f} arcsec/pixel.",
        flush=True,
    )

    results: list[tuple[str, float, float, datetime]] = []
    for path in images:
        if path not in metadata:
            continue

        observed_at = metadata[path][3]
        try:
            shape, pixel_x, pixel_y, _ = metadata[path]
            if (
                shape != image_shape
                or pixel_x != pixel_size_x_um
                or pixel_y != pixel_size_y_um
            ):
                raise ValueError("Image dimensions or sensor pixel size differ.")

            elapsed_hours = (
                observed_at - first_observation
            ).total_seconds() / 3600
            expected_ra = (
                center_ra + SIDEREAL_RATE_DEG_PER_HOUR * elapsed_hours
            ) % 360
            expected_center = SkyCoord(
                expected_ra * u.deg, center_dec * u.deg, frame="icrs"
            )
            print(
                f"Querying Gaia for {path.name} near expected center "
                f"RA={expected_ra:.6f}, Dec={center_dec:.6f} "
                f"with a {2.4 * half_diagonal_degrees:.3f}-degree search field...",
                flush=True,
            )
            reference_stars = query_gaia_with_retry(
                expected_center,
                2.4 * half_diagonal_degrees * u.deg,
                observed_at,
                gaia_retries,
                gaia_retry_delay,
            )
            reference_stars = sparsify(reference_stars, 0.01)
            if len(reference_stars) < MIN_GAIA_MATCHES:
                raise RuntimeError(
                    f"The Gaia query returned fewer than {MIN_GAIA_MATCHES} "
                    "reference stars."
                )

            print(
                f"Solving {path.name}; allowing up to "
                f"{half_diagonal_degrees:.3f} degrees from the expected center...",
                flush=True,
            )
            ra, dec = solve_image(
                path,
                image_shape,
                reference_stars,
                expected_center,
                half_diagonal_degrees,
                pixel_scale_arcsec,
            )
            results.append((path.name, ra, dec, observed_at))
            print(f"{path.name}: RA={ra:.8f} deg, Dec={dec:.8f} deg", flush=True)
        except (OSError, RequestException, RuntimeError, ValueError) as error:
            failures.append((path.name, type(error).__name__, str(error)))
            print(f"Skipping {path.name}: {type(error).__name__}: {error}", flush=True)

    output_dir.mkdir(parents=True, exist_ok=True)
    write_results(output_dir, results, fov_degrees, observer_location)
    write_failures(output_dir, failures)
    print(f"Wrote {output_dir / 'solutions.csv'}")
    print(f"Wrote {output_dir / 'sky_locations.html'}")
    print(f"Wrote {output_dir / 'failures.csv'}")
    if not results:
        raise RuntimeError("No FITS images were successfully solved.")


if __name__ == "__main__":
    main()
