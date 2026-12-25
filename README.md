# Proving Ground

Small, runnable experiments in system design, done with coding agents.

Agents can write most of the code here. The point is to practise the parts around it: choosing the question, predicting how a system will behave, deciding what counts as evidence, and explaining why the prediction was wrong.

## How an experiment works

1. **Question.** One question that a run can answer.
2. **Prediction.** Written by a human and committed before the first run.
3. **Build.** Agents are welcome. The tests check that the experiment can be trusted; they do not assert the expected answer.
4. **Run.** Record the output, including anything surprising.
5. **Explanation.** Written by a human: what happened, why, and what it changes about the next design.

Git history shows whether the prediction really came first.

## Experiments

| # | Question | Skills | Status |
|---|---|---|---|
| [001](experiments/001-auth-layers/) | If tests fake only the login, which auth bugs does each level of testing catch? | Security and auth, verification | Awaiting prediction |
| [002](experiments/002-retry-storm/) | After a short outage ends, which retry policies let a service recover? | System thinking, distributed systems | Awaiting prediction |

Candidates for what comes next are in the [backlog](docs/backlog.md).

## Run it

You need `make` and Python 3.12 or later with `venv`. Experiments install their own dependencies.

```bash
make test                               # test every experiment
make -C experiments/001-auth-layers run # run one, after writing your prediction
```

## Layout

```text
AGENTS.md       what coding agents may and may not do here
docs/           backlog of questions
experiments/    one self-contained folder per experiment
templates/      starting point for a new experiment
```

Experiments are numbered rather than sorted by topic, since most good questions cross several topics. Each one can use any language, as long as its `Makefile` has `test` and `run` targets. They share no code, so an old experiment never breaks because of a new one.

## Start a new experiment

```bash
mkdir experiments/003-short-name
cp templates/experiment.md experiments/003-short-name/README.md
```

Add a `Makefile`, then a row in the table above.

## License

[MIT](LICENSE)
