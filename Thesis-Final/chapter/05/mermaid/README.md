# Blueprint sources (superseded)

These Mermaid files are the original AA-architecture blueprints kept for provenance. They are **not** part of the build.

The authoritative sources are the Graphviz files beside them:

| Blueprint | Authoritative source | Rendered as |
|---|---|---|
| `centralized.mmd` | `../diagrams/centralized.dot` | `../figures/centralized.svg` |
| `centralized-sub-arch.mmd` | `../diagrams/centralized-sub-arch.dot` | `../figures/centralized-sub-arch.svg` |
| `centralized-lifecycle.mmd` | `../diagrams/centralized-chunk-lifecycle.dot` | `../figures/centralized-chunk-lifecycle.svg` |
| `centralized-inter-node-comm.mmd` | `../diagrams/inter-node-comm-centralized.dot` | `../figures/inter-node-comm-centralized.svg` |
| `centralized-global-assembly.mmd` | `../diagrams/centralized-global-assembly.dot` | `../figures/centralized-global-assembly.svg` |
| `decentralized.mmd` | `../diagrams/decentralized.dot` | `../figures/decentralized.svg` |
| `decentralized-sub-arch.mmd` | `../diagrams/decentralized-sub-arch.dot` | `../figures/decentralized-sub-arch.svg` |
| `decentralized-lifecycle.mmd` | `../diagrams/decentralized-chunk-lifecycle.dot` | `../figures/decentralized-chunk-lifecycle.svg` |
| `decentralized-inter-node-comm.mmd` | `../diagrams/inter-node-comm-decentralized.dot` | `../figures/inter-node-comm-decentralized.svg` |
| `decentralized-global-assembly.mmd` | `../diagrams/decentralized-global-assembly.dot` | `../figures/decentralized-global-assembly.svg` |

Rebuild the figures with:

```bash
python3 Thesis-Final/scripts/build_diagrams.py
```

Any numeric note still inside a `.mmd` file (batch sizes, exchange volumes, blocked-time shares) is a pre-campaign estimate. Do not quote it: the measured values are in Chapters 5 and 6, and the tables in Chapter 6 are generated from `data/`.
