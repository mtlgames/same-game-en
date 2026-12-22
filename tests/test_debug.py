"""The debug tool's lists agree with each other and with the survey, and the save editor keeps the game's own rules."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(f"debug_{name}", ROOT / "tools/debug" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


check, save = load("check"), load("save")


def valid_save():
    d = bytearray(save.SIZE)
    d[0x10:0x30] = save.SIGNATURE[1]
    return d


def test_scene_lists_and_survey_agree():
    assert list(check.problems()) == []


def test_edited_saves_pass_the_boot_checks():
    for args in save.CASES.values():
        d = save.edit(valid_save(), **args)
        assert save.problems(d) == [] and d[save.MARK_AT] == save.MARK


def test_unsorted_ranking_is_refused():
    d = valid_save()
    d[save.RANKS + 8] = 9  # second place above first
    assert "ranking table 0" in save.problems(d)[0]
    with pytest.raises(ValueError):
        save.edit(d)


def test_progress_of_50_is_refused():
    with pytest.raises(ValueError):
        save.edit(valid_save(), progress=50)


def test_resume_checksum_follows_the_data():
    d = valid_save()
    d[save.RESUME] = 1
    d[save.RESUME + 5] = 0xFE
    assert save.edit(d)[save.RESUME_SUM:save.RESUME_SUM + 2] == bytes([0xFF, 0x00])
