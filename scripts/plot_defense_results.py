"""Plot verified defense results. Run check_defense_results.py first."""
from pathlib import Path
import json
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

root=Path(__file__).resolve().parents[1]
out=root/'reports/defense'
data=json.loads((out/'verified_metrics.json').read_text())
raw=root/'results/defense_20261217_4d83e5b2/results'
blue,teal,rust,ink='#245B80','#107A7A','#AF482E','#17314B'
plt.rcParams.update({'font.size':12,'font.family':'DejaVu Sans','axes.spines.top':False,
                     'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,
                     'axes.labelcolor':ink,'text.color':ink,'xtick.color':ink,'ytick.color':ink,
                     'xtick.major.size':0,'ytick.major.size':0,'axes.titleweight':'bold'})
def save(fig,key,caption):
    fig.text(.055,.025,caption,fontsize=10,color='#46586C')
    fig.tight_layout(rect=(.025,.075,.99,.99))
    for ext in ['png','pdf']:
        fig.savefig(out/(key+'.'+ext),dpi=185,facecolor='white')
    plt.close(fig)

pairs=[r for r in csv.DictReader((raw/'pairs.csv').open()) if r['method']=='cca' and r['group']!='published']
fig,ax=plt.subplots(figsize=(10.5,5.6))
x=np.arange(10)
a,b=np.array([[100*float(r[k]) for r in pairs] for k in ('real','alternative')])
ax.vlines(x,a,b,color='#B4C3CF',lw=3)
ax.scatter(x,a,color=blue,s=90,label='Real video',zorder=3)
ax.scatter(x,b,color=teal,marker='D',s=75,label='Rendered skeletons',zorder=3)
for j,d in enumerate(b-a):
    ax.text(j,max(a[j],b[j])+1.2,f'{d:+.1f}',ha='center',color=teal if d>0 else rust,fontweight='bold',fontsize=11)
ax.set(xticks=x,xticklabels=[f'{i:02}' for i in x],ylim=(35,79),xlabel='Activity grouping',ylabel='Mean recall across 18 activities')
ax.yaxis.set_major_formatter(PercentFormatter(100))
ax.set_title('Skeletons scored higher in 8 of 10 groupings',loc='left',pad=14)
ax.grid(axis='y',alpha=.2)
ax.legend(frameon=False,ncol=2,loc='upper left')
save(fig,'paired_recall','Tuned CCA, 3 or 4 choices per test. Numbers show the difference in percentage points. The published split is separate.')

src=['pe_text','pe_video','mpnet_text','sk_filtered']
labels=['PE text','Real video','MPNet text','Rendered skeletons']
fig,ax=plt.subplots(figsize=(10.5,5.6))
for j,(field,label,color) in enumerate([('restricted','3 or 4 unseen labels',teal),('unseen','All 18 labels',rust)]):
    vals=[data['participant'][s+'/cca'][field]*100 for s in src]
    bars=ax.bar(np.arange(4)+(.5-j)*-.34,vals,.32,label=label,color=color)
    ax.bar_label(bars,fmt='%.1f%%',padding=4)
ax.set(xticks=np.arange(4),xticklabels=labels,ylim=(0,80),ylabel='Recall on unseen activities')
ax.yaxis.set_major_formatter(PercentFormatter(100))
ax.set_title('Adding familiar labels made unseen activities harder to recognize',loc='left',pad=13,fontsize=15)
ax.legend(frameon=False,loc='upper left')
ax.grid(axis='y',alpha=.15)
ax.set_axisbelow(True)
save(fig,'held_out_people','Same held-out people and unseen windows. Chance is 27.78% with restricted choices and 5.56% with all 18 labels.')

fig,ax=plt.subplots(figsize=(10.5,7.3))
v=data['by_activity']
changes=sorted([(100*(v['sk_filtered'][k]-x),k) for k,x in v['pe_video'].items()])
values,names=zip(*changes)
bars=ax.barh(names,values,color=[teal if x>0 else rust for x in values],height=.68)
ax.bar_label(bars,fmt='%+.1f',padding=4,fontsize=10)
ax.set(xlim=(-39,53),xlabel='Change in recall with skeletons (percentage points)')
ax.axvline(0,color=ink,lw=.8)
ax.set_title('Skeletons helped on stairs but hurt standing and sitting',loc='left',pad=12,fontsize=15)
save(fig,'activity_changes','Tuned CCA. Each bar compares rendered skeletons with real video for the same activity across ten regroupings.')
