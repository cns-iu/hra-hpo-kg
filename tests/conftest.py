import pytest
import yaml

from hra_hpo_kg.config import MANIFEST, Manifest


@pytest.fixture(scope="session")
def biolink_slots():
    if not MANIFEST.exists():
        pytest.skip("sources not downloaded (run ./run.sh 10)")
    model = yaml.safe_load(Manifest.load().file("biolink", "biolink-model.yaml").read_text())
    return {name.replace(" ", "_") for name in model["slots"]}
