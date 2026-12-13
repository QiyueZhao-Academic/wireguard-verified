# Modelling notes

A record of the decisions that shaped the models, including the ones that were
wrong first. These are kept because they are the part of a formal-methods
project that is hardest to reconstruct afterwards and most useful to a reader
attempting something similar.

## The Diffie-Hellman encoding, and why the obvious one does not work

The natural way to write X25519 in ProVerif is

```
fun exp(G, exponent): G.
equation forall x: exponent, y: exponent;
  exp(exp(gen, x), y) = exp(exp(gen, y), x).
```

This was the first formulation used here, and it does not terminate. The
equation normalises towers of depth two and no deeper, so an attacker
supplying `exp(exp(exp(gen,a),b),c)` as a peer's ephemeral generates terms the
rewriting system cannot reduce, and each such term generates more. On the
secrecy query, saturation reached roughly 1.2 × 10⁴ Horn clauses and exhausted
a 2.6 GB cap without producing a verdict. Each role *alone* verified in under
a second; only the combination diverged, which is what made the cause
non-obvious.

The formulation now in `lib/primitives.pvl` is

```
fun pk(exponent): G.
fun dh(G, exponent): key.
equation forall x: exponent, y: exponent; dh(pk(x), y) = dh(pk(y), x).
```

Two properties do the work. `pk` is the only constructor of type `G`, so every
group element the attacker can build is `g^t` for a term `t` it knows — which
is faithful for a prime-order group, where every X25519 output has that form.
And `dh` returns `key`, not `G`, so a Diffie-Hellman result cannot re-enter as
a group element. Term depth is bounded by construction. The same query is now
proved well inside the budget; the measured cost of the current run is
in [`generated/cost.md`](generated/cost.md).

The Tamarin model does not need this restriction and uses the built-in DH
theory directly, which normalises such terms natively. This is one of the two
places where the two transcriptions genuinely differ; see
`tool-comparison.md`.

## Flattening the transcript hash

Noise updates `h ← HASH(h ‖ field)` after every field. Here `h` after step *i*
is modelled as a distinct collision-resistant function `hT_i` of the whole
transcript prefix.

The justification is narrow and worth stating exactly. `h` is never
transmitted and is used only as AEAD associated data, so the sole property the
protocol requires of it is that it bind the transcript prefix injectively.
Both formulations bind the same data; the flat one keeps term depth constant
instead of growing it linearly in the number of fields.

What this costs: the model assumes the chain is collision-free as a whole
rather than deriving that from the compression function. A collision attack
on BLAKE2s would be invisible — as it would be to any symbolic model.
Recorded in `limitations.md`.

## Splitting KCI into two levels

The KCI queries were first written as a single question: with the responder's
static key compromised, can the attacker impersonate an honest initiator to
it? Writing it that way would have produced one verdict and hidden the actual
structure.

Reading the key schedule suggested the two levels would separate. Forging
message 1 needs `es = DH(e_i, S_r)` and `ss = DH(s_i, S_r)`, both computable
from the leaked responder scalar. Deriving the transport keys additionally
needs `se = DH(e_r, S_i)`, which needs a scalar the attacker does not have.
The prediction was made from the model source before either query was run, and
Tamarin confirmed it: `kci_responder_commit` falsified, `kci_responder_complete`
verified.

This is why the responder emits two distinct events rather than one. A model
with a single "session established" event would have answered a question
nobody asked.

## Queries that were restated, and one that was not

The KEM experiment originally asked for agreement between the initiator's and
responder's view of the established pre-shared key. That question is
ill-posed: a bare KEM encapsulation authenticates nobody, since anyone holding
the public encapsulation key can send a well-formed ciphertext. The query was
restated disjunctively — either the honest initiator produced the key, or the
attacker already knows it — and ProVerif returned `cannot be proved`.

It is reported as inconclusive (P12c) rather than weakened further until
something passed. The separating result for that experiment is secrecy, which
is decisive: proved with K-PK binding, refuted without it.

## Per-peer TAI64N timestamp modelling assumptions

WireGuard whitepaper §5.1 (*Silence is a Virtue*) requires the responder to
track the greatest decrypted 12-byte TAI64N timestamp received from each peer
and reject any initiation whose timestamp is less than or equal to that
watermark. Without this check, an unprivileged network attacker can replay one
honest Message 1 repeatedly to force the responder to commit fresh ephemeral
keys (`ResponderBegin` / `R_Done`) and disrupt the legitimate session.

Because the two provers handle mutable state and event ordering differently,
the timestamp check is encoded with slightly different assumptions in each
model:

- **Tamarin (`models/tamarin/40_wireguard_state.spthy`)**: `rule I_1` draws a
  fresh timestamp `~ts` and logs `I_SentTs(pkI, pkR, ~ts)`; `rule R_1` logs
  `R_AcceptTs($R, pkI, ts)`. Two trace restrictions enforce the per-peer
  check without introducing a mutable state fact (preserving the single-rule
  stateless responder structure):
  1. `Timestamp_Unique` forbids two distinct `R_1` executions for the same
     `($R, pkI)` from accepting the same `ts` (exact-replay rejection,
     covering both honest and attacker-forged timestamps).
  2. `Timestamp_Monotonic` encodes strict monotonicity via trace-time order:
     if `I_SentTs(pkI, pkR, ts1) @ t1` precedes `I_SentTs(pkI, pkR, ts2) @ t2`
     (`#t1 < #t2`), then accepting `ts2` forbids accepting the older `ts1`
     afterwards.
  This abstracts away clock skew, TAI64N wraparound, and numerical ordering
  between attacker-forged timestamps (under KCI where `sr` is already
  compromised, the attacker can pick an arbitrarily larger fresh timestamp
  anyway, so `kci_responder_commit` remains `falsified` as intended by §5.1).

