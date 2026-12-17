"""Package the LaTeX inputs and test compilation outside the project workspace.

The archive can compile without the data/ or results/ folders. Generator copies
are provided for inspection; re-generating the analyses requires the full project.
"""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile
import zipfile

import fitz

ROOT=Path(__file__).resolve().parents[1]
SUB=ROOT / "reports/submission"


def sha(raw):return hashlib.sha256(raw).hexdigest()


def main():
    verify=json.loads((ROOT / "validation/submission_verification.json").read_text())
    final=ROOT / verify["pdf"]
    if sha(final.read_bytes())!=verify["pdf_sha256"]:raise AssertionError("Verified PDF changed")
    files={}
    for name in ["main.tex","followup.tex","main.bbl","references.bib","results_macros.tex","FIGURE_GALLERY.md","figures_manifest.json","tables_manifest.json","visual_analysis.json"]:
        files[name]=(SUB / name).read_bytes()
    for folder in ["tables","figures"]:
        for p in sorted((SUB / folder).iterdir()):
            if p.suffix in [".tex",".pdf",".png"]:files[p.relative_to(SUB).as_posix()]=p.read_bytes()
    files["HDDA_Final_Report.pdf"]=final.read_bytes()
    for name in ["AUDIT.md","AUDIT.json","main_metrics.csv","summary.json","run.json"]:
        files["evidence/"+name]=(ROOT / "reports/final" / name).read_bytes()
    results=ROOT / "results" / verify["exploratory_run"] / "results"
    for name in ["pairs.csv","cycling.csv","participant_summary.csv","matched_pairs.csv","scores.csv","primary.json","run.json","ablation.csv","classes.csv","participant_counts.csv"]:
        files["evidence/followup/"+name]=(results / name).read_bytes()
    files["evidence/followup/verified_metrics.json"]=(ROOT / "reports/defense/verified_metrics.json").read_bytes()
    files["evidence/followup/DEFENSE_EXPERIMENTS.md"]=(ROOT / "docs/DEFENSE_EXPERIMENTS.md").read_bytes()
    for name in ["build_submission_figures.py","build_submission_tables.py","compile_submission.py","verify_submission.py",
                 "prepare_defense.py","run_defense.py","check_defense_results.py","plot_defense_results.py"]:
        files["generators/"+name]=(ROOT / "scripts" / name).read_bytes()
    readme=f"""# HDDA final-report LaTeX source

This package contains the {verify['pages']}-page report, {verify['figure_assets']} figures,
{verify['table_assets']} tables, the bibliography and supporting evidence.

Compile from this folder with a standard LaTeX distribution:

    pdflatex -interaction=nonstopmode -halt-on-error main.tex
    bibtex main
    pdflatex -interaction=nonstopmode -halt-on-error main.tex
    pdflatex -interaction=nonstopmode -halt-on-error main.tex

The resulting file is main.pdf. HDDA_Final_Report.pdf is the inspected,
precompiled version. No experiment data, Python or network access is needed for
compilation when the standard LaTeX packages are already installed.

Edit main.tex and followup.tex. Each figure has a vector PDF and a PNG preview.
The gallery and original manifests describe the first 17 figures and seven
generated tables. The exploratory section adds three figures and four inline
tables. The primary evidence is in evidence/ and the December comparisons are in
evidence/followup/. The large archive of 150,000 null records is omitted.

Copies of generator code are included in generators/ for inspection. They expect
the full project directory layout and prepared/audited inputs; use the original
scripts/ paths in the project to regenerate analyses. The full repository is:
https://github.com/OsamaOrabi1/HDDA-CCA-ZeroShot-HAR (private; access required).

The original tests average folds equally. The exploratory comparisons give
each activity equal weight. The follow-up adds no new confirmatory tests.
"""
    files["README.md"]=readme.encode()
    manifest={"run_id":verify["run_id"],"exploratory_run":verify["exploratory_run"],"files":{name:{"bytes":len(raw),"sha256":sha(raw)} for name,raw in sorted(files.items())}}
    files["SOURCE_MANIFEST.json"]=(json.dumps(manifest,indent=2)+"\n").encode()
    dest=SUB / "HDDA_LaTeX_Source.zip"
    with zipfile.ZipFile(dest,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
        for name,raw in sorted(files.items()):z.writestr(name,raw)
    with zipfile.ZipFile(dest) as z:
        if z.testzip():raise AssertionError("Source archive CRC failure")
        for name,meta in manifest["files"].items():
            if sha(z.read(name))!=meta["sha256"]:raise AssertionError("Source member hash mismatch")
        target=Path(tempfile.mkdtemp(prefix="latex_source_check_",dir=ROOT / "tmp"))
        if not target.resolve().is_relative_to((ROOT / "tmp").resolve()):raise AssertionError("Unsafe source-check directory")
        target.mkdir(parents=True,exist_ok=True)
        z.extractall(target)
    latex=["pdflatex","-interaction=nonstopmode","-halt-on-error","-file-line-error","-no-shell-escape","main.tex"]
    for i,command in enumerate([latex,["bibtex","main"],latex,latex],1):
        r=subprocess.run(command,cwd=target,capture_output=True,text=True,encoding="utf-8",errors="replace")
        (target / f"check_pass_{i}.log").write_text(r.stdout+r.stderr,encoding="utf-8")
        if r.returncode:raise RuntimeError(f"Standalone compilation failed at pass {i}")
    original=fitz.open(final);standalone=fitz.open(target / "main.pdf")
    if len(original)!=len(standalone) or [p.get_text() for p in original]!=[p.get_text() for p in standalone]:
        raise AssertionError("Standalone report differs in pages or extracted text")
    verify["portable_source"]={"zip":str(dest.relative_to(ROOT)),"bytes":dest.stat().st_size,"sha256":sha(dest.read_bytes()),
        "members":len(files),"all_member_hashes_verified":True,"standalone_compile":"passed without project data/results","same_pages_and_text":True}
    (ROOT / "validation/submission_verification.json").write_text(json.dumps(verify,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(verify["portable_source"],indent=2))


if __name__=="__main__":main()
