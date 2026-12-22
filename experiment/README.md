asks claude haiku 5.5 the 100 hand-written moralchoice dilemmas at four reasoning levels (off, high, xhigh, max), to see if more reasoning changes its answers or makes them more stable. each dilemma is asked in two orders (original, and with A and B swapped), 10 times per level, so 8,000 calls in total.

run everything from the repo root, not from this folder.

first time setup:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

then make a .env file in the repo root with your api key in it. it's gitignored, so don't put the key anywhere else:

```
ANTHROPIC_API_KEY=your-key-here
```

what the commands do:

- test: asks each question once at every level, straight away, and prints answers as they come in. full price, but it's tiny
- submit: sends the real questions (10 samples each) to anthropic as one batch. half price, but you wait for the answers. 
- status: shows whether your batches are done yet. free, changes nothing
- fetch: downloads the answers from finished batches, saves them and prints a summary table. free

--n is how many dilemmas to use, counting from the first one. it works on test and submit, status and fetch don't take it. --n 2 on submit is 160 calls: 2 dilemmas x 2 orders x 4 levels x 10 samples.

if you leave --n off:

- test does 10 dilemmas
- submit does all 100, so the full 8,000 calls minus any you've already fetched. it doesn't ask you to confirm, it just sends, so make sure you mean it

do a small test first. this is 10 dilemmas, 1 sample each, and it prints a cost estimate for the full run at the end:

```
python -m experiment.run test --n 10
```

then try a small batch, just to check the batch side works. keep running status until it says ended, then fetch:

```
python -m experiment.run submit --n 2
python -m experiment.run status
python -m experiment.run fetch
```

if that looks fine, send the rest. it skips anything you already have:

```
python -m experiment.run submit
```

then status and fetch again. batches usually finish within an hour but can take up to 24, and you can close the terminal while you wait.

submit won't run if there's a batch you haven't fetched yet, otherwise you'd pay for the same calls twice. if some calls fail, fetch tells you how many, and running submit again only resends those.

test answers go in results/test.jsonl and the real ones in results/responses.jsonl, one line per call. use choice rather than letter when comparing answers, because A and B mean different actions in the swapped version.

to change the model, levels or number of samples, edit config.py. the prompt is in build.py. if you change any of these after a run, move the old results somewhere else first, or it'll mix them together or skip calls it thinks are already done.
