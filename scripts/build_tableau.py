"""Build a conventional Tableau XML workbook and local-data packaged workbook."""
from pathlib import Path
import csv, xml.etree.ElementTree as ET, zipfile, uuid, copy
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'tableau'; OUT.mkdir(exist_ok=True)
def el(p,tag,attrs=None,txt=None):
    n=ET.SubElement(p,tag,attrs or {})
    if txt is not None:n.text=str(txt)
    return n
def bracket(s): return '['+s+']'
def ident(name): return '{'+str(uuid.uuid5(uuid.NAMESPACE_URL,'retailpulse:'+name)).upper()+'}'
wb=ET.Element('workbook',{'original-version':'18.1','source-build':'2024.2.0 (20242.24.0611.0918)','source-platform':'win','version':'18.1','xmlns:user':'http://www.tableausoftware.com/xml/user'})
el(wb,'preferences')
sources=el(wb,'datasources')
def readnames(file):
    with open(ROOT/'data'/file,encoding='utf8') as f: return next(csv.reader(f))
sales_types={n:('date' if n=='date' else 'string' if n in ['month','quarter','store','region','sku','category'] else 'real' if n in ['revenue','gross_profit'] else 'integer') for n in readnames('sales.csv')}
inv_types={n:('string' if n in ['store','region','sku','category','action'] else 'real' if n=='avg_daily_demand' else 'integer') for n in readnames('inventory.csv')}
calcs={'sales':{'fill_rate':('Fill Rate','SUM([sold_units]) / SUM([requested_units])','p0.0%'),
                 'gross_margin':('Gross Margin','SUM([gross_profit]) / SUM([revenue])','p0.0%'),
                 'stockout_rate':('Stockout Day Rate','SUM([stockout_day]) / COUNT([stockout_day])','p0.0%')},
       'inventory':{'reorder_flag':('Reorder Pairs','IF [action] = "REORDER" THEN 1 ELSE 0 END','n#,##0'),
                    'overstock_flag':('Overstock Pairs','IF [action] = "REVIEW OVERSTOCK" THEN 1 ELSE 0 END','n#,##0')}}
def title(s):return s.replace('_',' ').title()
def col_attrs(n,t):
    a={'caption':title(n),'datatype':t,'name':bracket(n),'role':'dimension' if t in ['string','date'] or n.endswith('_id') or n=='date_key' else 'measure','type':'nominal' if t=='string' or n.endswith('_id') or n=='date_key' else 'ordinal' if t=='date' else 'quantitative'}
    if n in ['revenue','gross_profit']:a['default-format']='c"$"#,##0.00'
    return a
def build_source(key,file,types):
    caption='Daily Sales' if key=='sales' else 'Inventory Snapshot'
    dsname='federated.retailpulse'+key
    ds=el(sources,'datasource',{'caption':caption,'inline':'true','name':dsname,'version':'18.1'})
    connection=el(ds,'connection',{'class':'federated'}); named=el(connection,'named-connections')
    connname='textscan.retailpulse'+key
    nc=el(named,'named-connection',{'caption':file,'name':connname})
    el(nc,'connection',{'class':'textscan','directory':'Data','filename':file,'password':'','server':''})
    rel=el(connection,'relation',{'connection':connname,'name':file,'table':'['+file[:-4]+'#csv]','type':'table'})
    cs=el(rel,'columns',{'character-set':'UTF-8','header':'yes','locale':'en_US','separator':','})
    for i,(name,t) in enumerate(types.items()):el(cs,'column',{'datatype':t,'name':name,'ordinal':str(i)})
    records=el(connection,'metadata-records')
    for i,(name,t) in enumerate(types.items()):
        record=el(records,'metadata-record',{'class':'column'})
        for tag,val in [('remote-name',name),('remote-type',{'string':129,'integer':20,'real':5,'date':7}[t]),('local-name',bracket(name)),('parent-name',bracket(file)),('remote-alias',name),('ordinal',i),('local-type',t),('aggregation','Count' if t in ['string','date'] else 'Sum'),('contains-null','false')]:el(record,tag,txt=val)
    fields={}
    for name,t in types.items(): fields[name]=el(ds,'column',col_attrs(name,t))
    for name,(caption2,formula,fmt) in calcs[key].items():
        a={'caption':caption2,'datatype':'real' if key=='sales' else 'integer','name':bracket(name),'role':'measure','type':'quantitative'}
        if key=='sales':a['default-format']='p0.0%'
        node=el(ds,'column',a);el(node,'calculation',{'class':'tableau','formula':formula});fields[name]=node
    el(ds,'layout',{'dim-ordering':'alphabetic','measure-ordering':'alphabetic','show-structure':'true'})
    return dsname,caption,fields