- **ProVerif (`models/proverif/lib/wireguard_core.pvl`)**: ProVerif's
  Horn-clause engine has no mutable per-peer register and no native total
  order over fresh names (`new tai64n: bitstring`). Instead, after decrypting
  `tai64n`, `Responder` draws a fresh session tag `rid` and emits
  `ResponderAcceptTs(Sr, Si, tai64n, rid)`, constrained by a per-peer
  uniqueness restriction (`event(ResponderAcceptTs(sr, si, ts, r1)) &&
  event(ResponderAcceptTs(sr, si, ts, r2)) ==> r1 = r2`). This faithfully
  models per-peer exact-replay rejection across unbounded sessions without
  altering any query signature and suffices to prove first-message injective
  agreement at `ResponderBegin` (`24d_inj_begin.pv`), while leaving strict
  temporal monotonicity of out-of-order honest initiations to the Tamarin
  restriction `Timestamp_Monotonic`. That restriction is an assumption, not a
  result: a lemma restating it (`ts_monotonic_responder`, formerly S5c) was
  removed because Tamarin proved it in two steps only by quoting the
  restriction back, and it is falsified as soon as the restriction is deleted.
  By contrast, S5b and P5d are genuine: without `Timestamp_Unique` Tamarin
  finds a Message-1 replay against S5b.
- **Where `new er` is drawn, and how `P5a`/`P6a`/`P6b` were decided**:
  1. `new er` and `new rid` are drawn before `in(net, ...)` in `Responder`
     (mirroring `new ei` in `Initiator`). Under `!Responder` this is
     semantically the same process: the attacker cannot know `er` before it is
     used. It changes only how ProVerif represents the name. Drawn after the
     input, `er` becomes a function of the whole received message (including
     the `mac1` and AEAD terms), and the clause set grows accordingly. Measured
     with ProVerif 2.05 under the 2.8 GB cap: with `er` after the input, the
     original model needs about 50 s and 1.7 to 2.3 GB for P1/P5b/P5c; adding
     the `mac1` check on top makes P1, P5d, P6a and P6b exceed 2.8 GB. With
     `er` before the input, every ProVerif query stays under 150 MB and P1 to
     P5d take a few seconds each (the measured time and peak memory of every
     query are in `docs/generated/cost.md`). So the hoisting is what makes
     the `mac1` fix verifiable at all.
  2. `P5a` (`24a_aliveness.pv`) is decided by four `nounif` selection hints
     (`pk`, `dh`, `g2b`, `k2b`). Without them it does not finish (it exhausts
     300 s with the hoisting, and runs out of memory without it); with them it
     is proved in a second or two either way. `nounif`
     changes only the order in which ProVerif resolves clauses, never the
     attacker or the protocol, so a "true" obtained with it is a proof of the
     unmodified model.
  3. `P6a`/`P6b` (`25a`, `25b`) needed a further correction, not just speed.
     `Responder` accepts any initiator static key, so the original queries
     (`event(ResponderBegin(si, ...)) ==> event(InitiatorBegin(si, ...))`)
     fail as soon as the attacker initiates *as itself*: ProVerif finds that
     trace in 3 s even with **no compromise at all**. That is the "attack
     found" first reported for P6a, and it is not KCI. The original P6b also
     kept the psk secret, so its proof rested on the psk rather than on `se`.
     Both files now restrict the premise to the honest initiator
     (`HonestPeer(SA)`, as `24d_inj_begin.pv` does), leak the responder scalar
     **and** the psk (the report's Definition 5 and Tamarin's S6a/S6b allow
     both), and run unbounded initiator sessions. Results: P6a attack found
     (the trace impersonates SA using `ss = DH(SA, sr)`), P6b proved; about two
     minutes and 110 to 130 MB each. As a control, the same honest-initiator query
     with nothing leaked is proved in a few seconds.

### Checks behind these statements

Run with ProVerif 2.05, Tamarin 1.12.0 and Maude 3.2 (the versions in the
report). Each line changes one thing and records what happened.

| Change | Result | What it shows |
|---|---|---|
| Remove the ProVerif timestamp restriction | P5d becomes false (Message-1 replay trace, 3 s); P5c stays true | P5d really rests on the timestamp check |
| Remove `Timestamp_Unique` in Tamarin | S5b falsified (15 steps) | Same, on the Tamarin side |
| Remove `Timestamp_Monotonic` in Tamarin | the old S5c lemma is falsified | S5c only restated the assumption, so it was removed |
| Remove both `mac1` checks in ProVerif | no verdict changes | `mac1` is fidelity, not security (as issue #1 said) |
| Draw `er` after the input again | P1, P5d, P6a, P6b exceed the 2.8 GB cap | the hoisting is needed for the `mac1` fix |
| Remove the `nounif` hints from P5a | P5a exhausts 300 s again | the hints are needed |
| Reachability: honest responder and initiator complete; two different completed sessions with the same peers | all reachable | the `mac1` checks and the timestamp restriction do not make the model empty |

## A parsing trap worth knowing about

A ProVerif comment containing the text `witness*)` is closed by the `*)`
inside it. The parse error then surfaces several lines later as "illegal
character", pointing at a symptom far from the cause. `scripts/lint_models.py`
checks comment nesting for exactly this reason.
