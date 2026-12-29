from pathlib import Path
import pytest
from nuctransportdb import property2dataframe
from nuctransportdb.merge_method import value_empty_mask
from nuctransportdb.merge_method import value_invalid_mask
from nuctransportdb.property2dataframe import load_nuclide_sorption_data


@pytest.fixture(scope="module")
def merged_df():
    # Load the all properties into a DataFrame
    return load_nuclide_sorption_data()

@pytest.fixture(scope="module")
def sourced_property_df(merged_df):
    # drop empty data entry
    return merged_df.dropna(subset=["source"]).copy()


def test_sourced_properties_do_not_have_empty_values(sourced_property_df):
    # Check if there are empty data with a valid source
    empty_mask = value_empty_mask(sourced_property_df)
    assert sourced_property_df[
        empty_mask
    ].empty, f"Rows with missing data:\n{sourced_property_df[empty_mask]}"


def test_sourced_properties_do_not_have_invalid_values(sourced_property_df):
    # check if the value entry is valid
    is_invalid_mask = value_invalid_mask(sourced_property_df)
    assert sourced_property_df[
        is_invalid_mask
    ].empty, f"Rows with invalid entries:\n{sourced_property_df[is_invalid_mask]}"


def test_property_name_is_the_folder_name(merged_df):
    # the path separator differs between operating systems
    assert set(merged_df["nuclide_property"]) == {"sorption_coefficient"}


def test_default_data_is_left_out_for_unresolved_path(merged_df, monkeypatch):
    # the path to the package can contain symlinks or ".."
    package_dir = Path(property2dataframe.__file__).parent
    unresolved_dir = package_dir / ".." / package_dir.name
    monkeypatch.setattr(property2dataframe, "files", lambda _: unresolved_dir)
    assert len(load_nuclide_sorption_data()) == len(merged_df)
