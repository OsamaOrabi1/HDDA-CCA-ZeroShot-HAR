// Editable PowerPoint progress deck using the installed Artifact Tool runtime.
import fs from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import path from 'node:path';
import os from 'node:os';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const runtime=process.env.RUNTIME_NODE_MODULES || path.join(os.homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules');
const req=createRequire(path.join(runtime,'__runtime__.cjs'));
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(req.resolve('@oai/artifact-tool')).href);
const SKILL=process.env.PRESENTATIONS_SKILL_DIR || path.join(os.homedir(),'.codex/plugins/cache/openai-primary-runtime/presentations/26.1026.10807/skills/presentations');
process.env.RUNTIME_NODE_MODULES=runtime;
const {applyPresentationChartFont,finalizePresentation}=await import(pathToFileURL(path.join(SKILL,'container_tools/artifact_tool_utils.mjs')).href);
const BUILD=path.join(ROOT,'tmp/presentation_review_build');
const OUT=path.join(ROOT,'output/presentation');
const DATA=JSON.parse(await fs.readFile(path.join(ROOT,'reports/progress_slides/deck_data.json'),'utf8'));
const IMAGE_BYTES=Object.fromEntries(await Promise.all(Object.entries(DATA.assets).map(async ([key,value])=>[key,new Uint8Array(await fs.readFile(path.join(ROOT,value)))])));
await fs.mkdir(BUILD,{recursive:true});await fs.mkdir(OUT,{recursive:true});
const C={navy:'#17314B',blue:'#245B80',teal:'#177F85',rust:'#B7543A',gray:'#647484',light:'#EDF1F4',rule:'#D8E0E6',white:'#FFFFFF'};
const FONT='Arial';
const sourceArg=process.argv.find(arg=>arg.startsWith('--source='));
const SOURCE=sourceArg?path.resolve(ROOT,sourceArg.slice(9)):path.join(OUT,'HDDA_Project_Progress.pptx');
const pres=await PresentationFile.importPptx(await FileBlob.load(SOURCE));
if(pres.slides.items.length!==22)throw new Error('Use the original 22-slide deck as --source. See reports/progress_slides/README.md for rebuilding it.');
const content=JSON.parse(await fs.readFile(path.join(ROOT,'reports/progress_slides/slide_outline.json'),'utf8')).slice(0,22);
function shape(slide,geometry,x,y,w,h,fill=C.white){return slide.shapes.add({geometry,position:{left:x,top:y,width:w,height:h},fill,line:{fill:'none',width:0}});}
function text(slide,value,x,y,w,h,size=28,color=C.navy,bold=false,align='left'){
  const s=shape(slide,'textbox',x,y,w,h,'none');s.text=value;
  s.text.style={typeface:FONT,fontSize:size,color,bold,alignment:align,verticalAlignment:'top',autoFit:'none',wrap:'square',insets:0};
  return s;
}
function line(slide,x,y,w,color=C.rule){shape(slide,'rect',x,y,w,2,color);}
function add(title,note,backup=false){
  const s=pres.slides.add();s.background.fill=C.white;
  text(s,title,68,42,1144,105,42,C.navy,true);
  line(s,68,153,1144);
  text(s,String(pres.slides.items.length).padStart(2,'0'),1180,675,40,23,16,C.gray,false,'right');
  s.speakerNotes.text=note+'\n\nSources: '+path.join(ROOT,'reports/final/AUDIT.json')+'; '+path.join(ROOT,'reports/final/summary.json')+'\nRun: '+DATA.run_id;
  content.push({number:pres.slides.items.length,title,backup,note});return s;
}
function foot(s,value){text(s,value,68,625,1115,40,19,C.gray);}
function image(s,key,x,y,w,h){s.images.add({blob:IMAGE_BYTES[key],contentType:'image/png',position:{left:x,top:y,width:w,height:h},fit:'contain',alt:key.replaceAll('_',' ')});}
function table(s,values,x,y,w,h,widths,font=24){
  const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width:w,height:h,values,columnWidths:widths});
  t.borders.assign({style:'solid',fill:C.rule,width:.7});
  for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){
    const cell=t.getCell(r,c);cell.fill=r===0?C.navy:C.white;
    cell.text.style={typeface:FONT,fontSize:font,color:r===0?C.white:C.navy,bold:r===0,alignment:c===0?'left':'center',verticalAlignment:'middle',insets:6};
  }
  return t;
}
function chart(s,categories,series,x,y,w,h,{title='Mean accuracy',legend=false,points=null}={}){
  const ch=s.charts.add('bar',{position:{left:x,top:y,width:w,height:h},title,
    titleTextStyle:{fontSize:23,bold:false,fill:C.navy},categories,
    // Twelve significant digits fit Excel's native precision while preserving
    // substantially more accuracy than the displayed percentage labels.
    series:series.map((v,i)=>({name:v.name,values:v.values.map(value=>Number(value.toPrecision(12))),fill:v.fill||[C.teal,C.blue,'#9BA9B4'][i],valuesFormatCode:'0.00%',...(points?{points}: {})})),
    barOptions:{direction:'column',grouping:'clustered',gapWidth:65},hasLegend:legend,
    legend:{position:'bottom',overlay:false,textStyle:{fontSize:21,fill:C.navy}},
    chartFill:C.white,plotAreaFill:C.white,
    xAxis:{textStyle:{fontSize:22,fill:C.navy},line:{fill:C.rule,width:1}},
    yAxis:{min:0,max:.7,majorUnit:.1,numberFormatCode:'0%',textStyle:{fontSize:20,fill:C.gray},majorGridlines:{fill:C.rule,width:.8}},
    dataLabels:{showValue:true,position:'outEnd',numberFormatCode:'0.0%',textStyle:{fontSize:19,bold:true,fill:C.navy}}});
  applyPresentationChartFont(ch,{fontFamily:FONT});return ch;
}
function pct(n){return (100*n).toFixed(2)+'%';}
function sourceRow(s){return DATA.audit.sources[s];}
function stat(s,value,label,x,y,width=320,color=C.teal){text(s,value,x,y,width,95,65,color,true);text(s,label,x,y+104,width,72,25,C.navy);}


