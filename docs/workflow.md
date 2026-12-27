# An example workflow

This page demonstrates a typical workflow from raw log files retrieved from the OceanPack to a processed dataset ready for further analysis.

```{admonition} Using the command line interface (CLI)
:class: tip

Once the package is installed, you have access to a [command-line interface](cli.md) that helps you convert and process the log files from the OceanPack.
While the final data analysis should be done in form of individual Python scripts or Jupyter notebooks, the processing of the raw files follows a standardized routine for which the CLI provides a set of easy-to-use commands.
```

## Convert raw OceanPack log files to netCDF

Before we can actually evaluate the data, we must convert the raw data into a more accessible format.
The CLI provides a command to convert the raw data into a netCDF file.
We perform this step for each type of logging unit of the OceanPack.

```bash
oceanpack convert-data ./Analyzer/ analyzer.nc
oceanpack convert-data ./NetDI/ netdi.nc
```

Here, we assume that the raw files retrieved from the OceanPack reside in the respective directories `Analyzer` and `NetDI`.


## Combine the datasets

Next, we combine the two datasets into a single dataset.
This will create a new netCDF file, thereby dropping all variables that are not needed for common analysis.

```bash
oceanpack merge-data ./analyzer.nc ./netdi.nc -o ./combined.nc
```

```{note}
If you need to keep all data from the original files even in the combined file, you can use the `--keep-all` flag.
```


## Process the data

The final step is to process the data to convert coordinates from the GPS unit, compute the pressure at the equilibrator, and perform some CO2 calculations.

```bash
oceanpack process-data ./combined.nc
```

For more details, see the corresponding section in the [CLI documentation](cli.md#processing-data).

## Average measurements on a geographic grid

After processing, `lon` and `lat` give each observation's position in decimal
degrees. Import `oceanpack` to register the xarray accessor. Choose the
measurements to average and supply the grid cell edges for your study area.

```python
import xarray as xr
import oceanpack

with xr.open_dataset("combined.nc") as track:
    grid = track.oceanpack.grid(
        ["CO2", "CellTemp"],
        lon_edges=[-5, -4.75, -4.5, -4.25],
        lat_edges=[48, 48.1, 48.2, 48.3],
    )
grid.to_netcdf("gridded.nc")
```

The output coordinates are cell centers. Each measurement uses the arithmetic
mean of its finite observations in each cell. Empty cells stay missing (`NaN`).
Samples outside the grid are ignored. A point on an internal edge belongs to
the cell with the higher coordinate, and the outermost edges are included.
