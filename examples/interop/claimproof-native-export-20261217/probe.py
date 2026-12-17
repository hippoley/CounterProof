"""Actual pinned producer/consumer: no hand-authored export."""
import importlib.util,sys,pathlib,tempfile,subprocess,json,hashlib
from jsonschema import validate
def module(name, path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec);sys.modules[name]=obj;spec.loader.exec_module(obj);return obj
src=pathlib.Path(sys.argv[1]).resolve()
out=pathlib.Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
def blob(path):
    b=path.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
pins={'basis.py':'517215f265f340bd61d1e986908d7b6f1f60a027','loader.py':'aa61824170ce18c7ca4fcfb34ec9791e30d40b4f','schema.json':'698afdd301787416f4f4609f20ec73b974528f4d'}
for path,expected in pins.items():assert blob(src/path)==expected
cp=module('claimproof_basis',src/'basis.py');consumer=module('counterproof_loader',src/'loader.py')
schema=json.loads((src/'schema.json').read_text())
rows=[]
with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp)/'work';root.mkdir()
    def git(*args): return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.PIPE,text=True).strip()
    git('init','-q');git('config','user.name','Fixture');git('config','user.email','fixture@example.invalid');git('remote','add','origin','https://github.com/example/synthetic-candidate.git')
    (root/'tracked.txt').write_text('base\n');git('add','.');git('commit','-qm','baseline')
    clean=cp.Candidate.discover(root)
    def export(case, candidate, basis, cid, expected):
        data=basis.export(cid);validate(data,schema)
        path=out/(case+'.json');path.write_text(json.dumps(data,indent=2)+'\n')
        admitted=consumer.load_claimproof_native_export(path)
        assert admitted['candidate']==candidate.as_dict()
        assert admitted['claim']['state']==expected
        assert admitted['admission']=='BOUND_INPUT'
        rows.append({'case':case,'identity':data['candidate']['identity'],'kind':data['candidate']['identity_kind'],'state':data['claim']['state'],'schema_valid':True,'admission':admitted['admission']})
    basis=cp.ClaimBasis(root=root,candidate=clean);basis.record('tracked unchanged',['tracked.txt'],claim_id='clean')
    export('clean',clean,basis,'clean','HOLDS')
    (root/'tracked.txt').write_text('edited\n')
    dirty=cp.Candidate.discover(root);assert clean.identity!=dirty.identity
    export('prior-candidate-reopened',clean,basis,'clean','REOPENED')
    basis2=cp.ClaimBasis(root=root,candidate=dirty);basis2.record('test output measured',[cp.Evidence.value('test-result','passed')],claim_id='unknown')
    export('unknown',dirty,basis2,'unknown','UNKNOWN')
    (root/'untracked.txt').write_text('first\n')
    u1=cp.Candidate.discover(root)
    b1=cp.ClaimBasis(root=root,candidate=u1);b1.record('untracked measured',['untracked.txt'],claim_id='one')
    export('untracked-first',u1,b1,'one','HOLDS')
    (root/'untracked.txt').write_text('second\n')
    u2=cp.Candidate.discover(root)
    b2=cp.ClaimBasis(root=root,candidate=u2);b2.record('untracked measured',['untracked.txt'],claim_id='two')
    export('untracked-second',u2,b2,'two','HOLDS')
    first=json.loads((out/'untracked-first.json').read_text());second=json.loads((out/'untracked-second.json').read_text())
    finding={'same_candidate':u1.identity==u2.identity,'different_evidence':first['evidence'][0]['digest']!=second['evidence'][0]['digest'],'tracked_diff_unchanged':True,'interpretation':'Same candidate identity can name two different untracked file contents; consumer correctly preserves opaque producer identity, cannot repair producer binding.'}
    assert finding['same_candidate'] and finding['different_evidence']
    git('restore','tracked.txt');only1=cp.Candidate.discover(root);(root/'untracked.txt').write_text('third\n');only2=cp.Candidate.discover(root)
    finding['untracked_only_collision']=only1.identity==only2.identity
    assert finding['untracked_only_collision']
report={'pins':pins,'rows':rows,'finding':finding}
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
