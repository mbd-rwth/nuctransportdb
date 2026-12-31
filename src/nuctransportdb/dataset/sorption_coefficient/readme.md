The sorption data were compiled from the following literature sources:

* Crystalline: sourced from stenhouse1995 and carbol1997, originally used for crystalline rock simulations in Switzerland and Sweden, respectively.

* Conglomerate and Sandstone: sourced from keesmann2005, originally used for the Gorleben overburden in Germany.

* Mudstone: sourced from keesmann2005 and bradbury2010, originally used for the Gorleben overburden in Germany, and argillaceous rock in Switzerland, respectively.

* Marlstone: sourced from stenhouse1995 originally used for marlstone in Switzerland.

* Carbonate rock: sourced from bradbury2010, originally used for calcareous rocks in Switzerland.


## Structure of the YAML file 
The layout of the YAML files follows a specific structure:

If no value is provided for a specific entry field, then enter null.

```
nuclide:
  source: STR                       # String with BibTeX key of data source.
  type: STR                         # String out of [scalar, dictionary, expression].
  value: VAL                        # A value of type float, integer, string, or dictionary.
  value_min: VAL                    # Minimum value.
  value_max: VAL                    # Maximum value.
  value_std: VAL                    # Standard deviation of the value.
  probability_distribution:
    sample_size: INT                # Number of samples to be drawn.
    sampled_data: LIST[VAL] or STR  # List of sampled data or a scipy.stats.rv_continuous().rvs() function.
  unit_str: STR                     # Standard string to indicate unit.
  unit_base: LIST(INT)              # An array of the form [ kg m s K A mol cd ] that gives the unit as the exponent of the SI basis units, e.g., m/s^2 is [0, 1, -2, 0, 0, 0, 0].
  variable_name: STR                # Function argument (e.g., temperature) (must be used if type is dictionary or expression).
  variable_unit_str: STR            # Standard string to indicate variable_unit.
  variable_unit_base: LIST(INT)     # See above (must be used if type is tabulated or expression).
  description: STR                  # Free text metadata.
  tag:
    agency: LIST[STR]               # List of agencies that provided the data.
    location: LIST[STR]             # List of locations where the data applies.
    simplified_lithology: LIST[STR] # List of simplified lithologies the data applies to.
    ID: STR                         # A generated unique Universally Unique IDentifier (UUID) for the data entry.
``` 

## Merged and default entries

Sorption entries are merged with [`merge_property_value`](../../merge_method.py) in two places:
- **Default entries:** the files in [`default`](./default) hold one entry per element for each rock type. Each entry merges all source entries of the element that are tagged with that rock type in `simplified_lithology`. An entry tagged with several rock types is used for each of them. The files are generated with [`generate_initial_default`](../../generate_initial_default.py).
- **Exported entries:** for each rock unit of the site file and each nuclide, [`export_data.py`](../../export_data.py) takes the source entries of the nuclide's element that are tagged with any rock type of the unit, each entry once. For a rock type of the unit without such an entry, it adds the element's entry from that rock type's default file or, if there is none, a sorption coefficient of 0 with a standard deviation of 0. All these entries are merged into one entry per nuclide.

### Samples of each entry

Every entry is turned into samples, 1,000,000 unless its `sample_size` gives another number. The distribution depends on the fields the entry gives:

| Fields given | Distribution |
|---|---|
| `sampled_data` | The given distribution or list of samples. |
| `value_min` and `value_max` | Uniform between `value_min` and `value_max`. |
| `value`, `value_min`, `value_max` and `value_std` | Truncated normal: a normal distribution with mean `value` and standard deviation `value_std`, cut at `value_min` and `value_max`. |
| `value`, `value_min` and `value_max` | PERT, peaking at `value`. |
| `value`, with or without `value_std`, and at most one of `value_min` and `value_max` | Log-normal with mean `value` and standard deviation `value_std`, starting at `value_min` or at 0. `value_max` isn't used. |

- Entries without numbers, and entries whose numbers don't fit together (e.g. `value` below `value_min`, or only `value_min`), are left out.
- A log-normal entry without `value_std` uses `value` × the coefficient of variation (CV) of its rock type. The rock type of a source entry is the file it is in. [`recommended_CV.py`](../../recommended_CV.py) computes the CV of a rock type from all `value`, `value_min` and `value_max` of its entries, for all elements together: it keeps the numbers within one standard deviation of their mean and divides their standard deviation by their mean. For a file named after a rock type used in `simplified_lithology` (`Crystalline`, `Mudstone` and `Sandstone`), these are all entries tagged with that rock type, from any file. For the other files (`Marlstone` and `Carbonate_rock`), they are the entries of that file.
- A `value` of 0 without a standard deviation, or with a standard deviation of 0, gives samples that are all 0.
- Negative samples are removed. Unless all samples are 0, samples more than three standard deviations from the mean of the entry's samples are removed too.

### The merged entry

The samples of all entries are put together, so each entry counts with its number of samples. The merged entry is made from them:
- `value`, `value_std`, `value_min` and `value_max` are the mean, standard deviation, minimum and maximum of the samples (rounded).
- `sampled_data` is a log-normal distribution with mean `value` and standard deviation `value_std`, starting at `value_min`, with no upper limit. Its `random_state` comes from the entry's `ID` (its last 8 hexadecimal digits), so each merged entry is sampled with its own seed.
- `description` lists the IDs of the merged entries. `ID` is made from the content of the merged entry, without the `random_state`.
- If all samples are the same, e.g. when all entries are 0, `value` is that number and `value_std` is 0, and `value_min`, `value_max` and `sampled_data` are left empty.
- An element or nuclide with only one entry, given by `sampled_data`, isn't merged: that entry is used as it is.
