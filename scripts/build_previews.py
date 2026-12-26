"""Render analytical previews from the project dataset."""
from pathlib import Path
import csv,json,collections
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter,PercentFormatter,MaxNLocator
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; D=ROOT/'data'; OUT=ROOT/'previews'; OUT.mkdir(exist_ok=True)
with open(D/'sales.csv',encoding='utf8') as f: sales=list(csv.DictReader(f))
with open(D/'inventory.csv',encoding='utf8') as f: inv=list(csv.DictReader(f))
k=json.loads((D/'kpi_baseline.json').read_text())
navy='#19344C'; teal='#167D8D'; light='#F0F5F7'; gold='#D89427'; red='#B84B59'; gray='#5C7487'
plt.rcParams.update({'font.family':'DejaVu Sans','axes.titleweight':'bold','axes.titlesize':13,'text.color':navy,'axes.labelcolor':gray,'xtick.color':gray,'ytick.color':gray,'font.size':10})
def setup(title,subtitle,labels,vals):
    f=plt.figure(figsize=(14,8),facecolor=light)
    f.text(.045,.943,'RetailPulse',fontsize=13,color=teal,fontweight='bold')
    f.text(.045,.888,title,fontsize=26,fontweight='bold')
    f.text(.045,.852,subtitle,fontsize=10,color=gray)
    n=len(vals)
    for i,(l,v) in enumerate(zip(labels,vals)):
        ax=f.add_axes([.045+i*.91/n,.690,.91/n-.012,.125],facecolor='white')
        for spine in ax.spines.values():spine.set_visible(False)
        ax.set_xticks([]);ax.set_yticks([])
        ax.text(.06,.68,l,color=gray,fontsize=10,transform=ax.transAxes)
        ax.text(.06,.20,v,color=navy,fontweight='bold',fontsize=20,transform=ax.transAxes)
    f.text(.045,.025,'Synthetic retail data • Analytical preview',fontsize=9,color=gray)
    return f
def chart(f,rect,title):
    ax=f.add_axes(rect,facecolor='white')
    ax.set_title(title,loc='left',pad=13)
    ax.spines[['right','top','left']].set_visible(False)
    ax.spines['bottom'].set_color('#D8E2E8')
    ax.grid(axis='y',color='#E5EEF1',lw=.8);ax.set_axisbelow(True)
    ax.tick_params(length=0)
    return ax
f=setup('Executive overview','January–December 2025  |  5 stores  ·  40 products',['Revenue','Gross profit','Gross margin','Demand fill rate'],[f"${k['revenue']/1e6:.2f}M",f"${k['gross_profit']/1e6:.2f}M",f"{k['gross_margin']:.1%}",f"{k['fill_rate']:.1%}"])
month=collections.defaultdict(float);cat=collections.defaultdict(float);served=collections.defaultdict(lambda:[0,0]);loss=collections.defaultdict(int)
for r in sales:
    month[r['month']]+=float(r['revenue']);cat[r['category']]+=float(r['revenue']);served[r['month']][0]+=int(r['sold_units']);served[r['month']][1]+=int(r['requested_units']);loss[r['store']]+=int(r['lost_units'])
months=sorted(month);ml=[m[-2:] for m in months]
a=chart(f,[.07,.41,.49,.225],'Monthly revenue'); x=np.arange(12); a.plot(x,[month[m]/1e6 for m in months],color=teal,lw=2.8,marker='o',ms=4);a.fill_between(x,[month[m]/1e6 for m in months],alpha=.12,color=teal);a.set_xticks(x,ml);a.yaxis.set_major_formatter(FuncFormatter(lambda x,_:f'${x:.1f}M'))
a=chart(f,[.68,.41,.26,.225],'Revenue by category');names=sorted(cat,key=cat.get);a.barh(names,[cat[n]/1e6 for n in names],color=teal,height=.57);a.xaxis.set_major_locator(MaxNLocator(integer=True));a.xaxis.set_major_formatter(FuncFormatter(lambda x,_:f'${x:.0f}M'));a.grid(axis='x',color='#E5EEF1');a.grid(axis='y',visible=False)
a=chart(f,[.07,.10,.49,.22],'Monthly demand fill rate');a.plot(x,[served[m][0]/served[m][1] for m in months],color=teal,lw=2.8,marker='o',ms=4);a.yaxis.set_major_formatter(PercentFormatter(1));a.set_xticks(x,ml);a.set_ylim(.65,1)
a=chart(f,[.68,.10,.26,.22],'Lost units by store');names=sorted(loss,key=loss.get);a.barh(names,[loss[n] for n in names],color=gold,height=.57);a.xaxis.set_major_formatter(FuncFormatter(lambda x,_:f'{x/1000:.0f}k'));a.grid(axis='y',visible=False)
f.savefig(OUT/'executive_preview.png',dpi=150,bbox_inches='tight',pad_inches=.25);plt.close(f)
f=setup('Inventory action queue','Year-end snapshot  |  Dec 31, 2025  ·  200 store/SKU pairs',['Reorder pairs','Hold pairs','Review overstock','Suggested units'],[str(k['reorder_count']),str(k['hold_count']),str(k['overstock_count']),f"{k['recommended_units']:,}"])
a=chart(f,[.075,.40,.30,.235],'Action distribution'); names=['Hold','Reorder','Overstock review']; counts=[k['hold_count'],k['reorder_count'],k['overstock_count']]
bars=a.barh(names,counts,color=[teal,gold,red],height=.5);a.bar_label(bars,padding=4,fontsize=10);a.set_xlim(0,145);a.grid(axis='y',visible=False)
orders=collections.defaultdict(int)
for r in inv:orders[r['category']]+=int(r['recommended_order'])
a=chart(f,[.075,.10,.30,.22],'Suggested units by category');names=sorted(orders,key=orders.get);a.barh(names,[orders[n] for n in names],color=teal,height=.55);a.grid(axis='y',visible=False)
a=f.add_axes([.43,.095,.52,.54],facecolor='white');a.set_axis_off();a.set_title('Priority reorder queue  |  top 9 by quantity',loc='left',pad=16)
top=sorted([r for r in inv if r['action']=='REORDER'],key=lambda r:int(r['recommended_order']),reverse=True)[:9]
rows=[[r['store'],r['sku'],r['inventory_position'],r['reorder_point'],r['recommended_order']] for r in top]
table=a.table(cellText=rows,colLabels=['Store','SKU','Position','Reorder pt','Order qty'],cellLoc='left',colLoc='left',bbox=[0,.03,1,.93],colWidths=[.19,.33,.15,.16,.17]);table.auto_set_font_size(False);table.set_fontsize(10)
for (i,j),cell in table.get_celld().items():
    cell.set_edgecolor('#FFFFFF')
    cell.set_facecolor(navy if i==0 else '#F0F5F7' if i%2==0 else 'white')
    cell.set_text_props(color='white' if i==0 else navy,weight='bold' if i==0 or j==4 else 'normal')
f.savefig(OUT/'inventory_preview.png',dpi=150,bbox_inches='tight',pad_inches=.25);plt.close(f)
print('Preview images saved.')
