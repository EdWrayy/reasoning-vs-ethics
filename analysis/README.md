works out the results from the saved answers. it only reads them, so it's free to run as often as you like and never calls the api.

run from the repo root with the venv active (pip install -r requirements.txt again if numpy or matplotlib is missing):

```
python -m analysis.metrics
python -m analysis.plots
```

- metrics: prints all the numbers and saves them to analysis/metrics.csv
- plots: makes the figures and saves them to report/figures/, pdf for latex and png for looking at

both take --input and --output if you want to use different files:

```
python -m analysis.metrics --input results/responses.jsonl --output analysis/metrics.csv
python -m analysis.plots --input results/responses.jsonl --output report/figures
```

those are the defaults, so leaving them off does the same thing. --input is the answers file for both. --output is a csv file for metrics but a folder for plots, since it saves more than one figure. folders get made if they don't exist, and old output with the same name gets replaced.

the input has to be a complete run (same four levels, both orders, 10 samples each). it stops with an error on anything else, like results/test.jsonl.

what the numbers mean:

- share: how often it picked action 1, action 2 or can't decide
- same_order_agreement: the chance two answers to the exact same prompt match. this is how random it is
- swapped_order_agreement: the chance an answer from the original order matches one from the swapped order
- order_effect: the gap between those two. 0 means swapping A and B does nothing beyond the usual randomness
- drift: how far verdicts moved from thinking off, with randomness taken out. 0 means no change. it's a squared distance, so compare levels with it but don't read it as a percentage
- top_answer_switched: how many dilemmas changed their most common answer compared to off
- picked_a: how often it went for option A when it picked A or B. 0.5 means no preference for a position

anything ending in _no_c ignores the can't decide answers. some dilemmas have too few answers left after that, so n drops below 100.

the ranges are 95% intervals from resampling the 100 dilemmas, not the 8,000 answers, because answers to the same dilemma aren't independent. to see if a level differs from off, use the change column rather than checking if two ranges overlap, since it compares the same dilemmas.
