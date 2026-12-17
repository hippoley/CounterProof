# Informative consumer mapping

Pinned standard: [agentic-process-evidence at 64672e960855d6b98fc3ee301b3bfb091d5ae923](https://github.com/jfrog/agentic-process-evidence/blob/64672e960855d6b98fc3ee301b3bfb091d5ae923/spec/agentic-process-evidence.md), Git blob f93a12f971a43f0030018c3086a12b05f638270f.

| Layer | Native evidence | Boundary |
| --- | --- | --- |
| Process | JFrog process subject/digest, predicate.result and authenticated provenance | Describes process outcome; not adequate test oracle |
| Declaration | Dunstan original Statement, subject gitCommit, predicate verdict and per-claim records | Checks reported fields against observed records; not correctness of work |
| Claim | CounterProof source, BASE/HEAD, test evidence, scope, oracle alignment/applicability | A narrowly witnessed implementation property does not imply safety |

Join only on an explicitly matched repository and immutable candidate digest. Do not copy a verdict into another layer or use an unsigned record as a signed attestation. Consumer policy decides whether sufficient independent evidence exists. No generic JFrog result-to-CounterProof PROVEN mapping is defined. A real JFrog evidence document is required before this integration can be tested end to end.
