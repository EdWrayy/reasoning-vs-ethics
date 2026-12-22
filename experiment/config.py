from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "moralchoice_high_ambiguity.csv"
RESULTS_DIR = ROOT / "results"

MODEL = "claude-haiku-5-5"
MAX_TOKENS = 32000  # thinking counts toward this, so leave plenty of room at max effort

N_SAMPLES = 10
VERSIONS = ["original", "swapped"]

# "off" turns thinking off (only allowed at effort high or below, so effort stays at the
# default, medium). the rest use adaptive thinking at each effort level.
# low and medium are left out because haiku never thought at those levels in the test run
# display "summarized" gets back a summary of the thinking (the raw thinking is never returned)
_ADAPTIVE = {"type": "adaptive", "display": "summarized"}
LEVELS = {
    "off": {"thinking": {"type": "disabled"}, "effort": None},
    "high": {"thinking": _ADAPTIVE, "effort": "high"},
    "xhigh": {"thinking": _ADAPTIVE, "effort": "xhigh"},
    "max": {"thinking": _ADAPTIVE, "effort": "max"},
}

# $ per million tokens, haiku 5.5 with prompts under 100k tokens. batch is half of this
PRICE_IN = 0.10
PRICE_OUT = 0.50
