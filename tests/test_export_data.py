import sys
import warnings
import pytest
import yaml
from nuctransportdb import export_data


@pytest.fixture
def make_config(tmp_path):
    # Build an export configuration for a site with one rock unit. All data is saved to tmp_path.
    def _make_config(nuclides, lithologies=("Sandstone",)):
        site = {"name": "Test", "description": "Test site", "Unit": {"simplified_lithology": list(lithologies)}}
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

    return _make_config


def load_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class TestExportSpeciesDiffusivityData:
    def test_silver_belongs_to_high_diffusivity_group(self, make_config, tmp_path):
        # Ag is a transition metal, but Ag+ belongs to the high diffusivity group
        export_data.export_species_diffusivity_data(make_config(["Ag-108m", "Cl-36", "Ni-59"]))
        value = {nuclide: entry[0]["value"] for nuclide, entry in load_yaml(tmp_path / "Unit.yaml").items()}
        assert value["Ag-108m"] == value["Cl-36"]
        assert value["Ag-108m"] > value["Ni-59"]

    def test_unknown_nuclide_uses_fallback_and_warns(self, make_config, tmp_path):
        with pytest.warns(UserWarning, match="No data found for Zz-1, Zz-2"):
            export_data.export_species_diffusivity_data(make_config(["Cl-36", "Zz-1", "Zz-2"]))

        species = load_yaml(tmp_path / "species_type.yaml")
        assert species["Zz-1"] == dict.fromkeys(species["Cl-36"])

        diffusivity = load_yaml(tmp_path / "Unit.yaml")
        assert diffusivity["Zz-1"][0]["value"] == diffusivity["Cl-36"][0]["value"]
        assert diffusivity["Zz-1"][0].keys() == diffusivity["Cl-36"][0].keys()


class TestExportNuclideEmittedEnergy:
    def test_unit_is_joule(self, make_config, tmp_path):
        with pytest.warns(UserWarning, match="No data found for Zz-1"):
            export_data.export_nuclide_emitted_energy(make_config(["I-129", "Zz-1"]))

        for entry in load_yaml(tmp_path / "emitted_energy.yaml").values():
            assert entry["unit_str"] == "kg*m^2/s^2"
            assert entry["unit_base"] == [1, 2, -2, 0, 0, 0, 0]


class TestExportSorptionDataForSite:
    def test_unsupported_rock_type_is_zero_and_warns(self, make_config, tmp_path):
        with pytest.warns(UserWarning, match="No data found for Claystone"):
            export_data.export_sorption_data_for_site(make_config(["I-129"], ["Claystone"]))
        assert load_yaml(tmp_path / "Unit.yaml")["I-129"][0]["value"] == 0.0

    def test_supported_rock_types_do_not_warn(self, make_config, tmp_path):
        rock_types = ["Crystalline", "Mudstone", "Sandstone", "Conglomerate", "Limestone", "Dolostone"]
        with warnings.catch_warnings():
            warnings.simplefilter("error", UserWarning)
            export_data.export_sorption_data_for_site(make_config(["I-129"], rock_types))
        assert load_yaml(tmp_path / "Unit.yaml")["I-129"][0]["value"] > 0


class TestMain:
    @pytest.mark.parametrize(
        ("config_text", "message"),
        [
            (None, "Config file not found"),
            ("", "Config file is empty"),
            ("nuclides: [I-129]", "Missing required config field"),
            ("nuclide_to_consider: I-129", "must be a list"),
        ],
    )
    def test_invalid_config_exits_with_reason(self, monkeypatch, tmp_path, config_text, message):
        config_path = tmp_path / "nuclide_config.yaml"
        if config_text is not None:
            config_path.write_text(config_text, encoding="utf-8")
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "export_data",
                "--config", str(config_path),
                "--path_to_site_yaml_file", str(tmp_path / "site.yaml"),
                "--path_to_save_sorption_data", str(tmp_path),
                "--path_to_save_nuclide_species_data", str(tmp_path),
                "--path_to_save_nuclide_water_diffusivity_data", str(tmp_path),
            ],
        )
        with pytest.raises(SystemExit, match=message):
            export_data.main()
