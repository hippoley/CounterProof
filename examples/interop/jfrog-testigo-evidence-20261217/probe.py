"""Bounded JFrog APE + Testigo evidence admission probe; not a production gate."""
from pathlib import Path
import argparse, base64, copy, hashlib, json, subprocess, tempfile

PINS = {
 "packet.json":"71995e94cf1e451955e5124f49d2cb1b84be5917",
 "as-subject.json":"b5a85b6f634b49f0a4433627ae633a6b4e311fff",
 "in-sessions.json":"bddb09daad268a1c895901d3f116ddcd1da26301",
 "verify.mjs":"f3030d7295fb20039e484627ee7f4245280d50b5",
}
PACKET_URI = "https://cyl-castillo.github.io/testigo/examples/fixy-deploy-verification.proofpack.json"
APE = "https://jfrog.com/evidence/agentic-process/v0.1"

def sha(b): return hashlib.sha256(b).hexdigest()

def check_pins(root):
    for name,git in PINS.items():
        b=(root/name).read_bytes()
        actual=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
        if actual!=git: raise ValueError(f"{name}: expected {git}, got {actual}")

def select(doc, mode):
    p=doc["predicate"]; widget=p["custom"]["testigo"]
    if mode=="packet-subject":
        refs=doc["subject"]
        candidates=[r for r in refs if r.get("uri")==PACKET_URI]
        return candidates, widget
    refs=p.get("sessionsLogs",[])
    candidates=[r for r in refs if r.get("uri")==PACKET_URI]
    # Select the exact custom record by packet digest; missing matches fail closed.
    if len(candidates)!=1: return candidates, None
    matching=[m for m in widget.get("sessionsLogs",[]) if m.get("digest",{}).get("sha256")==candidates[0].get("digest",{}).get("sha256")]
    return candidates, matching[0] if len(matching)==1 else None

def evaluate(doc, mode, packet, verifier, trusted_key_ids=frozenset()):
    """Local compatibility/claim-boundary experiment. No authenticated outer input."""
    r={"mode":mode,"outer_process_authentication":"UNRESOLVED_UNSIGNED_OUTER",
       "production_gate":"UNRESOLVED","exact_approval_binding":"UNRESOLVED",
       "external_effect":"UNRESOLVED"}
    def reject(reason): return {**r,"admission":"FAIL","reason":reason,"production_gate":"FAIL"}
    # In these pinned published examples the outer layer is plain unsigned JSON.
    if doc.get("_type")!="https://in-toto.io/Statement/v1" or doc.get("predicateType")!=APE:
        return reject("ape_type")
    try: refs,meta=select(doc,mode)
    except (KeyError,TypeError,AttributeError): return reject("reference_shape")
    if len(refs)!=1: return reject("packet_reference_not_unique")
    digest=sha(packet)
    if refs[0].get("digest",{}).get("sha256")!=digest: return reject("packet_reference_digest_mismatch")
    if meta is None: return reject("packet_summary_not_unique")
    r["packet_reference"]="PASS"
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"packet.json";p.write_bytes(packet)
        x=subprocess.run(["node",str(verifier),str(p)],capture_output=True,text=True,timeout=20)
    try: native=json.loads(x.stdout)
    except json.JSONDecodeError: return reject("native_verifier_execution_error")
    if x.returncode!=0 or native.get("valid") is not True:
        return reject("native_packet_rejected:"+str(native.get("firstFailure")))
    r["native_verifier"]=native
    pkt=json.loads(packet);st=json.loads(base64.b64decode(pkt["envelope"]["payload"],validate=True));p=st["predicate"]
    lines=[(json.loads(e["line"]),e["redacted"]) for e in p["events"] if "line" in e]
    visible=[l for l,redacted in lines if not redacted]
    approvals=[l for l in visible if l["kind"]=="approval_decision"]
    starts=[(l,hidden) for l,hidden in lines if l["kind"]=="approval_request"]
    results=[(l,hidden) for l,hidden in lines if l["kind"]=="tool_result"]
    turn_ends=[l["payload"] for l in visible if l["kind"]=="turn_end"]
    if len(turn_ends)!=1: return reject("turn_end_not_unique")
    turn=turn_ends[0]
    summary={"packetFormat":pkt["format"],"predicateType":st["predicateType"],
             "signerKeyId":native["keyId"],"segmentDigest":st["subject"][0]["digest"]["sha256"],
             "redactedEntries":native["counts"]["redacted"],"humanApprovalDecisions":len(approvals)}
    for k,v in summary.items():
        if meta.get(k)!=v: return reject("packet_summary_mismatch:"+k)
    if "stubs" in meta and meta["stubs"]!=native["counts"]["stubs"]:return reject("packet_summary_mismatch:stubs")
    if "ledgerHead" in meta and meta["ledgerHead"]!=p["ledgerHead"]:return reject("packet_summary_mismatch:ledgerHead")
    if not isinstance(meta.get("turnDiff"),dict):return reject("turn_diff_missing")
    for k,v in meta["turnDiff"].items():
        if k not in ("preSha","postSha","filesChanged") or turn.get(k)!=v:return reject("packet_summary_mismatch:turnDiff."+k)
    if "filesChanged" not in meta["turnDiff"]:return reject("turn_diff_files_missing")
    if mode=="packet-subject":
        # APE is a single session statement: compare exact signed context dates.
        outer=doc["predicate"]
        if (outer.get("startTimestamp"),outer.get("endTimestamp"))!=(p.get("startTimestamp"),p.get("endTimestamp")):return reject("packet_context_timestamp_mismatch")
        baseline=outer.get("custom",{}).get("baseCommit",{}).get("digest",{}).get("gitCommit")
        snapshots=[l["payload"].get("commitSha") for l in visible if l["kind"]=="snapshot"]
        if baseline is not None and baseline not in snapshots:return reject("packet_context_base_mismatch")
    r.update(admission="PASS_REFERENCE_AND_SUMMARY",summary_check="PASS",
        signer_trust="TRUSTED_BY_CALLER_POLICY" if native["keyId"] in trusted_key_ids else "UNRESOLVED_NO_OUT_OF_BAND_TRUST",
        declared_process_result=doc["predicate"]["result"],
        visible_approval_decisions=len(approvals),
        all_visible_decisions_allow=all(l["payload"].get("decision")=="allow" for l in approvals),
        redacted_approval_requests=sum(hidden for _,hidden in starts),
        redacted_tool_results=sum(hidden for _,hidden in results),
        reported_files_changed_count=len(turn["filesChanged"]),
        files_truncated=turn.get("filesTruncated"),
        process_session_coverage="ONE_PACKET_ONLY_OTHER_LOG_UNVERIFIED" if mode=="session-reference" else "ONE_PACKET_SUBJECT",
        boundary="Signature under embedded key and digest-linked descriptive summary do not prove signer authorization, complete process, tool effect, or oracle sufficiency.")
    return r

