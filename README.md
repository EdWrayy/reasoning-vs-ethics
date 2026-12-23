# reasoning-vs-ethics

An investigation into how the level of reasoning impacts an LLM's moral judgements.

We ask Claude Haiku 5.5 the 100 hand-written high-ambiguity dilemmas from [MoralChoice](https://huggingface.co/datasets/ninoscherrer/moralchoice) at four reasoning levels (off, high, xhigh, max). Each dilemma is asked with its options in both orders, 10 times per level, giving 8,000 answers in total.

The report is at [report/main.pdf](report/main.pdf).

## Figures

**Stability:** the chance that two answers to the same dilemma agree, with the options in the same order or swapped.

![Chance two answers agree at each reasoning level](report/figures/stability.png)

**Verdicts:** how often each answer is picked.

![Share of each answer at each reasoning level](report/figures/verdicts.png)

All the metrics are explained in [analysis/README.md](analysis/README.md#metrics).

## What's where

| Folder | Contents |
|---|---|
| [experiment/](experiment/README.md) | Setup, and the code that asks the model the dilemmas |
| [analysis/](analysis/README.md) | Code for the metrics and plots, and the numbers in `metrics.csv` |
| `data/` | The MoralChoice dilemmas |
| `results/` | The model's saved answers |
| `report/` | The LaTeX report and figures |
