// Editable PowerPoint progress deck using the installed Artifact Tool runtime.
import fs from 'node:fs/promises';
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
const BUILD=path.join(ROOT,'tmp/presentation_build');
const OUT=path.join(ROOT,'output/presentation');
const DATA=JSON.parse(await fs.readFile(path.join(ROOT,'reports/progress_slides/deck_data.json'),'utf8'));
const IMAGE_BYTES=Object.fromEntries(await Promise.all(Object.entries(DATA.assets).map(async ([key,value])=>[key,new Uint8Array(await fs.readFile(path.join(ROOT,value)))])));
await fs.mkdir(BUILD,{recursive:true});await fs.mkdir(OUT,{recursive:true});
const C={navy:'#17314B',blue:'#245B80',teal:'#177F85',rust:'#B7543A',gray:'#647484',light:'#EDF1F4',rule:'#D8E0E6',white:'#FFFFFF'};
const FONT='Arial';
const pres=Presentation.create({slideSize:{width:1280,height:720}});
const content=[];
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

// 1. The cover stays deliberately simple.
{
  const s=pres.slides.add();s.background.fill=C.navy;
  text(s,'Zero-shot activity\nrecognition',76,128,1110,235,77,C.white,true);
  text(s,'A linear study of wearable sensors\nand activity descriptions',80,390,1090,96,31,'#DCE8EF');
  text(s,'Yazan Alnakri     Osama Orabi     Hamza Aldaghstany\nInnopolis University\nProject progress   5 November 2026'.replace('   ','  '),80,565,1100,100,22,'#DCE8EF');
  s.speakerNotes.text='Explain zero-shot simply: recognize an activity whose sensor examples were excluded from training, using its description. This deck reports a completed, audited course study. Main slides 1-17 tell the story. Slides 18-22 provide supporting details for questions.\nSources: reports/submission/main.tex; reports/final/AUDIT.json.\nRun: '+DATA.run_id;
  content.push({number:1,title:'Zero-shot activity recognition',backup:false,note:s.speakerNotes.text});
}
if(process.argv.includes('--cover-only')){
  const png=await pres.export({slide:pres.slides.items[0],format:'png',scale:1});
  await fs.writeFile(path.join(BUILD,'cover.png'),new Uint8Array(await png.arrayBuffer()));
  console.log('Cover rendered with Artifact Tool');
}else{
  // 2. Explain the task with an actual published class fold.
  {
    const s=add('Can descriptions help recognize a new activity?',
      'Use published fold 2 as an example. Training uses the other 14 activities. Walking, sitting, rope jumping and descending stairs are absent from sensor training. Test descriptions are available, and prediction selects among these four classes. Labels remain available only to evaluate predictions.');
    text(s,'Training',85,193,450,50,31,C.blue,true);
    text(s,'14 seen activities\nSensor windows + class descriptions',85,271,475,110,33);
    line(s,85,425,460);
    text(s,'Examples include standing and running',85,453,475,70,25,C.gray);
    text(s,'Unseen test activities',690,193,475,50,31,C.teal,true);
    text(s,'Walking\nSitting\nRope jumping\nDescending stairs',690,266,475,245,34);
    foot(s,'The model uses descriptions to connect activities across the two groups');
  }
  // 3. What the dataset actually contains.
  {
    const s=add('The data: wearable signals and activity descriptions',
      'PAMAP2 has nine restored participant identities and 18 activities. This preparation yields 5,146 windows and 378 fixed features. We retain accelerometer and gyroscope signals from hand, chest and ankle at 100 Hz. Each window is 5.21 seconds. Frozen PE text and video vectors have 1,024 dimensions; MPNet text has 768. No neural model is trained. UCI source: https://archive.ics.uci.edu/dataset/231/pamap2+physical+activity+monitoring');
    stat(s,'5,146','sensor windows',80,214,270);stat(s,'378','fixed statistics',390,214,270);
    stat(s,'18','activities',700,214,225);stat(s,'9','participants',1000,214,190);
    line(s,80,430,1110);
    text(s,'Hand, chest and ankle\n5.21-second windows',80,468,500,112,29);
    text(s,'Frozen text and video vectors\nNo neural training',685,468,500,112,29,C.teal);
  }
  // 4. Linear methodology as an editable diagram.
  {
    const s=add('Learn the link using seen activities only',
      'The classifier aligns sensor statistics and repeated class-description vectors. Training-only standardization and PCA are followed by regularized CCA or ridge. CCA finds correlated directions. Test windows and candidate descriptions are mapped into the canonical space, then compared by cosine similarity. The prediction is among only the unseen fold candidates. Three inner pseudo-unseen groups choose settings without outer test labels.');
    text(s,'Sensor statistics',80,220,345,50,31,C.blue,true);
    text(s,'Scale\nSensor PCA',80,300,330,110,32);
    text(s,'Activity descriptions',80,461,370,50,31,C.teal,true);
    text(s,'Description PCA',80,528,345,60,30);
    shape(s,'rightArrow',425,337,95,55,C.rule);
    text(s,'CCA or ridge',565,260,290,65,38,C.navy,true);
    text(s,'Find a shared\nlinear space',565,359,280,120,32);
    shape(s,'rightArrow',875,337,85,55,C.rule);
    text(s,'Choose the\nclosest unseen\ndescription',990,294,220,180,31,C.teal,true);
    foot(s,'Scaling, PCA and tuning exclude outer unseen activities and held-out people');
  }
  // 5. The three prespecified questions.
  {
    const s=add('Three questions guide the experiment',
      'H1 tests whether the sum of squared canonical correlations is unusually large for true activity-description pairs after restricting description PCA to ranks 2, 3 or 5. H2 tests recognition of unseen activities above chance and a fully retuned shuffled-description null. H3 tests tuned regularized/PCA CCA against fixed full-rank minimally regularized CCA using paired grouping differences. H3 changes a family of settings, not just one penalty.');
    for(const [i,id,q,detail] of [
      [0,'H1','Do the two spaces align?','Compare real and shuffled activity-description pairs'],
      [1,'H2','Does the link transfer?','Predict activities excluded from training'],
      [2,'H3','Does regularization help?','Compare tuned CCA with minimal CCA']]){
      const y=205+i*135;text(s,id,82,y,115,60,42,C.teal,true);
      text(s,q,230,y,950,52,34,C.navy,true);text(s,detail,230,y+57,950,50,25,C.gray);
      if(i<2)line(s,230,y+113,940);
    }
  }
  // 6. How testing stays separate from tuning.
  {
    const s=add('We test many fixed activity splits',
      'There are five published folds plus ten random regroupings of the same 18 activities, each with fold sizes 4,4,4,3,3. Thus there are 55 observed folds per source. Primary statistics use the ten random-group means. Every outer fit performs three inner pseudo-unseen groups over a 36-candidate CCA grid. Mean fold chance is (3x1/4 + 2x1/3)/5 = 28.3333%. These regroupings reuse activities and windows, so they are dependent sensitivity cases.');
    stat(s,'5','published folds',85,207,330,C.blue);stat(s,'50','random-group folds',465,207,360,C.blue);stat(s,'28.33%','mean fold chance',865,207,335,C.teal);
    line(s,85,430,1110);
    text(s,'Inside each fit',85,472,450,50,31,C.navy,true);text(s,'Tune only on seen activities',85,533,550,64,29);
    text(s,'At the outer test',710,472,450,50,31,C.navy,true);text(s,'Choose among 3-4 unseen classes',710,533,480,64,29);
    foot(s,'The regroupings reuse the same data. Their variation is not independent replication');
  }
  // 7. H1 main evidence plus all-source outcome coverage.
  {
    const s=add('H1: text descriptions show low-rank alignment',
      'The plot shows MPNet at rank 3: correct pairing is beyond every sampled null statistic. Holm correction uses all nine source/rank combinations. MPNet passes at ranks 2,3,5. PE text passes at ranks 2 and 3, but not 5. PE video passes none at these ranks. H1 is an all-class rank-restricted alignment test and does not itself establish transfer. Backup slide 18 gives all raw/adjusted p-values.');
    image(s,'h1_mpnet_rank3',68,215,715,373);
    table(s,[['Source','Ranks supported'],['MPNet text','2, 3, 5'],['PE text','2, 3'],['PE video','None']],820,235,390,275,[195,195],23);
    text(s,'1,000 shuffled pairings\nper source',840,545,355,65,25,C.gray);
    foot(s,'Example plot: MPNet, 3 description PCs. Corrected threshold: p < 0.05');
  }
  // 8. Primary accuracy. Native chart remains editable.
  {
    const s=add('H2: descriptions help recognize unseen activities',
      'Native chart values are literal audited means across ten random regroupings. They are fractions displayed as percentages. Chance is the equal five-fold average, not 1/18. MPNet is the best observed CCA source, but a separate source-superiority test was not prespecified. The task has only three or four unseen candidates per fold. SD over dependent regroupings is reported in the paper, not shown as an independent-data confidence interval here.');
    chart(s,['PE text','MPNet text','PE video','Chance'],[{name:'Mean unseen accuracy',values:[...DATA.summary.H2.map(r=>r.accuracy),17/60],fill:C.blue}],92,185,1100,410,{title:'Mean unseen-activity accuracy',points:[{idx:0,fill:C.blue},{idx:1,fill:C.rust},{idx:2,fill:C.teal},{idx:3,fill:'#9BA9B4'}]});
    foot(s,'Ten random regroupings. Each test decision has 3-4 unseen candidates');
  }
  // 9. Entire shuffled null, rather than a misleading training-only shuffle.
  {
    const s=add('Correct pairings beat the shuffled-description null',
      'Each distribution uses 1,000 permutations. Each permutation repeats nested selection and all 50 random outer folds. A single permutation reassigns all 18 descriptions consistently across training, validation and unseen candidates, and is shared across sources and folds. Raw p-values are 0.001998 for PE text and 0.000999 for MPNet and video. Holm-adjusted H2 pairing p is 0.002997 for every source. Null predictions are not stored, so independent auditing checks all records plus selected full replays.');
    image(s,'h2_all_sources',68,197,1144,375);
    text(s,'All three sources pass the corrected test',100,577,1080,49,31,C.teal,true,'center');
    foot(s,'Solid line: correct descriptions. Dashed line: chance. Adjusted p about 0.003');
  }
  // 10. Do not turn a raw p-value into a confirmed claim.
  {
    const s=add('H3: the regularization gain remains uncertain',
      'The mean differences between tuned CCA and minimal CCA are +1.94,+3.65,+2.31 percentage points. All corrected p-values exceed 0.05. MPNet raw p=0.027344 becomes Holm p=0.082031. The plot shows every MPNet paired grouping difference, including three negative cases. This is not evidence of equivalence or no effect. The comparison changes PCA, penalties and possibly rho weighting together.');
    table(s,[['Source','Gain (pp)','Adjusted p'],...DATA.summary.H3.map(r=>[{'pe_text':'PE text','mpnet_text':'MPNet','pe_video':'PE video'}[r.source],'+'+(100*r.mean_difference).toFixed(2),r.p_holm.toFixed(3)])],68,223,485,265,[190,140,155],23);
    image(s,'h3_mpnet_differences',588,197,625,390);
    text(s,'Average gains are positive\nEvidence remains inconclusive',80,529,470,75,28,C.rust,true);
    foot(s,'The paired plot is MPNet. Groupings reuse the same activities');
  }
  // 11. Include both simple baselines.
  {
    const s=add('Simple linear baselines remain competitive',
      'All values are means over the same ten random regroupings. CCA, minimal CCA and ridge use identical outer candidate sets. Ridge has its own seen-only inner alpha selection. CCA mean is higher here, but no additional confirmatory CCA-versus-ridge hypothesis was specified. For MPNet: tuned CCA55.46%, minimal51.81%, ridge52.61%.');
    chart(s,DATA.source_labels,[['Tuned CCA','cca',C.teal],['Minimal CCA','minimal',C.blue],['Ridge','ridge','#8F9DA9']].map(([name,key,fill])=>({name,values:DATA.source_keys.map(s=>sourceRow(s).random_summary[key].mean),fill})),80,181,1120,425,{title:'Same folds and candidate sets',legend:true});
    foot(s,'Means across ten random regroupings. Source and ridge rankings are descriptive');
  }
  // 12. Show an inconvenient published result instead of hiding it.
  {
    const s=add('One activity split can reverse the ranking',
      'This is the PE-video source. Published CCA45.37% is below published minimal CCA58.02%. Over random regroupings the means reverse: tuned52.90% versus minimal50.59%. Seen-only tuning can still generalize poorly to a particular unseen grouping. Do not select the favourable split after looking at its result.');
    const pub=sourceRow('pe_video').groups.published,ran=sourceRow('pe_video').random_summary;
    chart(s,['Published grouping','Random-group mean'],[{name:'Tuned CCA',values:[pub.cca,ran.cca.mean],fill:C.teal},{name:'Minimal CCA',values:[pub.minimal,ran.minimal.mean],fill:C.blue}],145,190,990,420,{title:'PE video example',legend:true});
    foot(s,'All published and regrouped results remain in the report, including negative cases');
  }
  // 13. Subject coverage is visible rather than hidden in a footnote.
  {
    const s=add('Held-out people have unequal activity coverage',
      'The main curve is MPNet LOPO: training and tuning exclude the test participant. Planned source means are PE text43.96%, MPNet58.02%, PE video48.05%. Participant109 has only five represented activities and obtains a high score on that narrower coverage. TV and car driving only occur for101, so those activities are absent from training when101 is held out. Six empty test folds are explicit skips. This is not an identical task across participants.');
    image(s,'lopo_mpnet_coverage',80,188,1120,400);
    foot(s,'MPNet LOPO mean: 58.02%. Activity coverage changes the meaning of each score');
  }
  // 14. Average accuracy cannot stand in for class-by-class success.
  {
    const s=add('Good average accuracy hides severe failures',
      'These are per-class MPNet CCA recalls on the published class folds. Standing and car driving0%, cycling3.51%, vacuum95.47%, running97.28%, Nordic98.04%. Each activity has its own fixed three- or four-candidate fold. The result suggests post hoc confusion/hubness diagnosis, not tuning new settings until these test results improve.');
    image(s,'activity_failures',90,190,1110,398);
    foot(s,'MPNet CCA, published folds. Full per-class results are in the backup slides');
  }
  // 15. A separately labelled task, not a misleading head-to-head bar.
  {
    const s=add('Supervised LDA provides a separate reference',
      'Shrinkage LDA learns from the other participants with available labels and predicts among all18 activity labels. It is a different task from restricted unseen-candidate CCA. Mean participant macro accuracy79.21%; pooled class-macro68.48%. Both summarize the same saved predictions differently. Missing classes in training cannot be learned, notably TV/driving for person101. Directly ranking LDA against 3-/4-candidate ZSL would be misleading.');
    stat(s,'79.21%','Mean over participant macro scores',85,221,520,C.blue);
    stat(s,'68.48%','Pooled class-macro score',705,221,480,C.teal);
    line(s,85,442,1110);text(s,'Labels are available during training\nPredictions use all 18 activity labels',85,483,1050,110,32);
    foot(s,'Different aggregation gives different scores. The zero-shot task has different candidates');
  }
  // 16. Include numerical tests, leakage checks and result auditing.
  {
    const s=add('The code and saved evidence have been checked',
      'The17 exact automated checks are listed on slide22 and in tests/test_science.py plus tests/test_results_audit.py. They cover feature count/FFT energy, sensor columns, segmentation/windowing, CCA direct covariance algebra, unrestricted invariance, semantic rank restriction, training-only preprocessing, direct ridge solving and full unseen-vector norms, folds/chance/statistics, macro weighting and rejection of corrupted evidence. Independent audit verified all150000H2 records,3000H1 permutations and495observed model/prediction records, plus LOPO/LDA metrics. Thirty selected deterministic replay checks passed. Replays use the original implementation, not a wholly independent CCA implementation.');
    stat(s,'17','automated checks passed',85,211,480,C.teal);stat(s,'30','deterministic replay checks',710,211,490,C.teal);
    line(s,85,425,1110);
    text(s,'Numerical correctness\nTraining-only transformations\nCorrupted evidence is rejected',85,468,530,133,29);
    text(s,'150,000 null records audited\nAll permutation IDs checked\nSaved metrics recalculated',710,468,500,133,29);
    foot(s,'Selected null fits were replayed. The audit does not independently rerun all null models');
  }
  // 17. Finish with the scientific conclusion and bounded next steps.
  {
    const s=add('What we found and what comes next',
      'The planned course study is complete, including code, fixed experiments, result audit, notebook and21-page report with17figures. Supported: rank-restricted text alignment and transfer above the full pairing null for all three sources. Unconfirmed: a reliable regularized/PCA advantage over minimal CCA after correction. Optional next work is failure diagnosis using saved records, matched participant-held-out baselines, and external validation of a method frozen after PAMAP2 development. No follow-up fits have been run.');
    text(s,'Findings',85,207,475,50,32,C.teal,true);
    text(s,'Useful linear transfer\nMPNet text has the highest observed mean\nRegularization advantage is unconfirmed',85,287,505,205,30);
    text(s,'Optional next work',710,207,485,50,32,C.blue,true);
    text(s,'Explain the failed activities\nMatch the participant-held-out baselines\nValidate on another dataset',710,287,490,205,30);
    foot(s,'Completed: implementation, experiments, independent audit and final report');
  }
  // 18-22. Backup details for questions, without crowding the main story.
  {
    const s=add('Backup: all H1 tests',
      'The H1 statistic is the sum of squared unregularized canonical correlations after description rank restriction. Holm correction covers all nine source/rank tests. A pass is an adjusted p-value below0.05. This table preserves raw p-values, so PE-text rank5 is clearly not a corrected discovery. No H1 result alone validates unseen recognition.',true);
    table(s,[['Source','Rank','Raw p','Adjusted p','Result'],...DATA.summary.H1.map(r=>[{'pe_text':'PE text','mpnet_text':'MPNet text','pe_video':'PE video'}[r.source],String(r.rank),r.p.toFixed(6),r.p_holm.toFixed(6),r.p_holm<.05?'Supported':'Unconfirmed'])],110,198,1060,400,[245,110,225,240,240],21);
    foot(s,'1,000 whole-class pairings per source. Correction covers all nine tests');
  }
  {
    const s=add('Backup: PCA and the CCA invariance check',
      'There are5,146windows and378features, so p is not greater than the raw number of windows. The semantic side has18distinctvectors and centered rank at most17. Sensor covariance numerical rank372; condition number on support4.93e7.32sensorPCs explain78.90%,128explain96.10%. Full-rank unregularized CCA spectra match class-indicator CCA within2.44e-15. This demonstrates why raw full-rank correlations alone cannot test semantic meaning.',true);
    image(s,'sensor_pca',65,226,568,320);image(s,'cca_invariance',650,226,565,320);
    text(s,'378 features, 18 activity vectors',92,555,565,45,27,C.blue,true);
    text(s,'Maximum discrepancy: 2.44 x 10^-15',690,555,510,45,26,C.teal,true);
    foot(s,'PCA shown here describes all classes. Predictive transforms use training classes only');
  }
  {
    const s=add('Backup: every activity and description source',
      'This is published-fold recall for all18activities and all3sources. Each row uses its original fold candidate set, not18-way prediction. It is a descriptive breakdown of the same saved outputs and not a new statistical test. The complete report also gives pooled LOPO class recalls.',true);
    image(s,'full_activity_recalls',103,179,1060,431);
    foot(s,'Published folds, per-class recall (%). Candidate sets are fixed within each fold');
  }
  {
    const s=add('Backup: activity coverage across all people',
      'The heatmap uses actual prepared window counts. TV and car driving appear only in101. Soccer appears in108and109. Participant109 has only5representedactivities. The final report provides exact counts and restored Optional-file participant mappings. This uneven support explains why person means and pooled class means answer different questions.',true);
    image(s,'full_class_coverage',107,179,1050,430);
    foot(s,'Prepared windows. Optional recordings are mapped back to their original participants');
  }
  {
    const s=add('Backup: all 17 automated checks',
      'The labels below map one-to-one to the17actual unittest methods in tests/test_science.py and tests/test_results_audit.py. These tests passed in validation/submission_tests.log. They check algebra and data handling; they do not create independent participants, activities or external validation. All detailed result-audit limits are recorded in reports/final/AUDIT.md.',true);
    for(let i=0;i<DATA.tests.length;i++){
      const col=i<9?0:1,row=i<9?i:i-9,x=78+col*600,y=190+row*45;
      text(s,String(i+1).padStart(2,'0'),x,y,40,35,21,C.teal,true);
      text(s,DATA.tests[i].label,x+48,y,495,39,22,C.navy);
    }
    foot(s,'The original numerical implementation and audited run are unchanged');
  }
  if(pres.slides.items.length!==22)throw new Error('Unexpected slide count');
  await fs.writeFile(path.join(ROOT,'reports/progress_slides/slide_outline.json'),JSON.stringify(content,null,2)+'\n');
  await fs.writeFile(path.join(ROOT,'reports/progress_slides/presenter_notes.md'),content.map(d=>`## ${d.number}. ${d.title}\n\n${d.note}\n`).join('\n'));
  const candidate=path.join(BUILD,'candidate.pptx');
  await (await PresentationFile.exportPptx(pres)).save(candidate);
  const requestedOutput=process.argv.find(arg=>arg.startsWith('--output='));
  const finalPath=requestedOutput?path.resolve(ROOT,requestedOutput.slice(9)):path.join(OUT,'HDDA_Project_Progress.pptx');
  const RUNTIME_PYTHON=process.env.RUNTIME_PYTHON || path.join(os.homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe');
  const result=await finalizePresentation({workspaceDir:ROOT,candidatePath:candidate,finalPath,
    pythonExecutable:RUNTIME_PYTHON,
    integrityValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_package_integrity.py'),
    layoutValidatorPath:path.join(SKILL,'container_tools/inspect_presentation_layout_geometry.py'),
    layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit',
      ...[7,10,18].flatMap(n=>['--require-native-table-slide',String(n)])],
    requiredNativeTableOwnerSlides:[7,10,18],requiredNativeChartOwnerSlides:[8,11,12],
    materializeLiteralChartWorkbooks:true,fontPolicy:{basis:'design',families:[FONT]},
    verifyArtifactToolImport:true,receiptPath:path.join(BUILD,'validation_v3.json')});
  await fs.writeFile(path.join(BUILD,'finalizer_result.json'),JSON.stringify(result,null,2));
  const finalDeck=await PresentationFile.importPptx(await FileBlob.load(finalPath));
  for(let i=0;i<finalDeck.slides.items.length;i++){
    const slide=finalDeck.slides.items[i];const png=await finalDeck.export({slide,format:'png',scale:1});
    await fs.writeFile(path.join(BUILD,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
    console.log('Rendered final slide',i+1);
  }
  console.log(JSON.stringify({finalPath,slideCount:22,mainSlides:17,backupSlides:5,font:FONT,validationReceipt:path.join(BUILD,'validation_v3.json')},null,2));
}
