# CounterProof — integration candidate (draft, not proposed upstream)

Project: [CounterProof](https://github.com/hippoley/CounterProof). Companion example: [Dunstan](https://github.com/BargLabs/dunstan). This is a documentation-first consumer-side integration candidate, organized in the shape defined by [JFrog #19](https://github.com/jfrog/agentic-process-evidence/pull/19). It neither changes the standard nor claims JFrog adoption.

## What it is good for

A process outcome and a correct completion declaration do not establish that the selected test is sufficient for a downstream property. Preserve process provenance, declaration verdict and claim/oracle verdict as different judgments. Useful for review and audit workflows; no assertion of regulatory certification or compliance.

## How to integrate

- Prerequisites: a real authenticated process-evidence statement, validated for the declared subject and policy; if used, a native Dunstan record independently checked for the same subject; an inspectable CounterProof claim matrix with exact tests, source and scope. The example does not supply fabricated provider identities, attestation signatures or JFrog process fields.
- Touched elements: consumer gate and reviewer decision only. No new agent tool, log format, predicate, required field, or result enum.
- Lifecycle: obtain genuine process record → verify authenticity/subject → verify the declaration record separately → evaluate the claim and independent oracle → apply local review policy. Missing or unrelated evidence cannot become a passing gate. The same git commit binds the artifacts but is not a proof of equivalence of their claims.
- Keep the native records unchanged. If a gate requires evidence of real safety, a narrow static test result is insufficient.

## Contents

- Gate/mapping.md: separation of responsibilities.
- Gate/examples/example_1.md: a real public PR composition experiment with no JFrog process statement asserted.

This draft is an output of the local CounterProof study. Not a JFrog-approved integration, not a CLA signature, not a runtime JFrog gate or an upstream PR.
