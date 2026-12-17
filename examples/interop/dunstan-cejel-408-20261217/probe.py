#!/usr/bin/env python3
"""Run pinned native declarations, then separate claim/oracle checks."""
from pathlib import Path
import argparse, base64, hashlib, importlib.util, json, re, subprocess, sys, tarfile
import yaml

PINS = {
    "scope-record.json":"651d91d8850e9ab1a7923cc9c31a2e4dc71a97db",
    "closes-record.json":"80d5d454682dec4c26467c1cac773ac7c1dd27ee",
    "base.yml":"36147e3bb1c1f2f34c4ac6893ab4bd491b62426c",
    "head.yml":"e0882246add0c50d0b39f1507f611f5764d7972b",
    "validator.mjs":"51aea9c98a3ffff3b952148545a37fa08dac6236",
    "claim_matrix.py":"0ab45b0ea03d716e598c36a854336786064e7c78",
}
CHECKER = "971a83479e2772d72ed834d28fb4dddc3b922e6895ad3f044446f5555e694e9a"
PACKAGE = "EPab6AAt1F0ZEOwydB84SZCs1XXYggjtMv2+pGSkvNbSHBMzws5TF4bD0Ue9j3yBvqxlMxUK4VpjZxn+axcBuQ=="
HEAD = "35d6201d00cf926f9af10df61bfec05b6624ee12"
BASE = "94ebeb1707c504c071af3b7381dd0caa3bbdf3ee"
PR = "https://github.com/BargLabs/cejel/pull/408"
ISSUE = "https://github.com/BargLabs/cejel/issues/407"
EXPR = re.compile(r"\$\{\{\s*(?:github\.event\.)?inputs\.release_tag\s*\}\}")

def pinned(root):
    for name, sha in PINS.items():
        b=(root/name).read_bytes()
        assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==sha,name
    pkg=root/"dunstan-0.1.27.tgz"
    assert base64.b64encode(hashlib.sha512(pkg.read_bytes()).digest()).decode()==PACKAGE
    with tarfile.open(pkg) as t:
        blob=t.extractfile("package/dist/dunstan.mjs").read()
    assert hashlib.sha256(blob).hexdigest()==CHECKER
    path=root/"verified-dunstan.mjs"
    path.write_bytes(blob)
    return path

def command(args, **kw):
    return subprocess.run(args,capture_output=True,text=True,timeout=30,**kw)

def inspect_workflow(data):
    root=yaml.safe_load(data)
    sites=[]
    for job, spec in root["jobs"].items():
        for i,step in enumerate(spec.get("steps",[])):
            run=step.get("run","")
            if not isinstance(run,str): continue
            inline=len(EXPR.findall(run))
            env=step.get("env",{}).get("RELEASE_TAG")
            if inline or "$RELEASE_TAG" in run:
                sites.append({"job":job,"step":i,"name":step.get("name"),"inline_count":inline,"step_env_binding":env=="${{ inputs.release_tag }}"})
    return {"sites":sites,"inline_count":sum(x["inline_count"] for x in sites)}

def load_matrix(root):
    spec=importlib.util.spec_from_file_location("pinned_claim_matrix",root/"claim_matrix.py")
    module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module

