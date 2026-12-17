# ClaimProof native producer to CounterProof consumer

Response to [CounterProof #64](https://github.com/hippoley/CounterProof/issues/64#issuecomment-7436862619). A local actual producer/consumer run with a disposable Git repository, not a hand-authored export or independent third-party adoption.

Producer: [ClaimProof 2c3be257950bdbc376dbcc838c9ffd48412774da](https://github.com/Cshearer210/claimproof/blob/2c3be257950bdbc376dbcc838c9ffd48412774da/src/claimproof/basis.py) (branch `readme/demo-and-test-counts`, not upstream main as checked on 2026-12-17). Producer blob `517215f265f340bd61d1e986908d7b6f1f60a027`. This result refers to that revision, not all ClaimProof versions. At the time of this check, upstream main was `91bb4070085174c71b311ca9846a986e2ef6ad17` and its basis module did not include this candidate/export interface.

Consumer: [CounterProof cb73d1d8858d4d6f40f8924a370b4784c20a1367](https://github.com/hippoley/CounterProof/blob/cb73d1d8858d4d6f40f8924a370b4784c20a1367/skill_factory/evolution/claimproof_basis_handoff.py), blob `aa61824170ce18c7ca4fcfb34ec9791e30d40b4f`. Pinned [schema](https://github.com/hippoley/CounterProof/blob/cb73d1d8858d4d6f40f8924a370b4784c20a1367/examples/interop/claimproof-basis-v0/claimproof.basis.v0.schema.json) blob `698afdd301787416f4f4609f20ec73b974528f4d`. Both consumer and schema blobs are unchanged at CounterProof main `135cc47a6c8e26ff8eb7bc9b1bba2f67b70d947c`.

Five genuine producer exports validate and are admitted as BOUND_INPUT; HOLDS, REOPENED, UNKNOWN and opaque identities remain producer-owned states, not independent evidence of claim truth.

**Bounded counterexample:** two differing untracked-file contents have the same discovered dirty candidate identity but different evidence fingerprints. This reproduces the maintainer's already stated concern; it is not presented as discovery of a previously unknown defect. Collision also observed with untracked-only changes. See [report](results/report.json), [first export](results/untracked-first.json), and [second export](results/untracked-second.json).

Suggested direction: agree a deterministic producer-side content-addressed identity including untracked content and relevant tracked-tree state; explicitly decide scope of ignored files, symlinks, binary content, submodules and read failures. Keep consumer opaque. Atomic record-time snapshot semantics are a separate question; no fix or SDK adapter implemented in this experiment. AI-assisted execution.

## Reproduce

Download the three exact pinned files as `basis.py`, `loader.py`, and `schema.json` into an isolated directory. Install jsonschema and use Git plus Python 3.12.

```sh
python probe.py /path/to/pinned-source /tmp/claimproof-export-check
```

The probe checks all three Git blob IDs and builds a temporary repository with synthetic bytes. Git commit ID and timestamps can vary between runs; compare the assertions and relationships, not the absolute generated identity.