dsinfo={'sales':build_source('sales','sales.csv',sales_types),'inventory':build_source('inventory','inventory.csv',inv_types)}
sheets=el(wb,'worksheets')
sheet_names=[]
def worksheet(name,key,rows=None,cols=None,mark='Bar',label=None,color=None):
    dsname,caption,fields=dsinfo[key]
    w=el(sheets,'worksheet',{'name':name}); sheet_names.append(name)
    layout=el(w,'layout-options'); tt=el(layout,'title'); ft=el(tt,'formatted-text');el(ft,'run',{'bold':'true','fontcolor':'#203D51','fontsize':'13'},name)
    table=el(w,'table'); view=el(table,'view'); dss=el(view,'datasources');el(dss,'datasource',{'caption':caption,'name':dsname})
    deps=el(view,'datasource-dependencies',{'datasource':dsname})
    result={}
    for n in dict.fromkeys((rows or [])+(cols or [])+([label] if label else [])+([color] if color else [])):
        field=fields[n]; deps.append(copy.deepcopy(field))
        dimension=field.get('role')=='dimension'
        if dimension: deriv='None'; prefix='none'; suffix='nk'; typ='nominal'
        elif key=='sales' and n in calcs['sales']: deriv='User';prefix='usr';suffix='qk';typ='quantitative'
        else: deriv='Sum';prefix='sum';suffix='qk';typ='quantitative'
        instance=f'[{prefix}:{n}:{suffix}]'
        el(deps,'column-instance',{'column':bracket(n),'derivation':deriv,'name':instance,'pivot':'key','type':typ})
        result[n]=bracket(dsname)+'.'+instance
    el(view,'aggregation',{'value':'true'})
    style=el(table,'style')
    panes=el(table,'panes'); pane=el(panes,'pane',{'selection-relaxation-option':'selection-relaxation-allow'}); pv=el(pane,'view');el(pv,'breakdown',{'value':'auto'})
    el(pane,'mark',{'class':mark}); el(pane,'mark-sizing',{'mark-sizing-setting':'marks-scaling-off'})
    if label or color:
        enc=el(pane,'encodings')
        if label:el(enc,'text',{'column':result[label]})
        if color:el(enc,'color',{'column':result[color]})
    pstyle=el(pane,'style');rule=el(pstyle,'style-rule',{'element':'mark'})
    el(rule,'format',{'attr':'color','value':'#167D8D'})
    if mark=='Text':el(rule,'format',{'attr':'mark-labels-show','value':'true'})
    def shelf(keys):
        if not keys:return ''
        return ' / '.join(result[k] for k in keys) if len(keys)==1 else '('+' / '.join(result[k] for k in keys)+')'
    el(table,'rows',txt=shelf(rows));el(table,'cols',txt=shelf(cols));el(w,'simple-id',{'uuid':ident(name)})
    return name
