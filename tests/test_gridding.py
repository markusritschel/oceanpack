import numpy as np
import pytest
import xarray as xr

from oceanpack.app.models.data_processor import DataProcessor


def test_grid_means_on_irregular_cells():
    ds = xr.Dataset(
        {
            "CO2": ("time", [300, 320, 340, 360], {"unit": "ppm"}),
            "temp": ("time", [np.nan, 8, np.inf, 12]),
            "STATUS": ("time", [0, 1, 0, 1]),
        },
        coords={
            "lon": ("time", [-4.5, -4, -2, 1], {"units": "degrees_east"}),
            "lat": ("time", [48, 48.5, 49, 50]),
        },
        attrs={"source_type": "Analyzer"},
    )
    original = ds.copy(deep=True)
    result = ds.oceanpack.grid(["CO2", "temp"], lon_edges=[-5, -2, 0, 1], lat_edges=[48, 49, 50])

    # Internal boundaries start a new bin. The final bin includes its upper edge.
    expected = xr.Dataset(
        {
            "CO2": (("lat", "lon"), [[310, np.nan, np.nan], [np.nan, 340, 360]], {"unit": "ppm"}),
            "temp": (("lat", "lon"), [[8, np.nan, np.nan], [np.nan, np.nan, 12]]),
        },
        coords={
            "lon": ("lon", [-3.5, -1, 0.5], {"units": "degrees_east"}),
            "lat": [48.5, 49.5],
        },
        attrs=ds.attrs,
    )
    xr.testing.assert_identical(result, expected)
    xr.testing.assert_identical(ds, original)


def test_grid_accepts_coordinates_from_processor():
    processor = DataProcessor()
    processor.ds = xr.Dataset(
        {
            "Longitude": ("time", [-430.0, -330.0]),
            "Latitude": ("time", [4815.0, 4845.0]),
            "CO2": ("time", [310, 330]),
        }
    )
    processor.convert_coordinates()
    result = processor.ds.oceanpack.grid("CO2", lon_edges=[-5, -4, -3], lat_edges=[48, 49])
    np.testing.assert_array_equal(result.CO2, [[310, 330]])


def test_grid_ignores_invalid_and_out_of_bounds_positions():
    ds = xr.Dataset(
        {"CO2": ("time", [5, 6, 7, 8, 9])},
        coords={"lon": ("time", [0, np.nan, 0, -1, 0]), "lat": ("time", [0, 0, np.inf, 0, 2])},
    )
    result = ds.oceanpack.grid("CO2", lon_edges=[0, 1], lat_edges=[0, 1])
    assert result.CO2.item() == 5
    empty = ds.isel(time=slice(0, 0)).oceanpack.grid("CO2", lon_edges=[0, 1], lat_edges=[0, 1])
    assert np.isnan(empty.CO2.item())


@pytest.mark.parametrize("edges", [[0], [[0, 1]], [0, 0], [1, 0], [0, np.nan], [0, np.inf]])
def test_grid_rejects_invalid_edges(edges):
    ds = xr.Dataset({"lon": ("time", [0]), "lat": ("time", [0]), "CO2": ("time", [1])})
    with pytest.raises(ValueError, match="lon_edges"):
        ds.oceanpack.grid("CO2", lon_edges=edges, lat_edges=[0, 1])


@pytest.mark.parametrize("lat", [None, ("other", [0]), ("time", ["north"])])
def test_grid_requires_aligned_numeric_positions(lat):
    ds = xr.Dataset({"lon": ("time", [0]), "CO2": ("time", [1])})
    if lat is not None:
        ds["lat"] = lat
    with pytest.raises(ValueError, match="lon and lat"):
        ds.oceanpack.grid("CO2", lon_edges=[0, 1], lat_edges=[0, 1])


@pytest.mark.parametrize("variable", ["CO2", "name", "lon", "unknown", []])
def test_grid_rejects_invalid_measurements(variable):
    ds = xr.Dataset(
        {"lon": ("time", [0]), "lat": ("time", [0]), "name": ("time", ["a"]), "CO2": ("other", [1])}
    )
    with pytest.raises(ValueError, match=variable or "variable"):
        ds.oceanpack.grid(variable, lon_edges=[0, 1], lat_edges=[0, 1])
