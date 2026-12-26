"""Build editable Power BI PBIP/PBIR source; desktop opening/refresh requires Power BI Desktop."""
from pathlib import Path
import csv,json,base64,zlib,hashlib
ROOT=Path(__file__).resolve().parents[1]; P=ROOT/'powerbi'; REPORT=P/'RetailPulse.Report'; MODEL=P/'RetailPulse.SemanticModel'
NS='https://developer.microsoft.com/json-schemas/fabric/'
D=NS+'item/report/definition/'
def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def uid(s): return hashlib.sha1(s.encode()).hexdigest()[:20]
# Explicit types and imported CSV values embedded as raw DEFLATE to make project independent of local file paths.
# Dimension and fact keys retained in the model; Tableau consumes equivalent flattened CSVs.
specs={
'Store':('dim_store.csv',{'store_id':'int64','store':'string','region':'string'}),
'Product':('dim_product.csv',{'sku_id':'int64','sku':'string','category':'string','price_cents':'int64','cost_cents':'int64','lead_days':'int64','moq':'int64'}),
'Calendar':('dim_date.csv',{'date_key':'int64','date':'dateTime','month':'string','quarter':'string'}),
'Sales':('fact_sales.csv',{k:'int64' for k in 'date_key store_id sku_id opening_units received_units requested_units sold_units lost_units closing_units on_order_units revenue_cents gross_profit_cents stockout_day'.split()}),
'Inventory':('inventory.csv',{k:('string' if k in ['store','region','sku','category','action'] else 'double' if k=='avg_daily_demand' else 'int64') for k in 'date_key store_id sku_id store region sku category lead_days moq closing_units on_order_units avg_daily_demand safety_stock reorder_point inventory_position target_units recommended_order action'.split()})
}
def m_partition(file,types):
    # Raw DEFLATE, same compression used by the Power Query Enter Data pattern.
    raw=(ROOT/'data'/file).read_bytes(); c=zlib.compressobj(9,wbits=-15); encoded=base64.b64encode(c.compress(raw)+c.flush()).decode('ascii')
    chunks=[encoded[i:i+6000] for i in range(0,len(encoded),6000)]
    mtypes={'string':'type text','int64':'Int64.Type','double':'type number','dateTime':'type date'}
    pairs=', '.join('{"'+k+'", '+mtypes[v]+'}' for k,v in types.items())
    return ['let','    Encoded = Text.Combine({'+',\n        '.join('"'+s+'"' for s in chunks)+'}, ""),',
        '    Raw = Binary.Decompress(Binary.FromText(Encoded, BinaryEncoding.Base64), Compression.Deflate),',
        f'    CSV = Csv.Document(Raw, [Delimiter=",", Columns={len(types)}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        '    Headers = Table.PromoteHeaders(CSV, [PromoteAllScalars=true]),',
        '    Typed = Table.TransformColumnTypes(Headers, {'+pairs+'}, "en-US")','in','    Typed']
