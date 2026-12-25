"""Validate internal consistency of a registered APP spatial measurement."""
import math


def texture_rows_consistent(screen):
    """Recompute the registered spatial summary from its finite probe rows."""
    if not isinstance(screen, dict):
        return False
    tolerance = screen.get("tolerance_rgb_levels")
    if type(tolerance) is not int or not 0 <= tolerance <= 255:
        return False
    rows = screen.get("rows")
    if not isinstance(rows, list) or len(rows) != 17 * 17:
        return False

    def finite(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)

    maxima = dict(max_height_delta_mm=0., max_uv_error=0., max_rgb_error=0.,
                  max_image_delta=0., max_mapping_delta=0.)
    failures = 0
    for index, row in enumerate(rows):
        if (not isinstance(row, dict) or row.get("source_status") != "measured"
                or row.get("supplied_status") != "measured"):
            return False
        x, y = row.get("x"), row.get("y")
        if (not finite(x) or not finite(y)
                or not math.isclose(x, (index // 17 + .37) / 17, abs_tol=1e-12)
                or not math.isclose(y, (index % 17 + .61) / 17, abs_tol=1e-12)):
            return False
        height, absolute, uv, rgb = (row.get(k) for k in
                                      ("height_delta_mm", "height_abs_error_mm", "uv_error", "max_rgb_error"))
        image, mapping = row.get("image_delta_rgb"), row.get("mapping_delta_rgb")
        if (not all(finite(v) for v in (height, absolute, uv, rgb)) or uv < 0 or rgb < 0
                or not isinstance(image, list) or not isinstance(mapping, list)
                or len(image) != 3 or len(mapping) != 3
                or not all(finite(v) for v in image + mapping)):
            return False
        actual_rgb = max(abs(a + b) for a, b in zip(image, mapping, strict=True))
        if not math.isclose(absolute, abs(height), abs_tol=1e-9) or not math.isclose(rgb, actual_rgb, abs_tol=1e-9):
            return False
        for key, value in (("max_height_delta_mm", absolute), ("max_uv_error", uv),
                           ("max_rgb_error", rgb), ("max_image_delta", max(map(abs, image))),
                           ("max_mapping_delta", max(map(abs, mapping)))):
            maxima[key] = max(maxima[key], value)
        failures += rgb > tolerance
    if (screen.get("requested_probes") != len(rows) or screen.get("paired_probes") != len(rows)
            or screen.get("probes_above_rgb_tolerance") != failures):
        return False
    return all(finite(screen.get(key)) and math.isclose(screen[key], value, abs_tol=1e-9)
               for key, value in maxima.items())


def registered_stress_limits(packet):
    """Check the fixed quality limits used for comparable planned stress returns."""
    if not isinstance(packet, dict):
        return False
    case = packet.get("case_id")
    m, texture = packet.get("measurement"), packet.get("texture_registration")
    if not isinstance(m, dict) or not isinstance(texture, dict):
        return False
    texture_measure = m if case == "stress-texture" else m.get("texture")
    geometry = m.get("geometry_screen")
    return (type(packet.get("tolerance")) is int and packet["tolerance"] == 2
            and packet.get("tolerance_unit") == "encoded_rgb_levels"
            and isinstance(texture_measure, dict) and texture_measure.get("tolerance_rgb_levels") == 2
            and texture.get("tolerance_rgb_levels") == 2 and texture.get("height_tolerance_mm") == 0.1
            and (case == "stress-texture" or isinstance(geometry, dict) and geometry.get("tolerance_mm") == 0.1))
