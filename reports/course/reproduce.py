"""Run from the root of the extracted HDDA_HAR code archive."""
import argparse, csv, hashlib, json, math, os, shutil, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
if not __debug__:
    raise RuntimeError("Run without -O to enable verification.")
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','BLIS_NUM_THREADS'):
    os.environ[k]='1'
def run(*cmd,cwd=ROOT):
    print('+',*cmd,flush=True)
    subprocess.run(cmd,cwd=cwd,check=True)
def py(*cmd):
    run(sys.executable,*cmd)
def checkfiles():
    for line in Path('checksums.sha256').read_text().splitlines():
        h,f=line.split('  ',1)
        if hashlib.sha256(Path(f).read_bytes()).hexdigest()!=h:
            raise ValueError('Input changed: '+f)
def refit():
    out=Path('rerun/followup')
    if out.exists():
        raise FileExistsError('Refit directory exists. Use a fresh extraction for a new refit.')
    for line in Path('followup.sha256').read_text().splitlines():
        h,f=line.split('  ',1)
        dest=out/f
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(f,dest)
    shutil.copyfile('followup.sha256',out/'SHA256SUMS')
    py(str(out/'scripts/run_defense.py'))
    def equal(x,y):
        if x==y:return True
        try:return math.isclose(float(x),float(y),rel_tol=0,abs_tol=1e-10)
        except ValueError:return False
    for f in Path('results/defense_20261217_4d83e5b2/results').glob('*.csv'):
        a,b=[list(csv.reader(t.open(encoding='utf-8',newline=''))) for t in (f,out/'results'/f.name)]
        assert len(a)==len(b) and all(len(r)==len(s) and all(equal(x,y) for x,y in zip(r,s)) for r,s in zip(a,b)),f
        print('Matched',f.name)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf',action='store_true',help='Also run pdfLaTeX and BibTeX')
    parser.add_argument('--refit-followup',action='store_true',help='Refit six stages and compare to the saved CSVs')
    args=parser.parse_args()
    checkfiles()
    py('-m','unittest','discover','-s','tests')
    py('scripts/run_study.py','check')
    if args.refit_followup:refit()
    for name in ['check_course','check_defense_results','build_submission_tables',
                 'build_course_tables','build_submission_figures','plot_defense_results']:
        py('scripts/'+name+'.py')
    folder=Path('reports/course')
    assert len(list(Path('reports/submission/figures').glob('*.pdf')))==17
    assert len(list(Path('reports/defense').glob('*.pdf')))==3
    assert len(list(Path('reports/submission/tables').glob('*.tex')))==7
    assert len(list((folder/'tables').glob('*.tex')))==4
    print('Rebuilt 20 figures and 11 tables.',flush=True)
    if args.pdf:
        cmd=['pdflatex','-interaction=nonstopmode','-halt-on-error','main.tex']
        run(*cmd,cwd=folder)
        run('bibtex','main',cwd=folder)
        for _ in range(2):run(*cmd,cwd=folder)
        log=(folder/'main.log').read_text(errors='replace')
        assert not any(w in log for w in ['undefined references','undefined citations','Overfull','Float too large'])
        shutil.copyfile(folder/'main.pdf','HDDA_HAR_Report.pdf')
        print('Built HDDA_HAR_Report.pdf')
if __name__=='__main__':main()
