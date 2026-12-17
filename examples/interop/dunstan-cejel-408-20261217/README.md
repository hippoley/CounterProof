# Dunstan × CounterProof — real public PR boundary probe

Reproduction date: 2026-12-17. Follows [CounterProof #131](https://github.com/hippoley/CounterProof/issues/131#issuecomment-7209205262), specifically the suggested pinned-PR composition test. Uses the maintainer's public case, not a made-up declaration or assertion of a defect. AI-assisted execution.

## Observed result

- Two native unsigned Dunstan records from [BargLabs/dunstan@554fba86](https://github.com/BargLabs/dunstan/tree/554fba86ade8a2a265479e8e56a892a65c01d165/cases), against the same [cejel PR #408](https://github.com/BargLabs/cejel/pull/408), independently recompute byte-for-byte with the published npm package 0.1.27 and exact checker digest.
- Both native declarations PASS; the records cover scope/head/merge date or closing references, not submitted test execution. Current GitHub PR metadata and changed file list also agree with the pinned head and two modified files. No new online Dunstan rerun; original records are unsigned.
- The PR is a real fix: at the pinned BASE the structured YAML oracle counts three direct release_tag interpolations in run strings; at HEAD zero remain and the three step env bindings match. The exact **extracted** HEAD validation helper fails BASE, passes HEAD and rejects three independently reintroduced sites. The independent YAML oracle sees one inline site in each synthetic mutation. No workflow shell script was executed.
- CounterProof's actual pinned claim-matrix implementation distinguishes the declaration-only full-validator claim (**UNPROVEN**), the narrow static implementation claim with BASE/HEAD + independent YAML oracle (**PROVEN**, narrowly), and the broad real-runtime safety claim (**WITNESSED (scope insufficient)**). The positive narrow result does not imply live safety. The negative controls are synthetic, not the actual PR or evidence that the maintainer's fix failed.

[Raw outcomes](results.json) • [Runnable probe](probe.py)

## Reproduce

Obtain these six byte-exact files under a private input directory. The script verifies their Git blob IDs before use. It also checks the npm tarball SHA-512 and CLI SHA-256 against the native record.

| Local name | Fixed source |
| --- | --- |
| scope-record.json | [native scope record](https://github.com/BargLabs/dunstan/blob/554fba86ade8a2a265479e8e56a892a65c01d165/cases/cejel-408-scope/record.json) |
| closes-record.json | [native closes record](https://github.com/BargLabs/dunstan/blob/554fba86ade8a2a265479e8e56a892a65c01d165/cases/cejel-408-closes/record.json) |
| base.yml | [cejel BASE workflow](https://github.com/BargLabs/cejel/blob/94ebeb1707c504c071af3b7381dd0caa3bbdf3ee/.github/workflows/verify-published-windows-binary.yml) |
| head.yml | [cejel HEAD workflow](https://github.com/BargLabs/cejel/blob/35d6201d00cf926f9af10df61bfec05b6624ee12/.github/workflows/verify-published-windows-binary.yml) |
| validator.mjs | [cejel HEAD validator](https://github.com/BargLabs/cejel/blob/35d6201d00cf926f9af10df61bfec05b6624ee12/scripts/validate-distribution-metadata.mjs) |
| claim_matrix.py | [CounterProof matrix](https://github.com/hippoley/CounterProof/blob/135cc47a6c8e26ff8eb7bc9b1bba2f67b70d947c/skill_factory/evolution/claim_matrix.py) |

Node.js 24, Python 3.12, pydantic 2.13.4 and PyYAML 6.0.3 were used. The npm package is pinned and downloaded with lifecycle scripts disabled:

```sh
cd /path/to/inputs
npm pack dunstan@0.1.27 --ignore-scripts
cd /path/to/probe
python probe.py /path/to/inputs /tmp/result.json
```

No credentials, actual transfer, runtime CI invocation or external write is needed. Do not run with Python -O (assertions are experimental checks). The result is local, not a Dunstan or JFrog integration acceptance or proof of independent adoption of CounterProof. Third-party source/package files are not redistributed here.
