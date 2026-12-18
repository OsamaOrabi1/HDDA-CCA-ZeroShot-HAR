"""Build the Moodle code ZIP from audited evidence and the frozen follow-up inputs."""
from pathlib import Path
import hashlib,tarfile,zipfile,sys,json
root=Path(__file__).resolve().parents[1]
files={}
def add(name,data=None):
    k=Path(name).as_posix()
    if data is None:data=(root/k).read_bytes()
    if k in files:assert files[k]==data,k
    files[k]=data
def sha(data):return hashlib.sha256(data).hexdigest()
course=root/'reports/course'
for f in ['reproduce.py','README.md']:add(f,(course/f).read_bytes())
for name in ['main.tex','appendix.tex','references.bib','neurips_2025.sty']:add('reports/course/'+name)
add('requirements.txt',b'numpy==1.26.4\nscipy==1.17.1\nscikit-learn==1.7.1\nmatplotlib==3.10.5\nthreadpoolctl==3.6.0\n')
for f in ['scripts/prepare.py','scripts/run_study.py','scripts/audit_results.py','scripts/build_submission_tables.py','scripts/check_course.py','scripts/plot_defense_results.py','scripts/build_course_tables.py','data/vectors/mpnet_text.json','data/features/manifest.json','data/features/windows.csv','reports/submission/null_analysis_cache.json','reports/submission/null_analysis_cache.npz']:
    add(f)
for f in (root/'tests').glob('test*.py'):add(f.relative_to(root))
with tarfile.open(root/'artifacts/defense_inputs_20261217_4d83e5b2.tar.gz') as z:
    hashes=[]
    for h in z.getmembers():
        if h.name.startswith(('configs/','data/','src/')) or h.name=='scripts/run_defense.py':
            data=z.extractfile(h).read()
            add(h.name,data)
            hashes.append(sha(data)+'  '+h.name)
add('followup.sha256',('\n'.join(hashes)+'\n').encode())
for key in ['AUDIT.json','summary.json','supervised_lda.json','run.json','confusion_mpnet_text.json']:
    add('results/full/'+key)
for pattern in ['observed/*/*/*.json','observed/*/published/fold_0.weights.npz','lopo/*/*/published/*.json','h1/*/observed.json']:
    for f in (root/'results/full').glob(pattern):add(f.relative_to(root))
for key in ['AUDIT.json','summary.json']:add('reports/final/'+key)
run=json.loads(files['results/full/run.json'])
for name,h in {**run['inputs'],**run['code']}.items():assert sha(files[name.replace('\\','/')])==h,name
d='results/defense_20261217_4d83e5b2/'
for name in ['exit_code','SHA256SUMS','RESULTS.sha256']:add(d+name)
for line in files[d+'RESULTS.sha256'].decode().splitlines():
    h,name=line.split('  ',1)
    if name.endswith('.npz') or name=='run.log':continue
    add(d+name)
    assert sha(files[d+name])==h
for name in ['check_defense_results','build_submission_figures']:
    k='scripts/'+name+'.py'
    code=(root/k).read_text(encoding='utf-8')
    if name=='check_defense_results':
        code='\n'.join(l for l in code.splitlines() if not l.startswith('assert sha(D.with_suffix'))
        code=code.replace('    assert sha(D/name)==h, name','    # Historical manifest includes redundant weights and server log omitted here.\n    if name.endswith(".npz") or name=="run.log": continue\n    assert sha(D/name)==h, name').replace('Archive and file hashes','Included file hashes')
    else:
        code=code.replace('sha(ROOT / rel)','sha(ROOT / rel.replace("\\\\","/"))')
    add(k,code.encode())
add('checksums.sha256',('\n'.join(sha(v)+'  '+k for k,v in sorted(files.items()))+'\n').encode())
dest=root/'output/Moodle/HDDA_HAR_Code.zip'
dest.parent.mkdir(exist_ok=True,parents=True)
with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
    for k,data in sorted(files.items()):z.writestr(k,data)
with zipfile.ZipFile(dest) as z:
    assert z.testzip() is None
    if len(sys.argv)>1:
        out=Path(sys.argv[1])
        out.mkdir(exist_ok=False,parents=True)
        z.extractall(out)
print(len(files),'files',dest.stat().st_size,'bytes')
