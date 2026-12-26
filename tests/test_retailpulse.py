import unittest,csv,sqlite3,json,zipfile,xml.etree.ElementTree as ET,re,base64,zlib,sys,math,statistics
from collections import defaultdict,Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'; sys.path.insert(0,str(ROOT/'scripts'))
from build_sqlite import load
def read(file):
    with open(DATA/file,encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
class TestRetailPulse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=load(':memory:');cls.baseline=json.loads((DATA/'kpi_baseline.json').read_text())
        cls.inv=read('inventory.csv')
    @classmethod
    def tearDownClass(cls):cls.db.close()
    def test_01_fact_grain(self):
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM fact_sales').fetchone()[0],73000)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM dim_product').fetchone()[0],40)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM dim_store').fetchone()[0],5)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM dim_date').fetchone()[0],365)
        self.assertEqual(self.db.execute('PRAGMA foreign_key_check').fetchall(),[])
    def test_02_inventory_continuity(self):
        self.assertEqual(self.db.execute('''WITH q AS (SELECT *,LAG(closing_units) OVER(PARTITION BY store_id,sku_id ORDER BY date_key) last_close FROM fact_sales)
            SELECT COUNT(*) FROM q WHERE last_close<>opening_units OR closing_units<>opening_units+received_units-sold_units OR lost_units<>requested_units-sold_units''').fetchone()[0],0)
    def test_03_reconcile_tableau_sales(self):
        rows=read('sales.csv')
        self.assertEqual(len(rows),73000)
        self.assertAlmostEqual(sum(round(float(r['revenue'])*100) for r in rows)/100,self.baseline['revenue'],places=2)
        self.assertAlmostEqual(sum(round(float(r['gross_profit'])*100) for r in rows)/100,self.baseline['gross_profit'],places=2)
        s=sum(int(r['sold_units']) for r in rows);d=sum(int(r['requested_units']) for r in rows)
        self.assertAlmostEqual(s/d,self.baseline['fill_rate'],places=10)
    def test_04_kpis_reconcile_sql(self):
        revenue,profit,sold,requested,lost,stockouts=self.db.execute('SELECT SUM(revenue_cents)/100.0,SUM(gross_profit_cents)/100.0,SUM(sold_units),SUM(requested_units),SUM(lost_units),SUM(stockout_day) FROM fact_sales').fetchone()
        for k,v in zip(['revenue','gross_profit','sold_units','requested_units','lost_units','stockout_days'],[revenue,profit,sold,requested,lost,stockouts]):self.assertEqual(self.baseline[k],v)
        self.assertAlmostEqual(sold/requested,self.baseline['fill_rate']);self.assertAlmostEqual(profit/revenue,self.baseline['gross_margin'])
    def test_05_snapshot_reconciliation(self):
        self.assertEqual(len(self.inv),200)
        self.assertEqual(len({(r['store_id'],r['sku_id']) for r in self.inv}),200)
        for r in self.inv:
            x=self.db.execute('SELECT closing_units,on_order_units FROM fact_sales WHERE date_key=20251231 AND store_id=? AND sku_id=?',(r['store_id'],r['sku_id'])).fetchone()
            self.assertEqual(x,(int(r['closing_units']),int(r['on_order_units'])))
    def test_06_reorder_rule(self):
        actions=Counter()
        for r in self.inv:
            def i(k):return int(r[k])
            h=[x[0] for x in self.db.execute('SELECT requested_units FROM fact_sales WHERE store_id=? AND sku_id=? ORDER BY date_key DESC LIMIT 28',(r['store_id'],r['sku_id']))]
            avg=statistics.mean(h);sd=statistics.pstdev(h);ss=math.ceil(1.645*sd*math.sqrt(i('lead_days')))
            pos=i('closing_units')+i('on_order_units')
            rop=math.ceil(avg*i('lead_days'))+ss;target=math.ceil(avg*(i('lead_days')+14))+ss
            action='REORDER' if pos<rop else 'REVIEW OVERSTOCK' if pos>target+math.ceil(avg*14) else 'HOLD'
            qty=math.ceil(max(0,target-pos)/i('moq'))*i('moq') if action=='REORDER' else 0
            self.assertEqual((i('safety_stock'),i('inventory_position'),i('reorder_point'),i('target_units'),i('recommended_order'),r['action']),(ss,pos,rop,target,qty,action))
            actions[action]+=1
        self.assertEqual(actions,Counter({'REORDER':self.baseline['reorder_count'],'HOLD':self.baseline['hold_count'],'REVIEW OVERSTOCK':self.baseline['overstock_count']}))
    def test_07_sql_queries_execute(self):
        sql=(ROOT/'sql/analytics.sql').read_text()
        # Remove line comments; SQL does not use semicolons within literals.
        for query in re.sub(r'--[^\n]*','',sql).split(';'):
            if query.strip(): self.db.execute(query).fetchall()
    def test_08_powerbi_data_embedded(self):
        model=json.loads((ROOT/'powerbi/RetailPulse.SemanticModel/model.bim').read_text())['model']
        mapping={'Store':'dim_store.csv','Product':'dim_product.csv','Calendar':'dim_date.csv','Sales':'fact_sales.csv','Inventory':'inventory.csv'}
        for t in model['tables']:
            expression='\n'.join(t['partitions'][0]['source']['expression'])
            enc=expression.split('Text.Combine({',1)[1].split('}, "")',1)[0]
            raw=zlib.decompress(base64.b64decode(''.join(re.findall(r'"([A-Za-z0-9+/=]+)"',enc))),wbits=-15)
            self.assertEqual(raw,(DATA/mapping[t['name']]).read_bytes())
    def test_09_powerbi_visual_references(self):
        model=json.loads((ROOT/'powerbi/RetailPulse.SemanticModel/model.bim').read_text())['model']
        columns={t['name']:{c['name'] for c in t['columns']} for t in model['tables']}
        measures={t['name']:{m['name'] for m in t.get('measures',[])} for t in model['tables']}
        root=ROOT/'powerbi/RetailPulse.Report/definition/pages'
        pages=json.loads((root/'pages.json').read_text())['pageOrder'];self.assertEqual(len(pages),3)
        for p in pages:
            page=json.loads((root/p/'page.json').read_text())
            for v in (root/p/'visuals').glob('*/visual.json'):
                d=json.loads(v.read_text());pos=d['position']
                self.assertLessEqual(pos['x']+pos['width'],page['width']);self.assertLessEqual(pos['y']+pos['height'],page['height'])
                for role in d['visual']['query']['queryState'].values():
                    for proj in role['projections']:
                        for typ,k in proj['field'].items():
                            t=k['Expression']['SourceRef']['Entity']; self.assertIn(k['Property'],(measures if typ=='Measure' else columns)[t])
        for r in model['relationships']:
            self.assertIn(r['fromColumn'],columns[r['fromTable']]);self.assertIn(r['toColumn'],columns[r['toTable']])
    def test_10_tableau_package_and_references(self):
        with zipfile.ZipFile(ROOT/'tableau/RetailPulse.twbx') as z:
            self.assertIsNone(z.testzip());self.assertEqual(z.read('RetailPulse.twb'),(ROOT/'tableau/RetailPulse.twb').read_bytes())
            for file in ('sales.csv','inventory.csv'): self.assertEqual(z.read('Data/'+file),(DATA/file).read_bytes())
            wb=ET.fromstring(z.read('RetailPulse.twb'))
        source_names={s.get('name') for s in wb.findall('./datasources/datasource')}
        sheets={w.get('name') for w in wb.findall('./worksheets/worksheet')}
        self.assertEqual(len(sheets),14)
        for w in wb.findall('./worksheets/worksheet'):
            for d in w.findall('./table/view/datasource-dependencies'):self.assertIn(d.get('datasource'),source_names)
        for zone in wb.findall('./dashboards/dashboard/zones//zone'):
            if zone.get('name'):self.assertIn(zone.get('name'),sheets)
        self.assertEqual(len(wb.findall('./dashboards/dashboard')),2)
if __name__=='__main__':unittest.main()