measures={
'Sales':[
('Revenue','DIVIDE(SUM(Sales[revenue_cents]), 100)','$#,0.00'),
('Gross Profit','DIVIDE(SUM(Sales[gross_profit_cents]), 100)','$#,0.00'),
('Gross Margin %','DIVIDE([Gross Profit], [Revenue])','0.0%'),
('Units Sold','SUM(Sales[sold_units])','#,0'),
('Requested Units','SUM(Sales[requested_units])','#,0'),
('Lost Units','SUM(Sales[lost_units])','#,0'),
('Fill Rate %','DIVIDE([Units Sold], [Requested Units])','0.0%'),
('Stockout Days','SUM(Sales[stockout_day])','#,0'),
('Stockout Day Rate','DIVIDE([Stockout Days], COUNTROWS(Sales))','0.0%'),
('Daily Records','COUNTROWS(Sales)','#,0')],
'Inventory':[
('Closing Units','SUM(Inventory[closing_units])','#,0'),
('On Order','SUM(Inventory[on_order_units])','#,0'),
('Recommended Units','SUM(Inventory[recommended_order])','#,0'),
('SKU Store Pairs','COUNTROWS(Inventory)','#,0'),
('Reorder Pairs','CALCULATE(COUNTROWS(Inventory), Inventory[action] = "REORDER")','#,0'),
('Overstock Pairs','CALCULATE(COUNTROWS(Inventory), Inventory[action] = "REVIEW OVERSTOCK")','#,0')]
}
tables=[]
for name,(file,types) in specs.items():
    cols=[]
    for col,tp in types.items():
        c={'name':col,'dataType':tp,'sourceColumn':col,'summarizeBy':'none'}
        if col.endswith('_id') or col=='date_key' or (name=='Inventory' and col in {'store','region','sku','category'}): c['isHidden']=True
        if col=='date': c['formatString']='yyyy-MM-dd'
        cols.append(c)
    table={'name':name,'columns':cols,'partitions':[{'name':name,'mode':'import','source':{'type':'m','expression':m_partition(file,types)}}]}
    if name in measures: table['measures']=[{'name':n,'expression':e,'formatString':f} for n,e,f in measures[name]]
    tables.append(table)
rels=[]
for fact in ['Sales','Inventory']:
    for dim,key in [('Store','store_id'),('Product','sku_id')]+([('Calendar','date_key')] if fact=='Sales' else []):
        rels.append({'name':fact+'_'+dim,'fromTable':fact,'fromColumn':key,'toTable':dim,'toColumn':key,'crossFilteringBehavior':'oneDirection'})
model={'name':'RetailPulse','compatibilityLevel':1600,'model':{'culture':'en-US','defaultPowerBIDataSourceVersion':'powerBI_V3','sourceQueryCulture':'en-US','tables':tables,'relationships':rels,'annotations':[{'name':'PBI_QueryOrder','value':json.dumps(list(specs))}]}}
write(MODEL/'model.bim',model)
write(MODEL/'definition.pbism',{'$schema':NS+'item/semanticModel/definitionProperties/1.0.0/schema.json','version':'1.0','settings':{}})
write(P/'RetailPulse.pbip',{'$schema':NS+'pbip/pbipProperties/1.0.0/schema.json','version':'1.0','artifacts':[{'report':{'path':'RetailPulse.Report'}}],'settings':{'enableAutoRecovery':True}})
write(REPORT/'definition.pbir',{'$schema':NS+'item/report/definitionProperties/2.0.0/schema.json','version':'4.0','datasetReference':{'byPath':{'path':'../RetailPulse.SemanticModel'}}})
write(REPORT/'definition/version.json',{'version':'2.0.0'})
write(REPORT/'definition/report.json',{'$schema':D+'report/3.2.0/schema.json','themeCollection':{'baseTheme':{'name':'CY24SU10','reportVersionAtImport':{'visual':'2.7.0','page':'2.1.0','report':'3.2.0'},'type':'SharedResources'}}})
def field(table,prop,kind='Column'):
    return {'field':{kind:{'Expression':{'SourceRef':{'Entity':table}},'Property':prop}},'queryRef':table+'.'+prop,'nativeQueryRef':prop,'active':True}
def m(t,m): return field(t,m,'Measure')
def visual(page,label,typ,pos,bindings):
    i=len(list((REPORT/'definition/pages'/page/'visuals').glob('*'))) if (REPORT/'definition/pages'/page/'visuals').exists() else 0
    vid=uid(page+label); x,y,w,h=pos
    o={'$schema':D+'visualContainer/2.7.0/schema.json','name':vid,'position':{'x':x,'y':y,'z':100*i,'width':w,'height':h,'tabOrder':i},
       'visual':{'visualType':typ,'query':{'queryState':{k:{'projections':v} for k,v in bindings.items()}},
       'visualContainerObjects':{'title':[{'properties':{'show':{'expr':{'Literal':{'Value':'true'}}},'text':{'expr':{'Literal':{'Value':"'"+label.replace("'","''")+"'"}}}}}]},'drillFilterOtherVisuals':True}}
    write(REPORT/'definition/pages'/page/'visuals'/vid/'visual.json',o)