// Keep the existing deck, its charts and diagnostic plots. Edit exact text anchors.
await fs.copyFile(SOURCE,path.join(BUILD,'original.pptx'));
for(const n of [2,5,17]){
  const png=await pres.export({slide:pres.slides.items[n-1],format:'png',scale:1});
  await fs.writeFile(path.join(BUILD,`before-${n}.png`),new Uint8Array(await png.arrayBuffer()));
}
async function replace(slideNumber,oldText,newText){
  const found=await pres.inspect({kind:'textbox',search:oldText.split('\n')[0],maxChars:16000});
  const record=found.records.find(r=>r.slideIndex===slideNumber-1&&r.text===oldText);
  if(!record){console.log(JSON.stringify(found.records));throw new Error(`Missing exact text on slide ${slideNumber}: ${oldText}`);}
  pres.resolve(record.id).text.replace(oldText,newText);
}
await replace(2,'Examples include standing and running','Collecting labels for every new activity is costly');
await replace(2,'The model uses descriptions to connect activities across the two groups','Descriptions could reduce repeated sensor-data collection for new activities');
await replace(5,'Compare real and shuffled activity-description pairs','Hypothesis: real activity-description pairs align more strongly');
await replace(5,'Predict activities excluded from training','Hypothesis: unseen-activity prediction beats chance');
await replace(5,'Compare tuned CCA with minimal CCA','Hypothesis: tuned CCA improves on minimal CCA');
await replace(17,'Optional next work','Next steps after backup');
await replace(17,'Explain the failed activities\nMatch the participant-held-out baselines\nValidate on another dataset','Isolate the regularization effect\nExplain class-level failures\nTest broader evaluation settings');
await replace(17,'Completed: implementation, experiments, independent audit and final report','Completed study and report. The follow-up plan is on slides 23-27');
pres.slides.items[1].speakerNotes.text+='\nMotivation: labelled wearable recordings must be collected for new activities and users. The study asks whether frozen descriptions can reduce that requirement. This is a research motivation, not evidence of deployment readiness.';
pres.slides.items[4].speakerNotes.text+='\nThe three hypothesis statements describe the expected directions. The subsequent results distinguish supported and unconfirmed outcomes. H3 compares several jointly changed settings, so it cannot isolate the effect of ridge regularization.';
pres.slides.items[16].speakerNotes.text+='\nUpdated agenda: detailed planned follow-ups based on research_gaps_review.pdf are appended after the five backup slides. No new results are claimed.';
for(const n of [2,5,17])content[n-1].note=pres.slides.items[n-1].speakerNotes.text;
const REVIEW='Source: research_gaps_review.pdf, sections 1-4 (5 November 2026). All tasks below are planned, not completed. ';
function next(title,note){
  const s=add(title,REVIEW+note);
  content.at(-1).section='next_steps';
  return s;
}
// 23. Separate the factors currently bundled by H3.
{
  const s=next('Next: isolate what actually improves CCA',
    'Priority 1 from the review. Prespecify a reference configuration and the comparisons before running them. Hold folds, preprocessing, candidate sets and tuning budget constant. Vary sensor-side ridge and description-side ridge separately, then sensor PCA dimension, description rank and correlation weighting. Tune variants only within the inner folds. A one-factor screen isolates local effects; a small prespecified interaction check can follow if the screen suggests one. Report paired per-group and per-activity changes, not only an overall mean. The present H3 gain of 3.65 percentage points for MPNet remains inconclusive after correction; lack of confirmation does not prove zero effect.');
  text(s,'Current gap',85,195,450,45,31,C.rust,true);
  text(s,'H3 changes several settings together',85,253,1035,55,32);
  line(s,85,329,1110);
  text(s,'Change one factor at a time',85,355,1080,50,32,C.teal,true);
  text(s,'Sensor ridge penalty\nDescription ridge penalty\nSensor PCA dimension',85,427,525,150,29);
  text(s,'Description rank\nCorrelation weighting',710,427,490,150,29);
  foot(s,'Keep folds and tuning rules fixed. Report paired gains for every variant');
}
// 24. Existing predictions support inexpensive diagnosis before more training.
{
  const s=next('Next: explain the failed activity predictions',
    'Review sections 2.3 and 3.2. Start from saved predictions, confusion matrices and canonical scores. For standing, car driving and cycling, measure which labels receive errors and how often each candidate is predicted. Check whether a few hub candidates dominate, using prediction frequency and cosine-margin distributions. Compare the same activities across published and random splits. Examine the PE-video H1/H2 discrepancy by inspecting rank-restricted alignment and recognition separately across ranks; H1 tests alignment while H2 tests transfer, so neither result logically contradicts the other. Any new rank sweep is exploratory unless prespecified, with training-only selection. Deliver class-level plots and candidate frequency/margin diagnostics.');
  const rows=[
    ['Zero-recall activities','Which labels absorb their errors?'],
    ['Dominant predictions','Does one candidate attract most windows?'],
    ['Video H1 versus H2','Why does transfer work without a clear H1 signal?']
  ];
  rows.forEach(([a,b],i)=>{
    const y=204+i*132;
    text(s,a,85,y,1060,45,31,C.teal,true);
    text(s,b,85,y+51,1085,65,29);
    if(i<2)line(s,85,y+115,1110);
  });
  foot(s,'Outputs: confusion plots, prediction counts and similarity-margin distributions');
}
// 25. Define the harder task rather than relabelling existing scores.
{
  const s=next('Next: test broader and person-independent settings',
    'Review sections 2.1, 2.2, 3.1 and recommended follow-ups 3-5. First run matched CCA, minimal CCA and ridge comparisons under the same participant-held-out and activity-held-out splits. Audit class support and disclose unsupported folds; PAMAP2 cannot supply complete person-by-activity coverage. Add generalized zero-shot recognition with all 18 seen plus unseen candidate labels, reporting seen macro accuracy S, unseen macro accuracy U and H=2SU/(S+U), with any calibration selected only on inner pseudo-unseen validation. A broader candidate set is a different task, so do not compare its accuracy directly to restricted-candidate accuracy without that context. For external validation, select one dataset only after checking shared sensor modalities, label descriptions and participant-by-activity coverage; freeze the method after PAMAP2 development and before external outcomes are examined. Feasibility and data preparation come before full external runs.');
  text(s,'Hold out people',85,201,1065,45,32,C.teal,true);
  text(s,'Compare methods on identical splits and supported classes',85,252,1090,64,29);
  line(s,85,326,1110);
  text(s,'Include seen + unseen labels',85,351,1090,45,32,C.teal,true);
  text(s,'Report seen accuracy, unseen accuracy and their harmonic mean',85,402,1090,64,29);
  line(s,85,476,1110);
  text(s,'Check a second dataset',85,501,1090,45,32,C.teal,true);
  text(s,'Confirm coverage first. Freeze the method before evaluation',85,552,1090,60,29);
  foot(s,'Broader candidate sets define a new task. Existing restricted-fold scores stay separate');
}
// 26. Sensitivity, dependence and provenance are distinct limitations.
{
  const s=next('Next: check sensitivity and preserve reproducibility',
    'Review sections 1.1, 1.3 and 3.1-3.3. Lock 3-5 prompt templates before measuring results. Compare prespecified sensor-feature blocks with the full fixed feature representation; keep test labels out of selection. If affordable, use 50-100 fixed regroupings to characterize split sensitivity, not as independent replications. Nine original people and eighteen activities limit participant/activity resampling; bootstrap uncertainty must state the resampling unit and dependence assumptions. The review does not provide a formal power analysis, so do not assert that the current study was demonstrably underpowered or that more regroupings solve power. Log exact checkpoints, revisions, extraction settings, vector hashes and seeds for future vectors. Preserve existing vectors and their unknown PE checkpoint provenance; new provenance cannot retroactively identify the original checkpoint. The main protocol shares participants by design and evaluates class transfer; this limits person generalization rather than proving accidental preprocessing leakage.');
  text(s,'Inputs',85,207,500,45,32,C.teal,true);
  text(s,'Fix 3-5 prompt templates\nCompare sensor-feature blocks\nKeep test labels out of selection',85,277,520,190,29);
  text(s,'Evidence',710,207,490,45,32,C.blue,true);
  text(s,'Check sensitivity to more splits\nState the unit of uncertainty\nRecord checkpoint IDs and hashes',710,277,500,190,29);
  line(s,85,494,1110);
  text(s,'More splits reuse the same people and activities',85,528,1090,58,30,C.rust,true);
  foot(s,'New checkpoint records improve future runs. They cannot recover missing past provenance');
}
// 27. Proposed schedule, with feasible first outputs and a conditional extension.
{
  const s=next('Plan for the coming three weeks',
    'Proposed relative schedule, not a course deadline. Week 1: lock the ablation matrix, metrics and multiplicity plan, diagnose saved failures and check dataset coverage. Week 2: run controlled H3 ablations with identical splits and nested tuning; pilot matched participant-held-out and generalized zero-shot evaluations. Week 3: complete sensitivity plots and uncertainty reporting, audit new artifacts and update the report. Run a frozen external evaluation only if dataset preparation and coverage checks are ready; otherwise document this as an extension. Large permutation campaigns should be scoped after measuring pilot runtime and prespecifying the inferential question. Completed original runs remain immutable.');
  const rows=[
    ['Week 1','Fix comparisons and inspect failures','Ablation matrix + diagnostic plots'],
    ['Week 2','Run controlled and broader tests','Paired gains + seen/unseen metrics'],
    ['Week 3','Check sensitivity and update the report','Audited plots + revised conclusions']
  ];
  rows.forEach(([week,task,output],i)=>{
    const y=201+i*132;
    text(s,week,85,y,185,45,32,C.teal,true);
    text(s,task,285,y,900,45,30,C.navy,true);
    text(s,output,285,y+54,900,48,27,C.gray);
    if(i<2)line(s,85,y+113,1110);
  });
  foot(s,'External dataset evaluation follows only after coverage and preparation checks pass');
}
if(pres.slides.items.length!==27)throw new Error('Expected 27 slides');
await fs.writeFile(path.join(ROOT,'reports/progress_slides/slide_outline.json'),JSON.stringify(content,null,2)+'\n');
await fs.writeFile(path.join(ROOT,'reports/progress_slides/presenter_notes.md'),content.map(d=>`## ${d.number}. ${d.title}\n\n${d.note}\n`).join('\n'));
const candidate=path.join(BUILD,'candidate.pptx');
await (await PresentationFile.exportPptx(pres)).save(candidate);
const outputArg=process.argv.find(arg=>arg.startsWith('--output='));
const finalPath=outputArg?path.resolve(ROOT,outputArg.slice(9)):path.join(OUT,'HDDA_Project_Progress_Updated.pptx');
const RUNTIME_PYTHON=process.env.RUNTIME_PYTHON || path.join(os.homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe');
execFileSync(RUNTIME_PYTHON,[path.join(ROOT,'scripts/preserve_progress_chart_workbooks.py'),SOURCE,candidate],{stdio:'inherit'});
const result=await finalizePresentation({workspaceDir:ROOT,candidatePath:candidate,finalPath,
  pythonExecutable:RUNTIME_PYTHON,
  integrityValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit',
    ...[7,10,18].flatMap(n=>['--require-native-table-slide',String(n)])],
  requiredNativeTableOwnerSlides:[7,10,18],requiredNativeChartOwnerSlides:[8,11,12],
  materializeLiteralChartWorkbooks:false,fontPolicy:{basis:'reference',families:[FONT],referencePath:SOURCE,referenceSha256:createHash('sha256').update(await fs.readFile(SOURCE)).digest('hex')},
  verifyArtifactToolImport:true,receiptPath:path.join(BUILD,'validation.json')});
const finalDeck=await PresentationFile.importPptx(await FileBlob.load(finalPath));
for(let i=0;i<finalDeck.slides.items.length;i++){
  const png=await finalDeck.export({slide:finalDeck.slides.items[i],format:'png',scale:1});
  await fs.writeFile(path.join(BUILD,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
console.log(JSON.stringify({finalPath,slideCount:27,layout:result.presentationLayout},null,2));
