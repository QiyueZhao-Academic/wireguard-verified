# ProVerif and Tamarin on one protocol

The handshake is transcribed once. Every ProVerif query file includes the
shared core in `models/proverif/lib/wireguard_core.pvl`; the Tamarin theory is
written term for term against it. Differences in outcome are therefore
attributable to the tools.

## Where the transcriptions could not be made identical

**Diffie-Hellman.** ProVerif needs the two-symbol `pk`/`dh` encoding to bound
term depth (see `model-notes.md`). Tamarin uses its built-in DH theory. The
equational theories agree; what differs is what the attacker can syntactically
construct, and only one tool needs the restriction.

**Compromise.** ProVerif uses phases, which impose a global ordering — exactly
what harvest-now-decrypt-later needs, and why the post-quantum experiment lives
on the ProVerif side. For KCI, ProVerif simply hands the responder's scalar
(and the psk) to the attacker from the start (`25a`, `25b`). Tamarin uses
action facts, letting a lemma quantify over the relative order of individual
compromise and session events; its KCI lemmas allow the compromise at any
point.

**Per-peer TAI64N timestamp anti-replay.** Both models enforce per-peer
exact-replay rejection of the decrypted `tai64n` timestamp (via an event
uniqueness restriction on `ResponderAcceptTs` in ProVerif and
`Timestamp_Unique` in Tamarin), which establishes first-message injective
agreement at the responder commitment point (`P5d` and `S5b`). Tamarin
additionally *assumes* strict temporal monotonicity between honest initiations
(restriction `Timestamp_Monotonic`), which ProVerif's fresh-name abstraction
cannot order. That assumption is not a verified result. See `model-notes.md`
for the full modelling assumptions.

## Resource profile

Measured on a single core under a 300 s wall-clock budget per query, and a
2.8 GB address-space cap where the platform enforces one (Linux; macOS does
not honour RLIMIT_AS). Budgets are applied by `scripts/runner.py`.

| Query | ProVerif | Tamarin |
|---|---|---|
| Session-key secrecy | proved | verified (7 steps) |
| Forward secrecy | proved | verified (7 steps) |
| Post-quantum forward secrecy | proved | not attempted (phases) |
| Agreement, initiator → responder | proved | verified (18 steps) |
| Injective agreement / replay (completion) | proved | not attempted |
| Injective agreement / replay (commitment, msg 1) | proved | verified (30 steps) |
| Timestamp monotonicity (out-of-order replay) | not modelled | assumed (restriction), not verified |
| Agreement, responder → initiator (`P5a`) | proved (via `nounif` hints; previously non-terminating) | not attempted |
| KCI, commitment level (`P6a` / `S6a`) | attack found (honest initiator, unbounded sessions) | falsified (20 steps) |
| KCI, completion level (`P6b` / `S6b`) | proved (honest initiator, psk revealed, unbounded sessions) | verified (17 steps) |

Wall-clock cost is deliberately absent from this table. It is machine-specific
and it changes on every run, so writing it down here is how a document starts
disagreeing with the results it describes — which is exactly what happened to
an earlier revision of the report. The measured cost of the run currently in
`results/` is generated into [`generated/cost.md`](generated/cost.md) by
`make tables`.

In the earlier release ProVerif proved what it could prove quickly and then
failed completely on P5a, P6a and P6b, exhausting its budget rather than
converging late. All three are now decided: both provers reach the same
verdict on every property they share. ProVerif still pays more for the KCI
pair (about two minutes each against seconds for Tamarin).

## Why the KCI queries used to diverge in ProVerif, and what else was wrong

Releasing the responder's static scalar lets the attacker compute every
responder-side Diffie-Hellman term. With `new er` drawn *after* the
responder's input, ProVerif represents each ephemeral as a function of the
whole received message, including the `mac1` and AEAD terms, and saturation
ran out of memory. Drawing `new er` (and the anti-replay tag `rid`) *before*
the input is semantically equivalent under `!Responder`, because the attacker
cannot know `er` before it is used, and it lets ProVerif decide both KCI
levels in about two minutes each, now with unbounded sessions.

Once the queries terminated, a second problem became visible. The responder
accepts any initiator key, and the original KCI queries did not say *which*
initiator was impersonated, so the attacker could satisfy them by initiating
as itself, even with nothing compromised. The original P6b also kept the psk
secret, so it did not test `se`. Both files now restrict the premise to the
honest initiator and reveal the psk as well as the responder scalar. With that,
ProVerif's verdicts agree with Tamarin's S6a and S6b for the same reason
(see `model-notes.md`, "Checks behind these statements").

Tamarin is not sensitive in the same way: constraint solving reasons backwards
from the property rather than saturating forwards from the rules, so a large
attacker-derivable term set does not have to be enumerated.

## A practical rule, as this project found it

Reach for **ProVerif** when the property is secrecy or a correspondence over
honest parties, when many variants of one model must be run, or when a global
staging of attacker capability is the natural formulation. Fully automatic and
fast in that regime.

Reach for **Tamarin** when a long-term secret is compromised as part of the
scenario rather than after it, when the property depends on the ordering of
specific events, or when explicit mutable state is needed.

The KCI pair is all three at once. Tamarin decided both levels in seconds
with the first formulation. ProVerif decided them only after a change to how
the responder's ephemeral is drawn, and took about two minutes each. A second
lesson from the same pair: a query that suddenly "finds an attack" should be
checked against a run with nothing compromised before it is reported. See
`generated/cost.md` for the current figures.

This is an observation from one protocol, not a general claim about the tools.
It is recorded because comparisons of this kind are rarely published with the
failures included, and the failures are the informative part.