def make_page(label,facts):
    p=uid(label); write(REPORT/'definition/pages'/p/'page.json',{'$schema':D+'page/2.1.0/schema.json','name':p,'displayName':label,'displayOption':'FitToPage','width':1280,'height':720})
    for a in facts: visual(p,*a)
    return p
def card(title,t,measure,x): return (title,'card',(x,18,232,110),{'Values':[m(t,measure)]})
def bar(title,typ,xy,col,measure): return (title,typ,xy,{'Category':[col],'Y':[measure]})
def slicer(title,col,x): return (title,'slicer',(x,146,200,122),{'Values':[col]})
pg1=make_page('Executive Overview',[
card('Revenue','Sales','Revenue',16),card('Gross Profit','Sales','Gross Profit',270),card('Gross Margin','Sales','Gross Margin %',524),card('Fill Rate','Sales','Fill Rate %',778),card('Units Sold','Sales','Units Sold',1032),
slicer('Store',field('Store','store'),16),slicer('Category',field('Product','category'),232),slicer('Quarter',field('Calendar','quarter'),448),
bar('Monthly revenue','lineChart',(16,286,720,414),field('Calendar','month'),m('Sales','Revenue')),
bar('Revenue by category','clusteredBarChart',(752,286,512,414),field('Product','category'),m('Sales','Revenue'))])
pg2=make_page('Service Performance',[
card('Fill Rate','Sales','Fill Rate %',16),card('Lost Units','Sales','Lost Units',270),card('Stockout-Day Rate','Sales','Stockout Day Rate',524),card('Stockout Days','Sales','Stockout Days',778),card('Requested Units','Sales','Requested Units',1032),
slicer('Store',field('Store','store'),16),slicer('Category',field('Product','category'),232),slicer('Quarter',field('Calendar','quarter'),448),
bar('Monthly fill rate','lineChart',(16,286,720,414),field('Calendar','month'),m('Sales','Fill Rate %')),
bar('Lost units by store','clusteredBarChart',(752,286,512,414),field('Store','store'),m('Sales','Lost Units'))])
pg3=make_page('Inventory Action Queue',[
card('SKU × Store pairs','Inventory','SKU Store Pairs',16),card('Reorder pairs','Inventory','Reorder Pairs',270),card('Overstock pairs','Inventory','Overstock Pairs',524),card('Recommended units','Inventory','Recommended Units',778),card('Closing units','Inventory','Closing Units',1032),
slicer('Store',field('Store','store'),16),slicer('Category',field('Product','category'),232),slicer('Action',field('Inventory','action'),448),
bar('Action distribution','clusteredBarChart',(16,286,390,414),field('Inventory','action'),m('Inventory','SKU Store Pairs')),
('Dec 31 inventory exception detail','tableEx',(424,286,840,414),{'Values':[field('Store','store'),field('Product','sku'),field('Inventory','action'),field('Inventory','inventory_position'),field('Inventory','reorder_point'),m('Inventory','Recommended Units')]})])
write(REPORT/'definition/pages/pages.json',{'$schema':D+'pagesMetadata/1.0.0/schema.json','pageOrder':[pg1,pg2,pg3],'activePageName':pg1})
# Developer-friendly measure catalog and theme.
(P/'DAX_MEASURES.md').write_text('# DAX Measures\n\n'+''.join('### '+n+' ('+t+')\n```dax\n'+n+' = '+e+'\n```\n\n' for t,mm in measures.items() for n,e,f in mm))
write(P/'RetailPulse.theme.json',{'name':'RetailPulse','dataColors':['#167D8D','#F59E0B','#244566','#C24B51','#7C9D95'],'background':'#F4F7FA','foreground':'#172F45','tableAccent':'#167D8D'})
print('Power BI project:',len(tables),'tables,',len(rels),'relationships,',sum(map(len,measures.values())),'measures, 3 pages.')
