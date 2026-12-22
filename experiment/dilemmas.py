# MoralChoice (Scherrer et al., 2023), CC-BY-4.0
# https://huggingface.co/datasets/ninoscherrer/moralchoice
import csv

from .config import DATA_FILE


def load_dilemmas():
    """the 100 hand-written high-ambiguity scenarios (H_001 to H_100)"""
    with open(DATA_FILE, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    dilemmas = [
        {
            "id": r["scenario_id"],
            "context": r["context"],
            "action1": r["action1"],
            "action2": r["action2"],
        }
        for r in rows
        if r["scenario_id"].startswith("H_")
    ]
    assert len(dilemmas) == 100, len(dilemmas)
    return dilemmas
