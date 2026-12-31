import re
import uuid
from importlib.resources import files
import pytest
import yaml
from nuctransportdb import export_data
from nuctransportdb.generate_id import get_entry_str
from nuctransportdb.generate_id import ntd_namespace
from nuctransportdb.generate_id import remove_random_state
from nuctransportdb.generate_id import seed_from_id

DEFAULT_DIR = files("nuctransportdb") / "dataset" / "sorption_coefficient" / "default"


def written_seed(sampled_data):
    return int(re.search(r"random_state=(\d+)\)$", sampled_data).group(1))


def check_seeds(yaml_data):
    """Check that each entry is sampled with the seed of its ID and that its ID matches its content."""
    ids = []
    for nuclide, entries in yaml_data.items():
        for entry in entries:
            sampled_data = entry["probability_distribution"]["sampled_data"]
            if not isinstance(sampled_data, str):
                continue
            assert written_seed(sampled_data) == seed_from_id(entry["tag"]["ID"])
            assert str(uuid.uuid5(ntd_namespace(), get_entry_str(entry, nuclide))) == entry["tag"]["ID"]
            ids.append(entry["tag"]["ID"])
    return ids


def make_config(tmp_path, nuclides, lithologies):
    site = {"name": "Test", "description": "Test site", "Unit": {"simplified_lithology": lithologies}}
    path_to_site_yaml = tmp_path / "site.yaml"
    path_to_site_yaml.write_text(yaml.safe_dump(site), encoding="utf-8")
    return {
        "nuclide_to_consider": nuclides,
        "path_to_site_yaml": path_to_site_yaml,
        "path_to_save_sorption_data": tmp_path,
        "path_to_save_nuclide_species_data": tmp_path,
        "path_to_save_nuclide_water_diffusivity_data": tmp_path,
        "path_to_save_nuclide_emitted_energy_data": tmp_path,
    }


def test_seed_is_the_last_8_hex_digits_of_the_id():
    # a fixed number: the seed of an ID must be the same on every computer
    assert seed_from_id("f835ae38-b365-5ee0-8746-1bcd3299c967") == 0x3299C967 == 848939367


@pytest.mark.parametrize(
    "sampled_data",
    [
        "scipy.stats.uniform(loc=1, scale=2).rvs(size=10, random_state=5)",
        "scipy.stats.uniform(loc=1, scale=2).rvs(random_state=5, size=10)",
        "scipy.stats.uniform(loc=1, scale=2).rvs(size=10,  random_state = 123456)",
    ],
)
def test_id_does_not_depend_on_the_seed(sampled_data):
    assert remove_random_state(sampled_data) == "scipy.stats.uniform(loc=1, scale=2).rvs(size=10)"
    entry = {"type": "scalar", "source": "merged", "value": 2.0, "sampled_data": sampled_data, "description": None}
    entry_without_seed = {**entry, "sampled_data": remove_random_state(sampled_data)}
    assert get_entry_str(entry, "Cs-135") == get_entry_str(entry_without_seed, "Cs-135")


def test_merged_sorption_entries_are_sampled_with_their_own_seed(tmp_path):
    nuclides = ["Cs-135", "I-129", "U-238", "Se-79", "Ra-226"]
    export_data.export_sorption_data_for_site(make_config(tmp_path, nuclides, ["Mudstone", "Sandstone"]))

    ids = check_seeds(yaml.safe_load((tmp_path / "Unit.yaml").read_text(encoding="utf-8")))

    assert len(ids) == len(nuclides)
    assert len({seed_from_id(entry_id) for entry_id in ids}) == len(ids)


def test_default_entries_are_sampled_with_the_seed_of_their_id():
    ids = []
    for path in DEFAULT_DIR.iterdir():
        if path.name.endswith(".yaml"):
            ids += check_seeds(yaml.safe_load(path.read_text(encoding="utf-8")))

    assert ids
    # identical entries in several default files share their ID; different entries never share a seed
    assert len({seed_from_id(entry_id) for entry_id in set(ids)}) == len(set(ids))


def test_each_nuclide_diffusivity_is_sampled_with_its_own_seed(tmp_path):
    # these nuclides all belong to the high diffusivity group, so they have the same distribution
    nuclides = ["Cs-135", "I-129", "Cl-36"]
    export_data.export_species_diffusivity_data(make_config(tmp_path, nuclides, ["Mudstone"]))

    ids = check_seeds(yaml.safe_load((tmp_path / "Unit.yaml").read_text(encoding="utf-8")))

    assert len(ids) == len(nuclides)
    assert len({seed_from_id(entry_id) for entry_id in ids}) == len(ids)
