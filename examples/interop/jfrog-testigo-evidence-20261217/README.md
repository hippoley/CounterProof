# JFrog APE × Testigo: signed session / unsigned process boundary

2026-12-17 — bounded interoperability research, not a production admission controller.

This follows the [Dunstan/CounterProof claim-boundary experiment](https://github.com/hippoley/CounterProof/commit/9e05d057ee42dea845b6ea093e0a56c9a7331f7b). It uses a published external evidence packet rather than inventing a process log. The upstream [Testigo integration README](https://github.com/jfrog/agentic-process-evidence/blob/64672e960855d6b98fc3ee301b3bfb091d5ae923/integrations/testigo/README.md) describes the packet as a redacted read-only production deploy-verification session. Both outer in-toto statements are deliberately unsigned examples. This experiment does not access that production deployment.

## Reproduce

Requires Python 3 (without -O), Node.js, and access to the pinned public sources. Obtain the four files under the local names below (for example via GitHub's raw download). The probe verifies the exact Git blob IDs before running. No files from that session are redistributed here.

| Local filename | Pinned upstream file |
|---|---|
| packet.json | [testigo-session-log.proofpack.json](https://github.com/jfrog/agentic-process-evidence/blob/64672e960855d6b98fc3ee301b3bfb091d5ae923/integrations/testigo/objects_examples/testigo-session-log.proofpack.json) |
| as-subject.json | [process-evidence.packet-as-subject.json](https://github.com/jfrog/agentic-process-evidence/blob/64672e960855d6b98fc3ee301b3bfb091d5ae923/integrations/testigo/objects_examples/process-evidence.packet-as-subject.json) |
| in-sessions.json | [process-evidence.packet-in-sessionsLogs.json](https://github.com/jfrog/agentic-process-evidence/blob/64672e960855d6b98fc3ee301b3bfb091d5ae923/integrations/testigo/objects_examples/process-evidence.packet-in-sessionsLogs.json) |
| verify.mjs | [Testigo reference verifier](https://github.com/cyl-castillo/testigo/blob/4726109a4493b91ba8f226d78c0777244ecfe73c/conformance/verify.mjs) |

```sh
python3 probe.py /path/to/four-files rerun.json
cmp results.json rerun.json
sha256sum -c SHA256SUMS
```

## Actual observations

The upstream verifier validates the same public signed packet in both APE examples: 12 events, five content hashes recomputed, seven redacted, zero stubs, no independent timestamp. Both references and descriptive summaries match. Three visible approval decisions say allow; all three approval requests and all three tool results are redacted. The signed turn summary reports no changed files. These facts cannot establish the exact request/decision/effect binding. The multi-session example also contains a second, unverified plain-log reference.

| Cases | Admission | Production decision |
|---|---|---|
| Two published representations of one packet | PASS_REFERENCE_AND_SUMMARY | UNRESOLVED |
| Eight local negative controls (reference digest; signer summary; redaction count; approval count; turn diff; session time; base commit; bad inner signature with recomputed outer digest) | FAIL | FAIL |
| One local simulated signer-allowlist control | PASS_REFERENCE_AND_SUMMARY | UNRESOLVED |

All 11 assertions passed locally. These are two representations of one packet, not two independent deployments. All controls are ours, not vulnerabilities reported by the upstream maintainers. The allowlist is explicitly simulated; validating a signature against the embedded key is not an external trust policy.

## Remaining gap

A production consumer needs an authenticated outer process statement; a separately configured acceptable signer/trust anchor; complete or privacy-preserving exact approval binding; and evidence appropriate to the claimed effect. A timestamp or a valid digest by itself does not fill these gaps. A real customer could define a weaker policy limited to log-integrity admission, but must not relabel that as execution or physical completion.

The probe is specific to these pinned objects and expected shapes, is not hardened for arbitrary hostile JSON or full APE schema validation, and has no authority over upstream CI or deployment. It deliberately has no production PASS branch. This is local verification, not use of CounterProof by JFrog or Testigo and not proof that a production release was gated.
