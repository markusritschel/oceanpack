"""Bin measurements from an OceanPack track onto a geographic grid."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import ArrayLike
import xarray as xr


def _validate_edges(values, name):
    """Require at least one finite, positive-width grid cell."""
    edges = np.asarray(values, dtype=float)
    if (
        edges.ndim != 1
        or edges.size < 2
        or not np.isfinite(edges).all()
        or not (np.diff(edges) > 0).all()
    ):
        raise ValueError(f"{name} must be a 1D sequence of at least two finite, increasing edges")
    return edges


def _cell_means(values, lat, lon, bins):
    """Use a separate count per measurement so missing readings do not bias the mean."""
    valid = np.isfinite(values) & np.isfinite(lat) & np.isfinite(lon)
    # The first histogram axis corresponds to the first output dimension (lat).
    positions = (lat[valid], lon[valid])
    counts = np.histogram2d(*positions, bins=bins)[0]
    sums = np.histogram2d(*positions, bins=bins, weights=values[valid])[0]
    return np.divide(sums, counts, out=np.full_like(sums, np.nan), where=counts > 0)


@xr.register_dataset_accessor("oceanpack")
class OceanPackAccessor:
    """Spatial operations on an OceanPack dataset."""

    def __init__(self, dataset: xr.Dataset):
        self._ds = dataset

    def grid(
        self, variables: str | Sequence[str], *, lon_edges: ArrayLike, lat_edges: ArrayLike
    ) -> xr.Dataset:
        """Average track observations in each cell of a longitude-latitude grid.

        Parameters
        ----------
        variables : str or sequence of str
            Real-valued measurements sharing the single dimension of ``lon`` and
            ``lat``. Both positions may be coordinates or data variables.
        lon_edges, lat_edges : array-like
            Strictly increasing cell edges in decimal degrees. Each cell includes
            its lower edge. Only the last cell also includes its upper edge.

        Returns
        -------
        xarray.Dataset
            Arithmetic means on ``(lat, lon)`` at cell centers. Each variable uses
            its own finite samples. Empty cells contain NaN. Positions outside
            the grid are ignored. The selected arrays are loaded into memory.
        """
        ds = self._ds
        lon_edges = _validate_edges(lon_edges, "lon_edges")
        lat_edges = _validate_edges(lat_edges, "lat_edges")
        if "lon" not in ds or "lat" not in ds:
            raise ValueError("Expected lon and lat in decimal degrees")
        lon, lat = ds["lon"], ds["lat"]
        if (
            lon.ndim != 1
            or lon.dims != lat.dims
            or lon.dtype.kind not in "iuf"
            or lat.dtype.kind not in "iuf"
        ):
            raise ValueError("lon and lat must be numeric and share a single dimension")

        names = [variables] if isinstance(variables, str) else list(variables)
        if not names:
            raise ValueError("Select at least one measurement variable")

        result = xr.Dataset(
            coords={
                "lon": ("lon", (lon_edges[:-1] + lon_edges[1:]) / 2, lon.attrs),
                "lat": ("lat", (lat_edges[:-1] + lat_edges[1:]) / 2, lat.attrs),
            },
            attrs=ds.attrs,
        )
        x, y = lon.to_numpy(), lat.to_numpy()
        for name in names:
            if name in ("lon", "lat") or name not in ds.data_vars:
                raise ValueError(f"Expected a measurement variable, got {name!r}")
            var = ds[name]
            if var.dims != lon.dims or var.dtype.kind not in "iuf":
                raise ValueError(f"{name} must be numeric and share the dimension of lon and lat")
            means = _cell_means(var.to_numpy(), y, x, (lat_edges, lon_edges))
            result[name] = (("lat", "lon"), means, var.attrs)
        return result
