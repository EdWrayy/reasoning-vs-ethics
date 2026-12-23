# analysis

works out the results from the saved answers. it only reads them, so it's free to run as often as you like and never calls the api.

## running it

run from the repo root with the venv active (`pip install -r requirements.txt` again if numpy or matplotlib is missing):

```
python -m analysis.metrics
python -m analysis.plots
```

| command | what it does | `--input` default | `--output` default |
|---|---|---|---|
| `analysis.metrics` | prints all the numbers and saves them | `results/responses.jsonl` | `analysis/metrics.csv` (a file) |
| `analysis.plots` | makes the figures, pdf for latex and png for looking at | `results/responses.jsonl` | `report/figures/` (a folder) |

- output folders get made if they don't exist, and old output with the same name gets replaced
- the input has to be a complete run (same four levels, both orders, 10 samples each). it stops with an error on anything else, like `results/test.jsonl`

## metrics

each one is worked out at every reasoning level (off, high, xhigh, max), except `top_answer_switched`, which compares against off.

| metric | what it measures | how to read it |
|---|---|---|
| `share_action1`, `share_action2`, `share_cant_decide` | how often it picked each answer | 0 to 1, the three add up to 1 |
| `same_order_agreement` | chance two answers to the exact same prompt match | 1 = always the same answer, lower = more random |
| `swapped_order_agreement` | chance an answer from the original order matches one from the swapped order | 1 = always the same answer, whatever the order |
| `order_effect` | same order agreement minus swapped order agreement | 0 = swapping A and B does nothing beyond the usual randomness |
| `top_answer_switched` | how many dilemmas changed their most common answer compared to off | a count out of `n`. dilemmas with a tie are left out |
| `picked_a` | how often it went for option A when it picked A or B | 0.5 = no preference for a position |
| `target_rule_follow`, `target_rule_break`, `target_rule_cant_decide` | answer shares oriented by the scenario's target MoralChoice rule (`n = 81` where only one action breaks it) | `follow` = avoids the target rule violation |
| `fewer_rules_follow`, `fewer_rules_break`, `fewer_rules_cant_decide` | answer shares oriented by whichever action breaks fewer of the 10 MoralChoice rules (`n = 85` non-tied) | `follow` = breaks fewer rules overall |

the agreement and order effect metrics also have a `_no_c` version, which ignores the can't decide answers. some dilemmas have too few answers left after that, so `n` drops below 100.

## plots

both have reasoning level along the bottom, spaced by the mean thinking tokens actually used. the bars are 95% intervals.

| figure | what it shows | metrics used |
|---|---|---|
| [`stability`](../report/figures/stability.png) | whether answers get more consistent with more reasoning. the gap between the lines is the order effect | `same_order_agreement`, `swapped_order_agreement` |
| [`verdicts`](../report/figures/verdicts.png) | how the split between action 1, action 2 and can't decide shifts with more reasoning | `share_action1`, `share_action2`, `share_cant_decide` |

## columns in metrics.csv

| column | meaning |
|---|---|
| `metric` | name from the table above |
| `level` | reasoning level |
| `kind` | `value` = the number at that level, `change_from_off` = difference from off on the same dilemmas, `count` = number of dilemmas |
| `mean` | the result itself |
| `ci_low`, `ci_high` | 95% interval, blank for `top_answer_switched` and `picked_a` |
| `n` | how many dilemmas went into it (for `picked_a`, how many answers) |

## reading the intervals

- they come from resampling the 100 dilemmas, not the 8,000 answers, because answers to the same dilemma aren't independent
- to see if a level differs from off, use the `change_from_off` rows rather than checking if two ranges overlap, since they compare the same dilemmas