def main():
    p=argparse.ArgumentParser()
    p.add_argument("inputs",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args();root=a.inputs.resolve();dst=a.output
    checker=pinned(root)
    records=[]
    for name in ("scope-record.json","closes-record.json"):
        source=root/name
        d=json.loads(source.read_text()); pred=d["predicate"]
        assert pred["subject"]["repository"]=="BargLabs/cejel"
        assert pred["subject"]["headSha"]==HEAD and pred["subject"]["pullRequest"]==408
        assert pred["checker"]["digest"]["sha256"]==CHECKER
        run=command(["node",str(checker),"verify",str(source)])
        assert run.returncode==0,run.stderr
        assert pred["verdict"]=="pass"
        records.append({"file":name,"git_blob":PINS[name],"verdict":pred["verdict"],"claims":pred["claims"],"assurance":pred["assurance"],"verify_exit":run.returncode,"verify_stdout":run.stdout.strip(),"verify_stderr":run.stderr.strip()})
    # Execute only the exact pinned, pure validation helper, not the CI shell scripts.
    source=(root/"validator.mjs").read_text()
    start=source.index("const RELEASE_TAG_EXPRESSION = ")
    end=source.index("\nrequireReleaseTagViaEnv('release-binaries'",start)
    helper=source[start:end]
    node=helper+"\ntry { requireReleaseTagViaEnv('probe', require('fs').readFileSync(0,'utf8')); console.log('PASS'); } catch (e) { console.log('FAIL'); process.exitCode=1; }"
    base=(root/"base.yml").read_text();head=(root/"head.yml").read_text()
    cases={"base":base,"head":head}
    # Three individually reintroduced inline sites: synthetic controls, never deployed.
    matches=list(re.finditer(r'gh release download "\$RELEASE_TAG"|tag="\$RELEASE_TAG"',head))
    assert len(matches)==3
    for i,m in enumerate(matches):
        cases[f"synthetic-inline-site-{i+1}"]=head[:m.start()]+m.group().replace("$RELEASE_TAG", "${{ inputs.release_tag }}")+head[m.end():]
    outcomes={}
    for name,value in cases.items():
        r=command(["node","-e",node],input=value)
        assert r.returncode in (0,1),r.stderr
        independent=inspect_workflow(value)
        outcomes[name]={"extracted_helper":r.stdout.strip(),"structured_yaml_oracle":independent,"synthetic":name.startswith("synthetic")}
    assert outcomes["base"]["extracted_helper"]=="FAIL" and outcomes["base"]["structured_yaml_oracle"]["inline_count"]==3
    assert outcomes["head"]["extracted_helper"]=="PASS" and outcomes["head"]["structured_yaml_oracle"]["inline_count"]==0
    assert all(x["step_env_binding"] for x in outcomes["head"]["structured_yaml_oracle"]["sites"])
    assert all(x["extracted_helper"]=="FAIL" and x["structured_yaml_oracle"]["inline_count"]==1 for k,x in outcomes.items() if k.startswith("synthetic"))
    cm=load_matrix(root)
    manifest=cm.ClaimMatrixManifest(title="Dunstan declaration vs CounterProof claim: cejel#408",source_pr=PR,base_sha=BASE,head_sha=HEAD,claims=[
        cm.ClaimEvidence(id="declaration-alone",claim="The full published workflow validator passes at HEAD and rejects each regression",source_url=PR,submitted_test_evidence="UNPROVEN",oracle_alignment="UNVERIFIED",note="Native declaration PASS does not carry the asserted test evidence; full validator was not executed."),
        cm.ClaimEvidence(id="narrow-static-delta",claim="The three named shell-step sites remove direct release_tag interpolation and the extracted validator helper rejects each reintroduction",source_url=PR,tests=["pinned extracted requireReleaseTagViaEnv helper (not full validator)"],base_result="FAIL (3 inline sites)",head_result="PASS (0 inline sites)",submitted_test_evidence="WITNESSED",evidence_scope="IMPLEMENTATION",required_scope="IMPLEMENTATION",oracle_alignment="ALIGNED",oracle_probe="Independent structured YAML walk of run strings + exact HEAD step env binding; 3 one-site negative controls",oracle_source_url=ISSUE),
        cm.ClaimEvidence(id="runtime-safety",claim="Published release workflow is safe in actual Windows/Linux/npm runtime execution",source_url=PR,submitted_test_evidence="WITNESSED",tests=["pinned extracted requireReleaseTagViaEnv helper (not full validator)"],base_result="FAIL",head_result="PASS",evidence_scope="IMPLEMENTATION",required_scope="SAFETY",oracle_alignment="UNVERIFIED",note="No actual runner, shell execution or release artifacts verified.")
    ])
    matrix=cm.claim_matrix_to_dict(manifest)
    assert [r["overall_claim"] for r in matrix["claims"]]==["UNPROVEN","PROVEN","WITNESSED (scope insufficient)"]
    output={"method":"offline native record verification + bounded static probe; no upstream modification","pins":PINS,"checker_sha256":CHECKER,"native_records":records,"tests":outcomes,"counterproof":matrix,"limit":"Unsigned native records; no fresh Dunstan rerun, full validator execution, or runtime safety claim. Synthetic mutations are not the real PR."}
    dst.write_text(json.dumps(output,indent=2)+"\n")
    print(json.dumps({"native_verifications":len(records),"cases":{k:v["extracted_helper"] for k,v in outcomes.items()},"claim_verdicts":[r["overall_claim"] for r in matrix["claims"]]},indent=2))
if __name__=="__main__": main()
