"""Build the single reproducibility notebook from readable cells."""
from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
nb = nbf.v4.new_notebook()
md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell
nb.cells = [
    md("""# HDDA: sensor-description shared subspaces

This notebook reproduces the supplied proposal through the same tested command-line implementation.
The inputs are PAMAP2 statistics and frozen PE text/video and MPNet text descriptions.
No neural network is trained. Read `docs/METHODS.md` before interpreting results.

Default execution checks prepared inputs and displays their coverage. Set `RUN_FULL_STUDY = True` to execute
all real experiments. The shuffled null repeats seen-only tuning and can take substantial CPU time.
Existing compatible records are resumed. Synthetic validation under `validation/` is **not** research evidence."""),
    code("""from pathlib import Path
import sys, json, subprocess
import numpy as np
from IPython.display import display, Markdown, Image

ROOT = next((p for p in [Path.cwd(), *Path.cwd().parents]
             if (p / 'configs/study.json').is_file()), None)
if ROOT is None:
    raise RuntimeError('Open the notebook from the HDDA project folder')
sys.path.insert(0, str(ROOT / 'src'))
from hdda_har.io import read_json
from hdda_har.protocol import NAMES

PYTHON = sys.executable
RUN_FULL_STUDY = False
REBUILD_PREPARED_INPUTS = False
OUTPUT = ROOT / 'results/full'
THREADS = 1
print('Project:', ROOT)
print('Python:', PYTHON)
print('Full study enabled:', RUN_FULL_STUDY)
"""),
    md("""## Preparation and preflight

All three vector sources and the 378-feature table were prepared locally. Rebuilding features verifies the raw hashes
and reuses a compatible cache. Missing vectors should be prepared with `scripts/prepare.py import` and `mpnet`.
The numerical study itself needs only NumPy/SciPy/scikit-learn and plotting packages."""),
    code("""def run_script(script, *args):
    command = [PYTHON, str(ROOT / 'scripts' / script), *map(str, args)]
    logs = ROOT / 'validation/notebook_logs'
    logs.mkdir(parents=True, exist_ok=True)
    log_path = logs / (script.replace('.py', '') + '_' + (str(args[0]) if args else 'run') + '.log')
    print('Running:', ' '.join(command), flush=True)
    with log_path.open('w', encoding='utf-8') as log:
        result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                encoding='utf-8', env={**__import__('os').environ, 'PYTHONIOENCODING': 'utf-8'})
    tail = log_path.read_text(encoding='utf-8')[-3000:]
    print(tail)
    if result.returncode:
        raise RuntimeError(f'Command failed ({result.returncode}); see {log_path}')
    return log_path

if REBUILD_PREPARED_INPUTS:
    run_script('prepare.py', 'features')
run_script('run_study.py', 'check')
"""),
    code("""with np.load(ROOT / 'data/features/pamap2_features.npz', allow_pickle=False) as data:
    X, y, person = data['X'], data['y'], data['person']
    feature_names = data['feature_names'].tolist()
print('Feature matrix:', X.shape, '| all finite:', bool(np.isfinite(X).all()))
rows = ['| Activity | Windows | Participants |', '|---|---:|---|']
for c, name in enumerate(NAMES):
    ids = ', '.join(map(str, np.unique(person[y == c])))
    rows.append(f'| {name} | {int(np.sum(y == c))} | {ids} |')
display(Markdown('\\n'.join(rows)))
display(Markdown('**Coverage:** watching TV and car driving appear only for participant 101. '
                 'LOPO outputs record absent training activities and supported test classes.'))
"""),
    md("""## Fixed plan

There are five published folds plus 50 folds in ten random regroupings. Statistical comparisons use the ten random
regrouping means. Fold sizes are 4,4,4,3,3, so average fold chance is 28.3333%.

CCA uses 36 fixed candidates, each selected with three pseudo-unseen inner activity groups. Scaling and both PCAs
are fitted afresh inside each training split. The shuffled pipeline repeats inner selection. Holm correction is applied
only to complete test families. Regroupings reuse the same activities and are dependent; Wilcoxon results are sensitivity checks."""),
    code("""config = read_json(ROOT / 'configs/study.json')
folds = read_json(ROOT / 'configs/folds.json')
from hdda_har.linear import cca_grid
print('CCA grid candidates:', len(cca_grid(config)))
print('Permutation draws:', config['permutations'])
print('Description sources:', config['sources'])
display(Markdown('Published unseen groups:\\n' + '\\n'.join(
    f'- Fold {i}: ' + ', '.join(NAMES[c] for c in f)
    for i, f in enumerate(folds[0]['folds']))))
"""),
    md("""## Execute all real stages

With `RUN_FULL_STUDY = True`, this executes H1, observed transfer and baselines, the 1,000-pairing null,
participant-held-out CCA, all-class shrinkage LDA, and report generation. Interrupt and rerun to resume.
Long-stage stdout is written to `validation/notebook_logs/`; inspect the terminal scripts for streaming progress.
Do not change the plan in response to partial test results."""),
    code("""if RUN_FULL_STUDY:
    for stage in ['h1', 'transfer', 'null', 'lopo', 'ceiling', 'report']:
        run_script('run_study.py', stage, '--output', OUTPUT, '--threads', THREADS)
else:
    print('Long experiments are disabled. Set RUN_FULL_STUDY = True and rerun this cell to start.')
"""),
    md("""## Read results and figures

Missing or partial outputs are reported as such. The notebook never substitutes synthetic scores for PAMAP2 findings.
`FINAL_REPORT.md` provides the audited narrative when available; `REPORT.md` is the generated fallback.
`summary.json` gives effect directions, per-regrouping values, corrected
p-values and exact completion flags. LDA is a supervised LOPO reference with a different task from record ZSL."""),
    code("""summary_path = OUTPUT / 'summary.json'
if summary_path.exists():
    summary = read_json(summary_path)
    print('Primary status:', summary['status'])
    print('All planned work complete:', summary['full_study_complete'])
    readable = ROOT / 'FINAL_REPORT.md' if (ROOT / 'FINAL_REPORT.md').exists() else OUTPUT / 'REPORT.md'
    display(Markdown(readable.read_text(encoding='utf-8')))
    for figure in sorted((OUTPUT / 'figures').glob('*.png')):
        display(Markdown(f'### {figure.stem}'))
        display(Image(filename=str(figure)))
else:
    print('No real study report exists yet. Prepared data are ready; hypothesis experiments remain to run.')
"""),
    md("""## Reproducibility record

The original proposal is unchanged. Raw data, features and vectors have SHA256 provenance. Run manifests bind
the numerical inputs, fixed configuration, code and versions. The independent tests cover feature definitions,
CCA algebra and invariance, original-space ridge prediction, train-only transforms and fold/statistical calculations.
The synthetic end-to-end test covers all stages, saved metric recomputation, resume and configuration rejection."""),
    code("""preflight = read_json(ROOT / 'validation/preflight.json')
display(preflight)
if (ROOT / 'validation/verification.json').exists():
    print('Historical preparation verification, recorded before the real study:')
    display(read_json(ROOT / 'validation/verification.json'))
if (OUTPUT / 'AUDIT.json').exists():
    final_audit = read_json(OUTPUT / 'AUDIT.json')
    print('Completed real-study audit:')
    display({key: final_audit[key] for key in ['date', 'audit_status', 'run_id', 'counts']})
    print('Deterministic replay checks:', final_audit['replay'].get('total', 0))
print('Details: README.md, docs/METHODS.md, docs/PROPOSAL_REVIEW.md')
"""),
]
nb.metadata = {"kernelspec": {"display_name": "Python (HDDA HAR)", "language": "python", "name": "hdda-har"},
               "language_info": {"name": "python", "version": "3.12"}}
dest = ROOT / "notebooks/HDDA_CCA_Study.ipynb"
nbf.validate(nb)
nbf.write(nb, dest)
print(dest)
