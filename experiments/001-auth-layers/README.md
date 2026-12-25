# 001: Auth layers

**Status:** Awaiting prediction

## Question

If tests fake only the *identity proof* and keep every later check real, which auth bugs can each level of testing catch, and which slip through?

This decides which auth tests run on every change, which need a real login, and what must be checked in production settings.

## The idea

"Logged in" is several separate decisions. Each layer answers one question and hands a smaller, more trusted fact to the next.

| Layer | Question it answers | Here | In a real system, for example |
|---|---|---|---|
| Identity proof | Are you who you say you are? | `identity.py` | Ory Kratos, Auth0, Keycloak |
| Edge | May this person enter this workspace at all? | `edge.py` | Ory Oathkeeper, Envoy |
| Trusted token | Did our edge really vouch for this request, for this service, just now? | `tokens.py`, `service.py` | A short-lived signed JWT |
| Permission | May this person do this action? | `permissions.py`, `service.py` | Ory Keto, OpenFGA, a roles table |
| Data | Does this record belong to this workspace? | `service.py` | A tenant filter, Postgres row-level security |
| Settings | Is anything trusted here that should exist only in tests? | `stack.py` | Deployment config and policy checks |

The approach under test is **fake the key, keep the lock**. A test issuer replaces the password login, but the edge and the service still run every check. The service has no "test mode" and cannot tell how the caller logged in.

```text
real login  ── session cookie ──┐
                                ├─► edge ── signed token ──► notes service ──► data
test issuer ── test token ──────┘
```

## Setup

A notes API with two tenants, Acme and Globex. The edge and the service are separate HTTP servers on localhost.

| Person | Acme | Globex |
|---|---|---|
| `u-admin` | admin | |
| `u-viewer` | viewer | |
| `u-agency` | viewer | admin |
| `u-globex` | | admin |
| `u-guest` | | |

Viewers can read notes. Admins can also delete them.

| Level | What runs | Who the caller is |
|---|---|---|
| L0 | The permission rules alone | A role name |
| L1 | The service's request handling, with fake permissions | Injected by the test |
| L2 | The service over HTTP, with real token checks and permissions | A token signed by the test |
| L3 | Edge and service | Test issuer |
| L4 | Edge and service | Real password login, plus a comparison with the test issuer |
| L5 | Edge and service with production settings | Real login, then a test token that should be refused |

Each run plants one bug, then runs all six levels. Higher levels do not repeat every test from the levels below.

## Part 1: Predict

_Human only. Commit this before `make run`._

Work from the tables above, without opening `levels/` or `faults.py`. For each bug, name the **lowest** level that catches it, or write `none`.

| Bug | What goes wrong | Lowest level | Confidence |
|---|---|---|---|
| `logout-keeps-session` | Logging out does not end the session | | |
| `session-uses-email` | Real login identifies people by email; the test issuer uses their ID | | |
| `edge-skips-membership` | The edge lets non-members through | | |
| `edge-wrong-audience` | The edge addresses its tokens to the wrong service name | | |
| `signature-not-verified` | The service accepts forged tokens | | |
| `audience-not-checked` | The service accepts tokens meant for another service | | |
| `expiry-not-checked` | The service accepts expired tokens | | |
| `viewer-may-delete` | The permission rules let viewers delete | | |
| `delete-skips-check` | The delete route never checks permission | | |
| `role-claim-trusted` | The service believes the role in the token and skips the live lookup | | |
| `new-export-route` | Someone adds an export route and forgets its permission check | | |
| `lookup-ignores-tenant` | A note is fetched by ID without checking its workspace | | |
| `production-trusts-test` | Production settings accept the test issuer | | |

- How many of the 13 would get through if you only ran L0 to L3:
- Which bugs would an attacker care about most, and why:
- What result would prove the "fake the key" approach wrong:

## Part 2: Run and explain

```bash
make test  # safe before predicting: checks the lab, not the answer
make run   # shows the answer
```

You need `make` and Python 3.12 or later with `venv` (`sudo apt install python3-venv` on Ubuntu).

Paste the output here, with the commit it came from:

_Human only:_

- Each prediction I got wrong, and what I misunderstood:
- For each layer, what the next layer would still stop if this one failed:
- Bugs that a higher level missed even though a lower one caught them, and whether that is a problem:

## Part 3: Change it yourself

_Human only. Agents may review it, but not write it._

1. For any bug marked `none`, add a test at the lowest level that can catch it. Aim to catch the next bug of that kind too, not just this one.
2. Add a new bug to `faults.py` that gets past every level. Predict that it will, then check.
3. Write the test that catches your bug, and run `make test` to confirm the correct system still passes.

## Part 4: Write the strategy

_Human only. One page, for a system you might really build._

For each layer in the first table:

- Who makes the decision, and what do they trust?
- If it breaks, does it let people in or lock them out? Who notices?
- What is the cheapest test that catches it, and when does that test run?
- What do we adopt rather than build?

Then ask an agent to attack the page, and record what you changed.

## Done when

You can answer these without looking anything up:

- Why does the service check a token that the edge has already issued?
- Why must a token name the service it is meant for?
- When is it safe to use the role inside a token, and when is it not?
- Why is a "skip auth in tests" switch inside the service worse than a test issuer at the edge?
- After removing someone from a workspace, how long can they still act, and what sets that time?
- Which auth tests would you run on every change, and which only when auth code changes?

## What this cannot tell you

- **The result depends on the tests as well as the levels.** A miss may mean the level cannot see the bug, or only that nobody wrote the test. Part 3 is where you separate the two.
- **The identity provider and edge are small stand-ins.** They are for learning, not for copying into a product. Real ones add configuration mistakes this lab cannot show.
- **Left out:** sign-up, password recovery, MFA, OAuth for third-party apps, API keys, key rotation, CSRF, TLS and rate limiting. Traffic here is plain HTTP on localhost.

PyJWT and `cryptography` are the only dependencies, because token cryptography should not be written by hand.

The natural next experiment swaps the stand-ins for real Ory services. It is in the [backlog](../../docs/backlog.md).
