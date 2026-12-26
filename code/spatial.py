"""Exact local restaurant counts on a sphere."""
import numpy as np

RADII = np.array([0.5, 1.0, 2.0])
R = 6371.0088


def distances(lat, lon, i, j):
    a = (np.sin((lat[j] - lat[i]) / 2)**2 +
         np.cos(lat[i]) * np.cos(lat[j]) * np.sin((lon[j] - lon[i]) / 2)**2)
    return 2 * R * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def neighbors(places, category=None):
    """Bound distances conservatively for this non-dateline-crossing footprint.

    For d <= r, absolute latitude difference <= r/R, and
    |sin(dlon/2)| <= sin(r/(2R)) / min(cos(latitude)). Haversine then
    determines membership. Exclude self only, keep co-located stores.
    """
    lat = np.deg2rad(places.latitude.to_numpy())
    lon = np.deg2rad(places.longitude.to_numpy())
    assert np.isfinite(lat + lon).all() and np.ptp(lon) < np.pi
    r = max(RADII) / R
    dx = 2 * np.arcsin(np.sin(r / 2) / np.cos(lat).min()) + 1e-12
    order = np.argsort(lat)
    left = np.searchsorted(lat[order], lat - r - 1e-12)
    right = np.searchsorted(lat[order], lat + r + 1e-12, side='right')
    result = np.empty((len(lat), 3), dtype=int)
    same = np.zeros(len(lat), dtype=int)
    for i in range(len(lat)):
        j = order[left[i]:right[i]]
        j = j[np.abs(lon[j] - lon[i]) <= dx]
        dist = distances(lat, lon, i, j)
        if category is not None:
            same[i] = ((dist<=1) & (category[j]==category[i])).sum()-1
        result[i] = [(dist <= rad).sum() - 1 for rad in RADII]
    # Cross-check against every point for random, extreme and dense locations.
    check = np.unique(np.r_[np.random.default_rng(42).choice(len(lat), min(len(lat), 200), replace=False),
                            lat.argmin(), lat.argmax(), lon.argmin(), lon.argmax(),
                            result.argmax(axis=0)])
    for i in check:
        d = distances(lat, lon, i, slice(None))
        assert np.array_equal(result[i], [(d <= rad).sum() - 1 for rad in RADII])
    assert (result >= 0).all() and (np.diff(result, axis=1) >= 0).all()
    return result, len(check), same
