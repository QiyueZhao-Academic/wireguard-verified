<h1 align="center">WireGuard-Verified</h1>

<p align="center">
  <b>Symbolic verification of the WireGuard handshake with ProVerif and Tamarin,<br>
  and the network-level cost of migrating it to post-quantum cryptography</b>
</p>

<p align="center">Qiyue Zhao</p>

<p align="center">
  <a href="Technical%20Report.pdf"><b>📄 Technical Report (Original Version)</b></a>
  &nbsp;·&nbsp;
  <a href="Technical%20Report%20%28Updated%20Version%29.pdf"><b>📄 Technical Report (Updated Version)</b></a>
  &nbsp;·&nbsp;
  <a href="RUNBOOK.md"><b>🛠️ User manual</b></a>
  &nbsp;·&nbsp;
  <a href="#results"><b>📊 Results</b></a>
</p>

<p align="center">
  <img alt="ProVerif 2.05" src="https://img.shields.io/badge/ProVerif-2.05-2f6f4e">
  <img alt="Tamarin 1.12.0" src="https://img.shields.io/badge/Tamarin-1.12.0-2f6f4e">
  <img alt="21 security properties" src="https://img.shields.io/badge/security%20properties-21-0969da">
  <img alt="Python 3.9+" src="https://img.shields.io/badge/Python-3.9%2B-3776ab">
  <a href="LICENSE"><img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-lightgrey"></a>
</p>

> **🇫🇷 Résumé —** Ce projet vérifie formellement la poignée de main de WireGuard (motif Noise IKpsk2) avec deux outils de vérification symbolique, ProVerif et Tamarin, appliqués à une transcription unique du protocole : tout écart entre leurs verdicts est ainsi imputable aux outils, et non à la modélisation. Sur 21 propriétés de sécurité, on obtient 16 preuves, 4 attaques et 1 résultat non concluant ; aucune requête ne dépasse le budget imparti. Trois résultats se dégagent : une expérience contrôlée montre que c’est la clé pré-partagée qui protège les clés de transport face à un adversaire doté d’un oracle de logarithme discret ; la résistance à l’usurpation d’identité après compromission de clé (KCI) se situe précisément entre le moment où le répondeur s’engage sur les clés et celui où il accepte du trafic ; enfin, une initiation ML-KEM-768 transmise dans la poignée de main occupe 1 300 octets, soit 68 octets de plus que la charge utile UDP garantie par le MTU minimal d’IPv6.

<p align="center">
  <img src="docs/figures/overview.svg" alt="Key results at a glance: pre-shared key control experiment, location of KCI resistance, ML-KEM-768 initiation size against the IPv6 minimum MTU, and verdict counts">
</p>

## Highlights

- **The pre-shared key, tested rather than assumed.** Two models differ in one line: against a discrete-logarithm oracle, transport keys stay secret when the PSK is secret (**proved**) and are recovered when it is public (**attack found**).
- **KCI resistance, located.** With the responder's static key (and the PSK) leaked, the responder commits keys to a session forged in the honest initiator's name (P6a/S6a, **attack found**) but never accepts traffic on it (P6b/S6b, **proved**). Both provers agree. The static–ephemeral value `se = DH(e_r, S_i)` makes the difference.
- **Post-quantum cost, followed into the network.** An in-band ML-KEM-768 initiation is **1300 B**, **68 B** more than the 1232 B UDP payload that every IPv6 path carries without fragmentation.
- **Two provers, one transcription.** ProVerif decides all 13 of its properties within the 300 s budget (the two KCI queries take the longest, about two minutes each) and Tamarin decides all 8 of its lemmas in seconds. Both provers agree on KCI at both levels. Exact timings for the run in `results/` are in [`docs/generated/cost.md`](docs/generated/cost.md).
- **Closer to the specification.** Both models now check `mac1` on both messages and model the responder's per-peer TAI64N timestamp check, so a replayed handshake initiation is rejected before the responder commits keys (P5d, S5b). These fixes, and the ProVerif changes that decided P5a, P6a and P6b, came from issue #1 and pull request #2; the KCI queries were then restricted to the honest initiator so that they test KCI and nothing else (see [`docs/model-notes.md`](docs/model-notes.md)).

## How it works

<p align="center">
  <img src="docs/figures/workflow.svg" alt="Workflow: the WireGuard specification is transcribed once and verified by ProVerif (13 properties) and Tamarin (8 lemmas) into 21 verdicts; separately, wire-format sizes with ML-KEM values are compared against the IPv6 minimum MTU">
</p>

1. **One transcription.** The handshake is written once as a ProVerif library that every query includes; the Tamarin theory mirrors it term for term, so differences between verdicts come from the tools.
2. **An explicit adversary.** Compromise is never built in. ProVerif phases model compromise *after* a session (forward and post-quantum secrecy); KCI at two levels is checked in both provers, with Tamarin action facts allowing the compromise at any point.
3. **Arithmetic, not measurement.** Post-quantum message sizes follow from the field-by-field wire layout ([`tools/wire.py`](tools/wire.py)) and the ML-KEM parameter sizes of FIPS 203 ([`tools/pqcost.py`](tools/pqcost.py)).

## Results

<p align="center">
  <img src="results/figures/cost.svg" alt="Wall-clock time and outcome of all 21 properties for ProVerif and Tamarin, generated from results/results.json">
</p>