worksheet('Revenue','sales',mark='Text',label='revenue')
worksheet('Gross Profit','sales',mark='Text',label='gross_profit')
worksheet('Fill Rate','sales',mark='Text',label='fill_rate')
worksheet('Gross Margin','sales',mark='Text',label='gross_margin')
worksheet('Monthly Revenue','sales',['revenue'],['month'],'Line')
worksheet('Revenue by Category','sales',['category'],['revenue'],'Bar',color='category')
worksheet('Monthly Service Level','sales',['fill_rate'],['month'],'Line')
worksheet('Lost Units by Store','sales',['store'],['lost_units'],'Bar')
worksheet('Reorder Pairs','inventory',mark='Text',label='reorder_flag')
worksheet('Overstock Pairs','inventory',mark='Text',label='overstock_flag')
worksheet('Recommended Units','inventory',mark='Text',label='recommended_order')
worksheet('Action Count','inventory',['action'],['reorder_flag'],'Bar',color='action') # action volumes visual replaced below
# Use a sum of a row counter rather than reorder-only flag for the distribution.
fields=dsinfo['inventory'][2]
invds=sources.findall('datasource')[1]
pair=el(invds,'column',{'caption':'SKU Store Pair Count','datatype':'integer','name':'[pair_count]','role':'measure','type':'quantitative'})
el(pair,'calculation',{'class':'tableau','formula':'1'});fields['pair_count']=pair
sheets.remove(sheets.findall('worksheet')[-1]);sheet_names.pop()
worksheet('Action Distribution','inventory',['action'],['pair_count'],'Bar',color='action')
worksheet('Order Queue by Store','inventory',['store','sku'],['recommended_order'],'Bar',color='action')
worksheet('Recommended Units by Category','inventory',['category'],['recommended_order'],'Bar')
dashboards=el(wb,'dashboards')
def dashboard(name,key,layout):
    d=el(dashboards,'dashboard',{'name':name});el(d,'style')
    lo=el(d,'layout-options');t=el(lo,'title');ft=el(t,'formatted-text');el(ft,'run',{'bold':'true','fontcolor':'#172F45','fontsize':'20'},name)
    el(d,'size',{'maxheight':'800','minheight':'800','maxwidth':'1280','minwidth':'1280','sizing-mode':'fixed'})
    ds=el(d,'datasources');dsn,cap,_=dsinfo[key];el(ds,'datasource',{'caption':cap,'name':dsn})
    zones=el(d,'zones'); root=el(zones,'zone',{'id':'1','type-v2':'layout-basic','x':'0','y':'0','w':'100000','h':'100000'})
    for i,(sheet,x,y,w,h) in enumerate(layout,2):
        z=el(root,'zone',{'id':str(i),'name':sheet,'x':str(x),'y':str(y),'w':str(w),'h':str(h)})
        zs=el(z,'zone-style')
        for k,v in [('border-color','#DCE6ED'),('border-style','solid'),('border-width','1'),('margin','5')]:el(zs,'format',{'attr':k,'value':v})
    el(d,'simple-id',{'uuid':ident(name)})
dashboard('RetailPulse | Executive Overview','sales',[
('Revenue',1000,1000,24000,16000),('Gross Profit',26000,1000,24000,16000),('Fill Rate',51000,1000,24000,16000),('Gross Margin',76000,1000,23000,16000),
('Monthly Revenue',1000,19000,59000,40000),('Revenue by Category',61000,19000,38000,40000),
('Monthly Service Level',1000,61000,59000,38000),('Lost Units by Store',61000,61000,38000,38000)])
dashboard('RetailPulse | Inventory Action Queue','inventory',[
('Reorder Pairs',1000,1000,32000,16000),('Overstock Pairs',34000,1000,32000,16000),('Recommended Units',67000,1000,32000,16000),
('Action Distribution',1000,19000,35000,35000),('Recommended Units by Category',1000,56000,35000,43000),('Order Queue by Store',38000,19000,61000,80000)])
windows=el(wb,'windows',{'source-height':'30'})
for name in sheet_names:
    window=el(windows,'window',{'class':'worksheet','name':name});el(window,'simple-id',{'uuid':ident('window '+name)})
for d in dashboards:
    name=d.get('name'); win=el(windows,'window',{'class':'dashboard','name':name,'maximized':'true'});el(win,'simple-id',{'uuid':ident('window '+name)})
ET.indent(wb,space='  ')
twb=OUT/'RetailPulse.twb';ET.ElementTree(wb).write(twb,encoding='utf-8',xml_declaration=True)
# Relative Data/<name> location works when extracted. .twbx is ZIP with workbook and local CSV files.
datadir=OUT/'Data';datadir.mkdir(exist_ok=True)
for file in ['sales.csv','inventory.csv']:(datadir/file).write_bytes((ROOT/'data'/file).read_bytes())
with zipfile.ZipFile(OUT/'RetailPulse.twbx','w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    z.write(twb,twb.name)
    for file in ['sales.csv','inventory.csv']:z.write(datadir/file,'Data/'+file)
(OUT/'CALCULATED_FIELDS.md').write_text('# Tableau Calculated Fields\n\n'+''.join('### '+n+'\n```tableau\n'+v[1]+'\n```\n\n' for mm in calcs.values() for n,v in mm.items())+'### SKU Store Pair Count\n```tableau\n1\n```\n')
print('Tableau workbook:',len(sheet_names),'worksheets,',len(dashboards),'dashboards,',len(dsinfo),'CSV data sources.')
