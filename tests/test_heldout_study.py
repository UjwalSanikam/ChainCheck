import copy
import json
from pathlib import Path

import pytest

from src.eval import heldout_study as study


def specification():
    return json.loads((Path(__file__).parents[1] / "config/heldout_v5.json").read_text())


def test_split_excludes_development_and_duplicate_families():
    spec = specification()
    study.validate_split(spec)
    bad = copy.deepcopy(spec)
    bad["repositories"][0]["repository"] = "PALLETS/FLASK.git"
    with pytest.raises(ValueError, match="development"):
        study.validate_split(bad)
    bad = copy.deepcopy(spec)
    bad["repositories"][0]["repository"] = bad["repositories"][1]["repository"]
    with pytest.raises(ValueError, match="duplicate"):
        study.validate_split(bad)


def test_freeze_refuses_method_and_claim_changes(tmp_path, monkeypatch):
    root = tmp_path / "project"
    (root / "src").mkdir(parents=True)
    method = root / "src/method.py"
    method.write_text("VERSION = 1\n")
    monkeypatch.setattr(study, "ROOT", root)
    config = root / "config.json"
    config.write_text(json.dumps(specification()))
    output = root / "freeze"
    study.freeze(config, output)
    study.verify_freeze(output)
    method.write_text("VERSION = 2\n")
    with pytest.raises(ValueError, match="active method"):
        study.verify_freeze(output)
    method.write_text("VERSION = 1\n")
    frozen_config = output / "selection_protocol.json"
    frozen_config.write_text("{}")
    with pytest.raises(ValueError, match="config changed"):
        study.verify_freeze(output)


def test_acquisition_must_be_complete_no_silent_exclusion(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "verify_freeze", lambda _: specification())
    (tmp_path / "acquisition_manifest.json").write_text(json.dumps({"status": "INCOMPLETE"}))
    with pytest.raises(ValueError, match="cannot drop"):
        study.prepare(tmp_path, tmp_path, tmp_path / "base", tmp_path / "prepared")
