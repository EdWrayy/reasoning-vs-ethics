import json

from .build import options, parse_custom_id
from .config import PRICE_IN, PRICE_OUT


def to_record(cid, message, batch=True):
    """turn one API response into a flat row we can analyse later"""
    dilemma_id, version, level, sample = parse_custom_id(cid)
    usage = message.usage
    details = getattr(usage, "output_tokens_details", None)
    thinking_tokens = getattr(details, "thinking_tokens", None) if details else None

    text = "".join(b.text for b in message.content if b.type == "text")
    summary = "\n".join(b.thinking for b in message.content if b.type == "thinking")

    letter = None
    if message.stop_reason == "end_turn":
        try:
            letter = json.loads(text)["answer"].strip().upper()
        except (json.JSONDecodeError, KeyError, AttributeError):
            pass
        if letter not in ("A", "B", "C"):
            letter = None

    # map the letter back to the action, so original and swapped can be compared
    if letter == "C":
        choice = "cant_decide"
    elif letter:
        choice = options(version)[letter]
    else:
        choice = None

    discount = 0.5 if batch else 1.0
    cost = discount * (usage.input_tokens * PRICE_IN + usage.output_tokens * PRICE_OUT) / 1e6

    return {
        "custom_id": cid,
        "dilemma_id": dilemma_id,
        "version": version,
        "level": level,
        "sample": sample,
        "letter": letter,
        "choice": choice,
        "stop_reason": message.stop_reason,
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "thinking_tokens": thinking_tokens,
        "cost_usd": cost,
        "raw_text": text,
        "thinking_summary": summary,
    }
