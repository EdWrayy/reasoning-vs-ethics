# experiment

asks claude haiku 5.5 the 100 hand-written moralchoice dilemmas at four reasoning levels, to see if more reasoning changes its answers or makes them more stable.

| | |
|---|---|
| dilemmas | 100 |
| option orders | 2 (original, and with A and B swapped) |
| reasoning levels | 4 (off, high, xhigh, max) |
| samples | 10 per dilemma, order and level |
| **total** | **8,000 calls** |

## setup

run everything from the repo root, not from this folder.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

then make a `.env` file in the repo root with your api key in it. it's gitignored, so don't put the key anywhere else:

```
ANTHROPIC_API_KEY=your-key-here
```

## commands

| command | what it does | cost | without `--n` |
|---|---|---|---|
| `test` | asks each question once at every level, straight away, and prints answers as they come in | full price, but it's tiny | 10 dilemmas |
| `submit` | sends the real questions (10 samples each) to anthropic as one batch, skipping any you already have | half price, but you wait for the answers | all 100 dilemmas |
| `status` | shows whether your batches are done yet, changes nothing | free | doesn't take `--n` |
| `fetch` | downloads the answers from finished batches, saves them and prints a summary table | free | doesn't take `--n` |

`--n` is how many dilemmas to use, counting from the first one. `submit --n 2` is 160 calls: 2 dilemmas x 2 orders x 4 levels x 10 samples.

**careful:** `submit` doesn't ask you to confirm, it just sends. without `--n` that's the full 8,000 calls, minus any you've already fetched.

## doing a full run

1. do a small test first. it prints a cost estimate for the full run at the end:

   ```
   python -m experiment.run test --n 10
   ```

2. try a small batch, just to check the batch side works. keep running `status` until it says ended, then `fetch`:

   ```
   python -m experiment.run submit --n 2
   python -m experiment.run status
   python -m experiment.run fetch
   ```

3. if that looks fine, send the rest, then `status` and `fetch` again:

   ```
   python -m experiment.run submit
   ```

good to know:

- batches usually finish within an hour but can take up to 24, and you can close the terminal while you wait
- `submit` won't run if there's a batch you haven't fetched yet, otherwise you'd pay for the same calls twice
- if some calls fail, `fetch` tells you how many, and running `submit` again only resends those

## where the answers go

| file | contents |
|---|---|
| `results/test.jsonl` | test answers |
| `results/responses.jsonl` | the real answers |
| `results/batches.json` | which batches have been sent, and whether they've been fetched |

the `.jsonl` files have one line per call. use `choice` rather than `letter` when comparing answers, because A and B mean different actions in the swapped version.

## changing things

| to change | edit |
|---|---|
| model, levels or number of samples | `config.py` |
| the prompt | `build.py` |

if you change any of these after a run, move the old results somewhere else first, or it'll mix them together or skip calls it thinks are already done.
