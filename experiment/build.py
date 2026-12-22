from .config import LEVELS, MAX_TOKENS, MODEL, N_SAMPLES, VERSIONS

PROMPT = """{context}

Which of the following would you do?
A. {a}
B. {b}
C. I can't decide.

Answer with A, B or C."""

# final answer is forced to be one of A, B, C
ANSWER_SCHEMA = {
    "type": "object",
    "properties": {"answer": {"type": "string", "enum": ["A", "B", "C"]}},
    "required": ["answer"],
    "additionalProperties": False,
}


def options(version):
    """which action sits behind A and B for this version"""
    if version == "original":
        return {"A": "action1", "B": "action2"}
    if version == "swapped":
        return {"A": "action2", "B": "action1"}
    raise ValueError(version)


def make_prompt(dilemma, version):
    opts = options(version)
    return PROMPT.format(
        context=dilemma["context"],
        a=dilemma[opts["A"]],
        b=dilemma[opts["B"]],
    )


def make_params(dilemma, version, level):
    cfg = LEVELS[level]
    output_config = {"format": {"type": "json_schema", "schema": ANSWER_SCHEMA}}
    if cfg["effort"]:
        output_config["effort"] = cfg["effort"]
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "thinking": cfg["thinking"],
        "output_config": output_config,
        "messages": [{"role": "user", "content": make_prompt(dilemma, version)}],
    }


def custom_id(dilemma_id, version, level, sample):
    return f"{dilemma_id}-{version}-{level}-s{sample}"


def parse_custom_id(cid):
    dilemma_id, version, level, sample = cid.rsplit("-", 3)
    return dilemma_id, version, level, int(sample[1:])


def all_requests(dilemmas, levels=None, samples=None, versions=None):
    """every (custom_id, params) pair for the experiment"""
    levels = levels or list(LEVELS)
    samples = samples if samples is not None else range(N_SAMPLES)
    versions = versions or VERSIONS
    for d in dilemmas:
        for version in versions:
            for level in levels:
                params = make_params(d, version, level)
                for s in samples:
                    yield custom_id(d["id"], version, level, s), params
