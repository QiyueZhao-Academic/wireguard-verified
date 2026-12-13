# Limitations

Stated plainly because a reader who has to discover these for themselves will
reasonably wonder what else was not mentioned.

## The symbolic abstraction

Both models assume a Dolev-Yao attacker and perfect primitives. They say
nothing about side channels, implementation defects, or concrete security
parameters. A proof here means "no attack exists within this model", and the
model's boundaries are the ones listed below.

**Diffie-Hellman.** Every 32-byte value is treated as `g^t` for some `t`. This
excludes small-subgroup and invalid-curve behaviour and the all-zero output
check. It is faithful for a prime-order group and is the standard symbolic
abstraction, but it is an abstraction.

**The transcript hash.** Modelling `h` after step *i* as a flat
collision-resistant function of the prefix binds the same data as the iterated
formulation, but assumes the chain is collision-free as a whole rather than
deriving that from a compression function. A collision attack on BLAKE2s would
be invisible — as it would be to any symbolic model.

**The cookie mechanism.** `mac2` and the cookie reply are load-shedding
devices. A symbolic attacker has no notion of computational cost, so the
property they provide cannot be stated in this framework. It is argued in the
report rather than verified, and the argument is clearly marked as such.

## The resource budget is not identical on both platforms

Every query runs under a 300 s wall-clock budget and a 2.8 GB address-space
cap. The cap is enforced on Linux, through `RLIMIT_AS`. **It is not enforced on
macOS**: Darwin defines the limit and ignores it, so on Darwin the wall-clock
budget is the only bound that binds.

This matters when comparing a run against the shipped results. A query that
exhausts its budget does so for the same reason on both platforms. No query in
the current suite exhausts its budget; the two slowest (P6a and P6b, about two
minutes each) are the ones to watch on a slower machine. A query that failed on
memory would fail differently on the two platforms, and that would be a
property of the machine rather than of the protocol.

`make doctor` reports which of the two budgets is in force. `scripts/runner.py`
records the same fact in the header of every raw output file, so a result
carries its own provenance rather than depending on a reader remembering which
machine produced it.

## Undecided queries

An earlier release reported three ProVerif queries as non-terminating: P5a and
both KCI levels (P6a, P6b). All three are now decided (see
`model-notes.md`): P6a and P6b after `new er` was drawn before the responder's
input and the queries were restricted to the honest initiator, and P5a with
four `nounif` selection hints. `nounif` changes only the order in which
ProVerif resolves clauses, so a proof obtained with it is a proof of the
unmodified model.

**A non-terminating query is not a proof of absence.** Should one reappear on a
slower machine, it says the tool could not settle the question within the
budget and nothing whatever about the protocol.

One query is inconclusive (P12c) rather than restated until something passed.
ProVerif's over-approximation could not decide a disjunctive statement about
the responder's view of a KEM-derived pre-shared key.

## Bounded runs

None. An earlier revision bounded the ProVerif KCI queries (P6a, P6b) to one
initiator session to fit the memory budget; they now run with unbounded
sessions on both sides.

## Timestamps are modelled, not their order in ProVerif

The responder's TAI64N check is modelled as exact-replay rejection in both
provers. Strict monotonicity (an older timestamp is rejected after a newer one)
is a Tamarin *restriction*, that is an assumption about the responder, and is
not counted as a verified property. ProVerif does not model the order at all.

## Scope: verification, not measurement

This artifact verifies the handshake. It does not measure it.

The network laboratory in `lab/` — a multi-node network-namespace topology
with traffic capture and injected wide-area conditions — is provided as a
Linux companion and **was not exercised for this release**. Network namespaces
are a Linux kernel interface with no macOS equivalent, and the development
machine is an Apple Silicon laptop.

Consequently: **no latency, throughput, or packet-count measurement appears
anywhere in the report, and none should be inferred from it.** The
post-quantum analysis in Section VI depends on no measurement at all — it
follows arithmetically from the wire-format layout and published KEM parameter
sizes, which is precisely what makes it the most robust part of the work.

## Attribution and originality

WireGuard has been analysed before: symbolically by Donenfeld and Milner, and
in the computational model by Lipp, Blanchet and Bhargavan. This is an
independent reconstruction undertaken from the specification. **It claims no
new vulnerability.**

Where conclusions differ from prior work, the difference is a modelling
assumption rather than a finding. The assumptions are stated in
`model-notes.md` so that such differences can be traced rather than argued
about.
