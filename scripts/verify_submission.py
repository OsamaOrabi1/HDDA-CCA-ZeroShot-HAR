"""Check report identities, numeric tables, LaTeX references and PDF boundaries.

Render every page plus contact sheets for visual inspection. This does not rerun
the experiment or create new inferential results.
"""
from pathlib import Path
import hashlib
import json
import re

import fitz
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
SUB=ROOT / "reports/submission"


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding="utf-8"))


def main():
    audit=read(ROOT / "reports/final/AUDIT.json");run=read(ROOT / "reports/final/run.json")
    figures=read(SUB / "figures_manifest.json");tables=read(SUB / "tables_manifest.json")
    if figures["run_id"]!=run["run_id"] or tables["run_id"]!=run["run_id"]:raise AssertionError("Report input/run mismatch")
    if figures["audit_sha256"]!=sha(ROOT / "results/full/AUDIT.json") or tables["audit_sha256"]!=sha(ROOT / "reports/final/AUDIT.json"):raise AssertionError("Audit identity mismatch")
    for rel,expected in {**run["code"],**run["inputs"]}.items():
        if sha(ROOT / rel.replace("\\","/"))!=expected:raise AssertionError("Changed original numerical input/code: "+rel)
    for d in figures["figures"]:
        for ext in ["pdf","png"]:
            if sha(SUB / "figures" / (d["file"]+"."+ext))!=d[ext+"_sha256"]:raise AssertionError("Changed plot")
    if len(figures["figures"])!=17 or len(tables["generated_tables"])!=7:raise AssertionError("Unexpected figure/table count")
    tex=(SUB / "main.tex").read_text(encoding="utf-8")
    follow=(SUB / "followup.tex").read_text(encoding="utf-8")
    if r"\input{followup}" not in tex:raise AssertionError("Exploratory section not included")
    defense=ROOT / "reports/defense"
    metrics=read(defense / "verified_metrics.json")
    for stem in ("paired_recall","activity_changes","held_out_people"):
        if stem+".pdf" not in follow:raise AssertionError("Missing follow-up figure: "+stem)
        for ext in (".pdf",".png"):
            if sha(SUB / "figures" / (stem+ext))!=sha(defense / (stem+ext)):
                raise AssertionError("Changed follow-up plot: "+stem+ext)
    for d in figures["figures"]:
        if d["file"]+".pdf" not in tex:raise AssertionError("Figure not used by manuscript: "+d["file"])
    for name in tables["generated_tables"]:
        if not (SUB / "tables" / name).exists():raise AssertionError("Missing table")
    log=(SUB / "main.log").read_text(encoding="utf-8",errors="replace")
    bad=[s for s in ["undefined citations","undefined references","Missing character:","Overfull ","Float too large"] if s in log]
    if bad:raise AssertionError("LaTeX warnings: "+str(bad))
    pdf=ROOT / "output/pdf/HDDA_Final_Report.pdf"
    if sha(pdf)!=sha(SUB / "main.pdf"):raise AssertionError("Final PDF differs from compiled manuscript")
    doc=fitz.open(pdf)
    alltext="\n".join(p.get_text() for p in doc)
    # Matched draws are reported for tuned CCA only.
    scored=[n for key,row in metrics["mean_class_recall"].items()
            for method,n in row.items() if not key.startswith("matched_") or method=="cca"]
    scored.extend(n for row in metrics["participant"].values() for key,n in row.items() if key!="restricted_stable")
    scored.extend([metrics["matched_mean"],*metrics["cycling_fold"].values()])
    for value in ["55.46","28.33","0.082031","0.002997","150,000","58.02","79.21","68.48","78.06","7.55","27.78",*(f"{100*n:.2f}" for n in scored)]:
        if value not in alltext:raise AssertionError("Expected result absent from PDF: "+value)
    if re.search(r"\bTODO\b|\bTBD\b|\?\?",alltext):raise AssertionError("Placeholder or unresolved reference")
    out=ROOT / "tmp/pdfs/submission";out.mkdir(parents=True,exist_ok=True)
    outside=[];pages=[]
    for i,p in enumerate(doc):
        p.get_pixmap(matrix=fitz.Matrix(1.3,1.3)).save(out / f"page_{i+1:02d}.png")
        for block in p.get_text("dict")["blocks"]:
            for line in block.get("lines",[]):
                for span in line.get("spans",[]):
                    x0,y0,x1,y1=span["bbox"]
                    if x0<5 or y0<5 or x1>p.rect.width-5 or y1>p.rect.height-5:outside.append({"page":i+1,"text":span["text"],"bbox":span["bbox"]})
        pages.append({"page":i+1,"characters":len(p.get_text()),"image_objects":len(p.get_images()),"text_preview":p.get_text()[:110]})
    if outside:raise AssertionError("Content outside safe page boundaries: "+str(outside[:5]))
    for start in range(0,len(doc),6):
        sheet=Image.new("RGB",(930,910),"#D8D8D8");draw=ImageDraw.Draw(sheet)
        for j in range(6):
            n=start+j
            if n>=len(doc):break
            im=Image.open(out / f"page_{n+1:02d}.png").convert("RGB");im.thumbnail((300,425))
            x=(j%3)*310+5;y=(j//3)*455+25
            sheet.paste(im,(x,y));draw.text((x,y-18),f"Page {n+1}",fill="black")
        sheet.save(out / f"contact_{start//6+1:02d}.png")
    result={"date":"2026-12-18","run_id":audit["run_id"],"pdf":str(pdf.relative_to(ROOT)),"pdf_sha256":sha(pdf),
            "exploratory_run":"defense_20261217_4d83e5b2","exploratory_metrics_sha256":sha(defense / "verified_metrics.json"),
            "pages":len(doc),"figure_assets":20,"table_assets":(tex+follow).count(r"\begin{table}"),"latex_references_resolved":True,"overfull_boxes":0,
            "missing_characters":0,"outside_page_text":0,"original_numerical_identities":"matched",
            "expected_results_present":True,"new_experiments_run":False,"page_inventory":pages,
            "visual_review":"Every page rendered; contact sheets and selected full-size pages require inspection"}
    (ROOT / "validation/submission_verification.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="page_inventory"},indent=2))


if __name__=="__main__":main()