| | ProVerif 2.05 | Tamarin 1.12.0 |
|---|:---:|:---:|
| Properties | 13 | 8 |
| Proved | 9 | 7 |
| Attack found | 3 | 1 |
| Inconclusive | 1 | 0 |
| Non-terminating (300 s budget) | 0 | 0 |
| Time to a verdict | see [`cost.md`](docs/generated/cost.md) | see [`cost.md`](docs/generated/cost.md) |

| Key exchange in the initiation | Initiation size | Against the 1232 B IPv6 guarantee |
|---|---:|---|
| X25519 (current) | 148 B | ✅ fits |
| ML-KEM-512 | 916 B | ✅ fits |
| ML-KEM-768 | **1300 B** | ❌ **exceeds by 68 B** |
| ML-KEM-1024 | 1684 B | ❌ exceeds by 452 B |

Attack traces for P4c, P6a and S6a are in [`results/traces/`](results/traces/).

<details>
<summary><b>Full result matrix (21 properties), generated from <code>results/results.json</code></b></summary>

<!-- BEGIN GENERATED RESULTS -->
| ID | Property | Tool | Outcome |
|---|---|---|---|
| P1 | Session-key secrecy | ProVerif | proved |
| P3 | Forward secrecy | ProVerif | proved |
| P4 | Post-quantum forward secrecy (psk) | ProVerif | proved |
| P4c | same, psk absent (control) | ProVerif | attack found |
| P5a | Agreement, responder to initiator | ProVerif | proved |
| P5b | Agreement, initiator to responder | ProVerif | proved |
| P5c | Injective agreement / replay (P9) | ProVerif | proved |
| P5d | Injective agreement at commitment (msg 1) | ProVerif | proved |
| P6a | KCI, commitment level | ProVerif | attack found |
| P6b | KCI, completion level | ProVerif | proved |
| P12a | KEM-derived psk secrecy, K-PK binding | ProVerif | proved |
| P12b | same, binding absent (control) | ProVerif | attack found |
| P12c | KEM-derived psk, responder-view soundness | ProVerif | inconclusive |
| S0 | Model admits an honest run | Tamarin | proved |
| S0b | Model admits two consecutive honest runs | Tamarin | proved |
| S1 | Session-key secrecy | Tamarin | proved |
| S3 | Forward secrecy | Tamarin | proved |
| S5 | Agreement, no compromise | Tamarin | proved |
| S5b | Injective agreement at commitment (msg 1) | Tamarin | proved |
| S6a | KCI, commitment level | Tamarin | attack found |
| S6b | KCI, completion level | Tamarin | proved |
<!-- END GENERATED RESULTS -->

</details>

## Repository layout

```text
wireguard-verified/
├── Technical Report.pdf                    technical report, original version (LNCS format, 17 pages)
├── Technical Report (Updated Version).pdf  technical report, updated version (LNCS format, 19 pages)
├── run.sh                                  one command: install, verify, figures, tables
├── Makefile                                individual steps (make help)
├── expectations.yaml                       expected verdict for each of the 21 properties
├── models/
│   ├── proverif/                           ProVerif queries and the shared handshake library (lib/)
│   │   └── pq/                             KEM-derived pre-shared key models
│   └── tamarin/                            Tamarin theory (8 lemmas)
├── results/
│   ├── results.json                        machine-readable verdicts
│   ├── environment.json                    machine and tool versions of the run
│   ├── raw/                                verbatim prover output
│   ├── traces/                             attack traces
│   └── figures/                            SVG figures generated from results.json
├── docs/
│   ├── figures/                            figures used in this README
│   ├── generated/                          result tables generated from results.json
│   └── *.md                                wire-to-model table, post-quantum cost, tool comparison
├── scripts/, tools/                        runner, result collection, checks, generators
├── lab/                                    Linux network-namespace lab (not exercised in this release)
├── RUNBOOK.md                              user manual
└── LICENSE
```

## Requirements

| Component | Version used | Notes |
|---|---|---|
| OS | macOS 26 on Apple M1 (8 GB) · Linux x86-64 / arm64 | a single core is enough |
| Python | 3.12 (3.9+ supported) | standard library only |
| ProVerif | 2.05 | installed by `run.sh` (opam) |
| Tamarin | 1.12.0, with Maude 3.2+ | installed by `run.sh` (Homebrew) |

## Quick start

```sh
git clone https://github.com/QiyueZhao-Academic/wireguard-verified.git
cd wireguard-verified
bash run.sh
```

`bash run.sh` installs whichever tool is missing, verifies all 21 properties against `expectations.yaml`, regenerates the figures and tables, and prints a summary, in roughly five to eight minutes on an M1. The options `--check`, `--install` and `--run` perform a single stage.

**User manual:** manual installation, every `make` target and troubleshooting are covered in **[RUNBOOK.md](RUNBOOK.md)**.

## Citation

```bibtex
@misc{zhao2026wireguard,
  author       = {Qiyue Zhao},
  title        = {Symbolic Verification of the {WireGuard} Handshake and Its Post-Quantum Migration Cost},
  howpublished = {Technical report},
  year         = {2026},
  url          = {https://github.com/QiyueZhao-Academic/wireguard-verified}
}
```

## Acknowledgements

We thank [fengchen555](https://github.com/fengchen555) for reporting the missing `mac1` and timestamp checks and for contributing the corresponding model changes in [pull request #2](https://github.com/QiyueZhao-Academic/wireguard-verified/pull/2). The updated version of the technical report includes these changes.

## Licence

Released under the MIT licence; see [LICENSE](LICENSE).