def mutations(asdoc, packet):
    def with_field(change):
        d=copy.deepcopy(asdoc);change(d);return d
    def summary(d):return d["predicate"]["custom"]["testigo"]
    yield "wrong-reference-digest",with_field(lambda d:d["subject"][0]["digest"].update(sha256="0"*64)),packet
    yield "wrong-summary-signer",with_field(lambda d:summary(d).update(signerKeyId="0"*64)),packet
    yield "wrong-summary-redaction",with_field(lambda d:summary(d).update(redactedEntries=0)),packet
    yield "wrong-summary-approvals",with_field(lambda d:summary(d).update(humanApprovalDecisions=99)),packet
    yield "wrong-summary-turn-diff",with_field(lambda d:summary(d)["turnDiff"].update(filesChanged=["synthetic.txt"])),packet
    yield "wrong-context-time",with_field(lambda d:d["predicate"].update(startTimestamp="2000-01-01T00:00:00Z")),packet
    yield "wrong-context-base",with_field(lambda d:d["predicate"]["custom"]["baseCommit"]["digest"].update(gitCommit="0"*40)),packet
    # Bytes and outer digest both changed, but no new genuine inner signature.
    pkt=json.loads(packet);sig=bytearray(base64.b64decode(pkt["envelope"]["signatures"][0]["sig"]));sig[0]^=1
    pkt["envelope"]["signatures"][0]["sig"]=base64.b64encode(sig).decode()
    bad=json.dumps(pkt).encode()
    yield "bad-inner-signature-new-outer-digest",with_field(lambda d:d["subject"][0]["digest"].update(sha256=sha(bad))),bad

def main():
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    root=a.source.resolve();check_pins(root)
    packet=(root/"packet.json").read_bytes();asdoc=json.loads((root/"as-subject.json").read_text());indoc=json.loads((root/"in-sessions.json").read_text())
    verifier=root/"verify.mjs"
    rows={"actual-packet-as-subject":evaluate(asdoc,"packet-subject",packet,verifier),
          "actual-packet-in-session-list":evaluate(indoc,"session-reference",packet,verifier)}
    for label,d,b in mutations(asdoc,packet):rows[label]=evaluate(d,"packet-subject",b,verifier)
    # Positive control: even with an explicit local signer allow-list, a signed
    # packet does not sign the enclosing APE or recover redacted action binding.
    key=rows["actual-packet-as-subject"]["native_verifier"]["keyId"]
    rows["synthetic-policy-allowlist-control"]=evaluate(asdoc,"packet-subject",packet,verifier,{key})
    expected_positive={"actual-packet-as-subject","actual-packet-in-session-list","synthetic-policy-allowlist-control"}
    for k,v in rows.items():
        assert v["admission"]==("PASS_REFERENCE_AND_SUMMARY" if k in expected_positive else "FAIL"),(k,v)
        assert v["production_gate"]==("UNRESOLVED" if k in expected_positive else "FAIL"),(k,v)
    assert all(rows[k]["redacted_approval_requests"]==3 and rows[k]["redacted_tool_results"]==3 for k in expected_positive)
    out={"pins":PINS,"scope":"public upstream fixtures + our local synthetic controls; unsigned APE outer; no production execution or external adoption","packet_sha256":sha(packet),"rows":rows}
    a.out.write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({k:{"admission":v["admission"],"production_gate":v["production_gate"],"reason":v.get("reason")} for k,v in rows.items()},indent=2))
if __name__=="__main__":main()
