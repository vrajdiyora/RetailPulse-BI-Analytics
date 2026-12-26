"""Build a reproducible synthetic retail operations dataset."""
from pathlib import Path
import csv, sqlite3, random, math, statistics, json
from datetime import date,timedelta
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
SEED=2025
STORE_NAMES=['Pittsburgh','Cleveland','Columbus','Buffalo','Harrisburg']
CATEGORIES={'Home essentials':['Storage bins','Dish towels','Cleaning brush','Laundry basket','Bath mat','Shelf organizer','Soap dispenser','Hangers'],
'Kitchen':['Mixing bowl','Water bottle','Travel mug','Cutting board','Food container','Measuring cup','Utensil set','Tea infuser'],
'Office':['Notebook','Pen pack','Desk tray','Folder set','Stapler','Highlighters','File organizer','Planner'],
'Hardware':['Tape measure','Work gloves','Screwdriver set','Cable ties','Utility hooks','Fastener kit','Flashlight','Tool pouch'],
'Seasonal':['Garden gloves','Insulated tumbler','Picnic mat','Outdoor lantern','Plant pot','Gift wrap','Reusable bag','Decorative lights']}
def write_csv(path, rows, fields=None):
    rows=list(rows)
    with open(path,'w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0])); w.writeheader(); w.writerows(rows)
def dictrows(db,query): return [dict(r) for r in db.execute(query)]
def generate():
    rng=random.Random(SEED); DATA.mkdir(exist_ok=True)
    stores=[(i+1,n,'West' if i<3 else 'East') for i,n in enumerate(STORE_NAMES)]
    products=[]
    for category,items in CATEGORIES.items():
        for sku in items:
            i=len(products)+1; price=rng.randrange(599,5999,100)
            products.append((i,sku,category,price,round(price*rng.uniform(.48,.69)),rng.randint(3,10),rng.choice([6,12,24])))
    days=[date(2025,1,1)+timedelta(days=i) for i in range(365)]
    dates=[(int(d.strftime('%Y%m%d')),d.isoformat(),d.strftime('%Y-%m'),f'Q{(d.month-1)//3+1}') for d in days]
    db=sqlite3.connect(':memory:'); db.row_factory=sqlite3.Row
    db.executescript((ROOT/'sql/schema.sql').read_text())
    db.executemany('INSERT INTO dim_store VALUES (?,?,?)',stores)
    db.executemany('INSERT INTO dim_product VALUES (?,?,?,?,?,?,?)',products)
    db.executemany('INSERT INTO dim_date VALUES (?,?,?,?)',dates)
    facts=[]; histories=defaultdict(list)
    for sid,store,region in stores:
        for pid,sku,cat,price,cost,lead,moq in products:
            base=rng.uniform(2,13)*(1+.16*(sid-3))
            opening=round(base*(lead+7)); pending={}
            for i,d in enumerate(days):
                receipts=pending.pop(i,0)
                # Include year-end bulk receipts to exercise the overstock rule.
                if i==364 and (sid*pid)%37==0: receipts+=math.ceil(base*70/moq)*moq
                seasonal=1+.24*math.sin(2*math.pi*(i-50)/365)
                promo=(1.40 if d.month in (11,12) else 1.0)
                weekend=1.25 if d.weekday()>=5 else 1.0
                demand=max(0,round(rng.gauss(base*seasonal*promo*weekend, max(1,base*.34))))
                sold=min(demand,opening+receipts); lost=demand-sold
                close=opening+receipts-sold
                # Apply the baseline replenishment rule using a fixed supplier lead time.
                if close+sum(pending.values()) < base*lead*.72:
                    qty=math.ceil(max(0,base*(lead+10)-close-sum(pending.values()))/moq)*moq
                    pending[i+lead]=pending.get(i+lead,0)+qty
                on_order=sum(pending.values()); transaction_price=round(price*(.9 if d.month==11 else 1))
                facts.append((int(d.strftime('%Y%m%d')),sid,pid,opening,receipts,demand,sold,lost,close,on_order,sold*transaction_price,sold*(transaction_price-cost),int(lost>0)))
                histories[(sid,pid)].append(demand); opening=close
    db.executemany('INSERT INTO fact_sales VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',facts); db.commit()
    for t in ('dim_date','dim_store','dim_product','fact_sales'):
        write_csv(DATA/(t+'.csv'),dictrows(db,'SELECT * FROM '+t+' ORDER BY 1,2'))
    # Flat reporting source for Tableau (same underlying fact and dimensions as Power BI)
    sales=dictrows(db,'''SELECT d.date,d.month,d.quarter,s.store,s.region,p.sku,p.category,f.requested_units,f.sold_units,f.lost_units,f.stockout_day,
    f.revenue_cents/100.0 revenue,f.gross_profit_cents/100.0 gross_profit FROM fact_sales f JOIN dim_date d USING(date_key) JOIN dim_store s USING(store_id) JOIN dim_product p USING(sku_id) ORDER BY d.date,s.store,p.sku''')
    write_csv(DATA/'sales.csv',sales)
    snapshot=[]
    for r in dictrows(db,'''SELECT f.date_key,f.store_id,f.sku_id,s.store,s.region,p.sku,p.category,p.lead_days,p.moq,f.closing_units,f.on_order_units
        FROM fact_sales f JOIN dim_store s USING(store_id) JOIN dim_product p USING(sku_id) WHERE date_key=(SELECT MAX(date_key) FROM fact_sales) ORDER BY store_id,sku_id'''):
        h=histories[r['store_id'],r['sku_id']][-28:]; avg=statistics.mean(h); sd=statistics.pstdev(h)
        lead=r['lead_days']; moq=r['moq']; ss=math.ceil(1.645*sd*math.sqrt(lead)); rop=math.ceil(avg*lead)+ss
        pos=r['closing_units']+r['on_order_units']; target=math.ceil(avg*(lead+14))+ss
        status='REORDER' if pos<rop else ('REVIEW OVERSTOCK' if pos>target+math.ceil(avg*14) else 'HOLD')
        qty=math.ceil(max(0,target-pos)/moq)*moq if status=='REORDER' else 0
        snapshot.append({**r,'avg_daily_demand':round(avg,4),'safety_stock':ss,'reorder_point':rop,'inventory_position':pos,'target_units':target,'recommended_order':qty,'action':status})
    write_csv(DATA/'inventory.csv',snapshot)
    totals=dict(db.execute('''SELECT COUNT(*) records,SUM(revenue_cents)/100.0 revenue,SUM(gross_profit_cents)/100.0 gross_profit,
        SUM(sold_units) sold_units,SUM(requested_units) requested_units,SUM(lost_units) lost_units,SUM(stockout_day) stockout_days FROM fact_sales''').fetchone())
    totals.update(fill_rate=totals['sold_units']/totals['requested_units'],stockout_day_rate=totals['stockout_days']/totals['records'],gross_margin=totals['gross_profit']/totals['revenue'],snapshot_rows=len(snapshot),reorder_count=sum(r['action']=='REORDER' for r in snapshot),hold_count=sum(r['action']=='HOLD' for r in snapshot),overstock_count=sum(r['action']=='REVIEW OVERSTOCK' for r in snapshot),recommended_units=sum(r['recommended_order'] for r in snapshot))
    (DATA/'kpi_baseline.json').write_text(json.dumps(totals,indent=2)+'\n')
    print(json.dumps(totals,indent=2)); db.close()
if __name__=='__main__': generate()
