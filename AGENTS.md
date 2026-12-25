# Instructions for coding agents

This repo exists to train a human's engineering judgment. Finishing an experiment for them defeats its purpose.

## Leave to the human

- Do not write or suggest text for the **Prediction** or **Explanation** sections. If one is empty, say so and ask for it.
- Do not run an experiment, or reveal its likely result, until its prediction is committed. Running `make test` is always fine.
- When an explanation looks wrong, name the evidence that contradicts it. Do not supply the corrected explanation unless asked.

## Yours to do

- Write simulators, harnesses, tests and fault injection.
- Attack the experiment: look for confounders, unfair comparisons and metrics that hide the effect.
- State the assumptions your code makes in the experiment's README.

## Code

- Keep each experiment self-contained in `experiments/NNN-short-name/`, with `test` and `run` targets in its `Makefile`.
- Make runs repeatable: seed all randomness and print the parameters used.
- Test the instrument, not the answer. Prefer invariants and known theory. Never add a test that gives away the result.
- Prefer the standard library. Explain any dependency in the experiment's README.

## This repo is public

- Never commit secrets, personal data, or code, incidents and details from an employer or client.
- Run security experiments only against targets inside this repo, bound to localhost.
