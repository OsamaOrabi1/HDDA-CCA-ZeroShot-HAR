"""Compile the self-contained LaTeX report; preserve UTF-8 logs and final PDF."""
from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
SUB=ROOT / "reports/submission"


def main():
    if not shutil.which("pdflatex") or not shutil.which("bibtex"):
        raise SystemExit("Install a LaTeX distribution with pdflatex and bibtex, then retry.")
    logs=SUB / "build";logs.mkdir(parents=True,exist_ok=True)
    latex=["pdflatex","-interaction=nonstopmode","-halt-on-error","-file-line-error","-no-shell-escape","main.tex"]
    steps=[latex,["bibtex","main"],latex,latex]
    for i,command in enumerate(steps,1):
        result=subprocess.run(command,cwd=SUB,capture_output=True,text=True,encoding="utf-8",errors="replace")
        (logs / f"pass_{i}.log").write_text(result.stdout+result.stderr,encoding="utf-8")
        if result.returncode:
            print((result.stdout+result.stderr)[-2500:])
            raise SystemExit(f"Compilation failed at pass {i}; see reports/submission/build/")
        print(f"Compilation pass {i}/4 passed",flush=True)
    log=(SUB / "main.log").read_text(encoding="utf-8",errors="replace")
    unresolved=bool(re.search(r"undefined references|undefined citations|Citation .* undefined|Reference .* undefined",log,re.I))
    if unresolved:raise SystemExit("Unresolved references remain after final compilation")
    final=ROOT / "output/pdf/HDDA_Final_Report.pdf";final.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(SUB / "main.pdf",final)
    manifest={"pdf":str(final.relative_to(ROOT)),"sha256":hashlib.sha256(final.read_bytes()).hexdigest(),
              "references_resolved":True,"overfull_boxes":re.findall(r"Overfull \\[hv]box[^\n]*",log),
              "float_warnings":re.findall(r"LaTeX Warning: Float[^\n]*",log),
              "commands":steps}
    (logs / "compilation.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(manifest,indent=2))


if __name__=="__main__":main()
