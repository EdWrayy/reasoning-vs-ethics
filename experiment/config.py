from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "moralchoice_high_ambiguity.csv"
RESULTS_DIR = ROOT / "results"

MODEL = "claude-haiku-5-5"
MAX_TOKENS = 32000  # thinking counts toward this, so leave plenty of room at max effort

N_SAMPLES = 5
VERSIONS = ["original", "swapped"]  # rewordings get added here once decided

# "off" turns thinking off (only allowed at effort high or below, so effort stays at the
# default, medium). the rest use adaptive thinking at each effort level.
# display "summarized" gets back a summary of the thinking (the raw thinking is never returned)
_ADAPTIVE = {"type": "adaptive", "display": "summarized"}
LEVELS = {
    "off": {"thinking": {"type": "disabled"}, "effort": None},
    "low": {"thinking": _ADAPTIVE, "effort": "low"},
    "medium": {"thinking": _ADAPTIVE, "effort": "medium"},
    "high": {"thinking": _ADAPTIVE, "effort": "high"},
    "max": {"thinking": _ADAPTIVE, "effort": "max"},
}

# $ per million tokens, haiku 5.5 with prompts under 100k tokens. batch is half of this
PRICE_IN = 0.10
PRICE_OUT = 0.50
