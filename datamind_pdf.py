"""Local PDF summary for Astergrid AI. Does not send data to an LLM."""
from datetime import datetime
from io import BytesIO
from math import isfinite
import re
import numpy as np
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.pdfmetrics import stringWidth

W, H = A4
L, R = 40, W-40
SPAN = R-L
INK, SUB, RULE, PAPER = '#142039','#4F607A','#DCE2ED','#F4F6FB'
VIOLET, TEAL = '#6041C4','#087569'
NORMAL, BOLD = 'Helvetica', 'Helvetica-Bold'

def clean(value):
    s = ' '.join(str(value).split()).replace('₹', 'INR ').replace('−','-')
    return s.encode('cp1252','backslashreplace').decode('cp1252')

def fit(s, width, font, size):
    s = clean(s)
    if stringWidth(s, font, size) <= width:
        return s
    a, b = 0, len(s)
    while a < b:
        k = (a+b+1)//2
        if stringWidth(s[:k]+'...', font, size) <= width:
            a = k
        else:
            b = k-1
    return s[:a].rstrip()+'...'

def fmt(n):
    if not isfinite(float(n)):
        return 'N/A'
    if abs(n) >= 1e7 or 0 < abs(n) < .01:
        return f'{n:.3g}'
    return f'{n:,.2f}'.rstrip('0').rstrip('.')

def percent(r):
    if 0 < r < .0001:
        return '<0.01%'
    if .9999 < r < 1:
        return '>99.99%'
    return f'{r:.2%}'

def make_pdf(df, filename, insights, ml=None):
    if df.empty:
        raise ValueError('The dataset has no rows or columns.')
    out = BytesIO()
    c = Canvas(out, pagesize=A4, pageCompression=1)
    c.setAuthor('Astergrid AI')
    c.setTitle('Dataset report | '+clean(filename)[:140])
    date = datetime.now().astimezone().strftime('%d %b %Y  /  %H:%M %Z')
    def box(x,y,w,h,color,rad=0):
        c.setFillColor(HexColor(color))
        c.roundRect(x,H-y-h,w,h,rad,fill=1,stroke=0)
    def text(x,y,s,size=10,color=INK,bold=False,width=None,right=False):
        font = BOLD if bold else NORMAL
        c.setFont(font,size)
        c.setFillColor(HexColor(color))
        s = fit(s,width,font,size) if width else clean(s)
        (c.drawRightString if right else c.drawString)(x,H-y,s)
    def rule(y):
        box(L,y,SPAN,.65,RULE)
    def head(title,page):
        box(0,0,W,5,VIOLET)
        c.saveState()
        box(L,28,25,25,'#111322',6)
        c.translate(L+12.5,H-40.5)
        c.setFillColor(HexColor('#E2E8FF'))
        for j in (0,2,3,4,5,6,7):
            c.saveState()
            c.rotate(-45*j)
            c.roundRect(-1.65,4.0,3.3,6.5,1.4,fill=1,stroke=0)
            c.restoreState()
        c.setFillColor(HexColor('#A974FF'))
        c.roundRect(3.4,3.4,6,6,1,fill=1,stroke=0)
        c.restoreState()
        text(L+34,46,'Astergrid AI',15,INK,True)
        text(R,44,date,9,SUB,right=True)
        rule(68)
        text(L,111,title,25,INK,True)
        text(L,134,filename,11,VIOLET,True,SPAN)
        rule(792)
        text(L,812,'Astergrid AI   /   Dataset report',9,SUB)
        text(R,812,f'{page}   /   {3 if ml else 2}',9,VIOLET,True,right=True)
    def wrapped(x,y,s,width):
        s = clean(s)
        if stringWidth(s,NORMAL,10) <= width:
            text(x,y,s,10,SUB)
            return
        first = fit(s,width,NORMAL,10)[:-3]
        split = first.rfind(' ')
        k = split if split > len(first)//2 else len(first)
        text(x,y,s[:k],10,SUB)
        text(x,y+14,s[k:].strip(),10,SUB,width=width)
    rows, cols = df.shape
    missing = df.isna().sum()
    missing_total = int(missing.sum())
    duplicates = int(df.duplicated().sum())
    share = 1 - missing_total/(rows*cols)
    items = insights.get('insights',[])
    kinds = {
        'high':('High priority','#B32846','#FDEEF2'),
        'medium':('Medium priority','#9B5409','#FFF3DE'),
        'positive':('Positive',TEAL,'#DFF6EE'),
        'info':('Observation',VIOLET,'#EEE9FC')
    }
    def kind(item):
        key = str(item.get('priority','')).lower()
        return key if key in kinds else 'info'
    items = sorted(items,key=lambda i:['high','medium','positive','info'].index(kind(i)))
    head('Dataset overview',1)
    box(L,157,SPAN,95,INK,12)
    stats = [('Rows',f'{rows:,}'),('Columns',f'{cols:,}'),('Missing cells',f'{missing_total:,}'),('Duplicate rows',f'{duplicates:,}')]
    for i,(label,value) in enumerate(stats):
        x=L+i*SPAN/4
        if i:
            box(x,177,.7,55,'#39455C')
        text(x+14,188,label,10,'#C7D3EE')
        size=min(21,21*(SPAN/4-27)/max(stringWidth(value,BOLD,21),1))
        text(x+14,221,value,size,'#FFFFFF',True)
    text(L,282,'Executive summary',16,INK,True)
    text(R,281,percent(share)+' complete',10,TEAL,True,right=True)
    box(L,293,SPAN,5,RULE,2)
    if share:
        box(L,293,SPAN*share,5,TEAL,min(2,SPAN*share/2))
    # Only add up columns with a recognisable additive meaning.
    totals=[]
    for names in [('revenue','total_revenue','sales_amount','net_sales','sales_revenue'),
                  ('quantity','units_sold','units')]:
        for idx,name in enumerate(df.columns):
            if re.sub(r'[ -]+','_',str(name).strip().lower()) not in names:
                continue
            col=df.iloc[:,idx]
            if not pd.api.types.is_numeric_dtype(col) or pd.api.types.is_bool_dtype(col):
                continue
            v=col.to_numpy(dtype=float,na_value=np.nan)
            v=v[np.isfinite(v)]
            if v.size and isfinite(v.sum()):
                amount = f'{v.sum():,.2f}'.rstrip('0').rstrip('.')
                if len(amount)>22:
                    amount=fmt(v.sum())
                totals.append(f'{name}: {amount} across {v.size:,} numeric entries')
                break
    if totals:
        line='   |   '.join(totals)
    else:
        complete_rows=int(df.notna().all(axis=1).sum())
        line=f'{complete_rows:,} of {rows:,} records have values in every column.'
    text(L,319,line,10.5,INK,True,SPAN)
    if missing_total:
        col=int(np.argmax(missing.to_numpy()))
        action=f'Check {fit(df.columns[col],155,NORMAL,10)} first. It has {int(missing.iloc[col]):,} missing entries.'
    elif duplicates:
        action='Check repeated rows before adding amounts. A repeated row can also represent a separate transaction.'
    elif totals:
        action='Before using these totals, confirm the reporting period and that each row represents a distinct transaction.'
    else:
        action='No missing cells or duplicate rows were found. Check units and unusual values before drawing conclusions.'
    text(L,336,action,9.6,SUB,width=SPAN)
    text(L,367,'Key findings',15,INK,True)
    text(R,366,f'Showing {min(6,len(items))} of {len(items):,} findings',9,SUB,right=True)
    rule(379)
    if not items:
        text(L,405,'No findings were returned for this dataset.',11,SUB)
    for j,item in enumerate(items[:6]):
        y = 379 + 63*j
        tag,fg,bg = kinds[kind(item)]
        box(L,y+10,92,20,bg,6)
        text(L+8,y+23.5,tag,9,fg,True)
        text(L+105,y+24,item.get('title','Finding'),11,INK,True,SPAN-106)
        wrapped(L+105,y+40,item.get('description',''),SPAN-106)
        rule(y+63)
    text(L,778,'Full saved dataset. Dashboard search and priority filters are not applied.',9,SUB)
    c.showPage()
    head('Column analysis',2)
    # Identifier-like field names are excluded from numeric summaries.
    fields = []
    for i, name in enumerate(df.columns):
        s = df.iloc[:,i]
        if pd.api.types.is_bool_dtype(s) or not pd.api.types.is_numeric_dtype(s):
            continue
        if re.search(r'(^id$|[ _-]id$|^id[ _-]|^index$|^unnamed:)',str(name),re.I) or str(name).endswith('ID'):
            continue
        values = s.to_numpy(dtype=float,na_value=np.nan)
        values = values[np.isfinite(values)]
        if values.size:
            fields.append((str(name),values))
        if len(fields)==8:
            break
    text(L,171,'Numeric summary' if fields else 'Column coverage',16,INK,True)
    text(L,190,'Up to 8 numeric fields in source order. Blank and non-finite values are excluded.' if fields else
         'No eligible numeric fields. Showing up to 8 columns in source order.',9.5,SUB)
    box(L,206,SPAN,26,INK,5)
    if fields:
        headers = ['Column','Count','Minimum','Median','Mean','Maximum']
        data = [[n,f'{a.size:,}',fmt(a.min()),fmt(np.median(a)),fmt(a.mean()),fmt(a.max())] for n,a in fields]
        positions = [L+10,L+190,L+268,L+346,L+423,R-10]
        widths = [122,50,72,72,70,75]
    else:
        headers = ['Column','Filled','Missing','Complete']
        positions = [L+10,L+295,L+396,R-10]
        widths = [182,90,90,90]
        data = [[n,f'{rows-int(m):,}',f'{int(m):,}',percent(1-int(m)/rows)] for n,m in list(missing.items())[:8]]
    for k,line in enumerate([headers]+data):
        y = 223+27*k
        if k and k%2:
            box(L,y-17,SPAN,27,PAPER)
        for j,entry in enumerate(line):
            text(positions[j],y,entry,9 if k==0 else 9.5,'#FFFFFF' if not k else INK,k==0 or j==0,widths[j],j>0)
    top = 232+27*len(data)
    rule(top)
    y = top+39
    if fields:
        text(L,y,'Value distributions',16,INK,True)
        text(L,y+18,'The horizontal axis shows values. The vertical axis counts records in each interval.',9.4,SUB)
        plots = fields[:2]
        cw = (SPAN-14*(len(plots)-1))/len(plots)
        height = 705-(y+35)
        for j,(name,a) in enumerate(plots):
            x=L+j*(cw+14)
            top=y+35
            box(x,top,cw,height,PAPER,10)
            text(x+15,top+24,name,12,INK,True,cw-30)
            text(x+15,top+41,f'{a.size:,} values  /  Median {fmt(np.median(a))}',9,SUB,width=cw-30)
            mn,mx=float(a.min()),float(a.max())
            if mn==mx:
                counts=[int(a.size)]
                edges=[mn]
            else:
                bins = min(5,max(3,round(a.size**.5)))
                if isfinite(mx-mn):
                    edges=np.linspace(mn,mx,bins+1)
                else:
                    t=np.arange(bins+1)/bins
                    edges=mn*(1-t)+mx*t
                edges=np.unique(edges)
                counts=np.bincount(np.searchsorted(edges[1:-1],a,side='right'),minlength=len(edges)-1)
            base=top+height-42
            plot_top=top+73
            tick_width=stringWidth(f'{int(max(counts)):,}',NORMAL,8.5)
            x0=x+max(34,20+tick_width)
            x1=x+cw-23
            span=x1-x0
            bar_step=span/len(counts)
            peak=int(max(counts))
            text(x+13,top+60,'Records',8.5,SUB,True)
            for val in sorted(set([0,peak//2,peak])):
                gy=base-(base-plot_top)*val/peak
                box(x0,gy,span,.7,'#A5B3CB' if val==0 else RULE)
                text(x0-6,gy+3,f'{val:,}',8.5,SUB,right=True)
            box(x0,plot_top,.6,base-plot_top,'#A5B3CB')
            for t,count in enumerate(counts):
                h=float(count)/peak*(base-plot_top)
                bx=x0+t*bar_step
                if count:
                    box(bx+3,base-h,bar_step-6,h,[VIOLET,TEAL][j],min(2,h/2))
                label=f'{int(count):,}'
                if stringWidth(label,BOLD,8.5)<bar_step-1:
                    text(bx+(bar_step-stringWidth(label,BOLD,8.5))/2,base-h-4,label,8.5,INK,True)
            # Show readable interval edges; use endpoints if intermediate labels collide.
            labels=[fmt(n) for n in edges]
            if len(set(labels))!=len(edges):
                labels=[f'{n:.8g}' for n in edges]
            short=max(stringWidth(v,NORMAL,8.5) for v in labels)+4 < bar_step
            for t,label in enumerate(labels):
                center=x0+t*bar_step if len(labels)>1 else x0+span/2
                box(center,base,.75,4,'#A5B3CB')
                if short or t in (0,len(labels)-1):
                    label=fit(label,span*.44,NORMAL,8.5)
                    width=stringWidth(label,NORMAL,8.5)
                    pos=max(x+6,min(center-width/2,x+cw-6-width))
                    text(pos,base+16,label,8.5,SUB)
            axis=fit(name,cw-20,BOLD,9)
            text(x+(cw-stringWidth(axis,BOLD,9))/2,base+32,axis,9,SUB,True)
        note='Each bar counts records from its left boundary up to the next one. The final bar includes the maximum. A single bar means all values are equal.'
    else:
        text(L,y,'Completeness by column',16,INK,True)
        for j,(name,m) in enumerate(list(missing.items())[:8]):
            p=1-int(m)/rows
            yy=y+29+25*j
            text(L,yy,name,10,INK,True,160)
            box(L+170,yy-7,260,7,RULE,3)
            if p:
                box(L+170,yy-7,260*p,7,TEAL,min(3,130*p))
            text(R,yy,percent(p),10,INK,True,right=True)
        note='Completeness measures filled cells. It does not check whether the recorded values are correct.'
    box(L,727,SPAN,48,PAPER,7)
    wrapped(L+12,747,note,SPAN-24)
    c.showPage()
    if ml:
        head('Model performance',3)
        problem=str(ml.get('problem_type','')).title() or 'Prediction'
        best=ml.get('best_model') or 'Selected model'
        target=ml.get('target') or ml.get('target_column') or 'Not recorded'
        records=(ml.get('split_info') or {}).get('test_records')
        box(L,154,SPAN,93,INK,11)
        text(L+16,179,problem,10,'#D7DCFD',True,SPAN-40)
        text(L+16,205,best,17,'#FFFFFF',True,SPAN-35)
        text(L+16,229,'Target: '+str(target),10,'#D7DCFD',width=SPAN-176)
        if records is not None:
            text(R-16,229,f'{records} test records',10,'#FFFFFF',True,130,right=True)
        text(L,280,'Held-out test results',15,INK,True)
        def score(v):
            if not isinstance(v,(int,float,np.number)) or isinstance(v,(bool,np.bool_)) or not isfinite(float(v)):
                return 'N/A'
            return f'{float(v):.4f}' if abs(float(v))<1e7 else f'{v:.4g}'
        def grid(y,labels,records):
            box(L,y,SPAN,26,INK,5)
            for i,values in enumerate([labels]+records):
                if i%2:
                    box(L,y+i*26,SPAN,26,PAPER)
                for k,value in enumerate(values):
                    text([L+10,R-131,R-12][k],y+17+i*26,value,9.5,'#FFFFFF' if not i else INK,
                         not i or not k,[255,108,110][k],k>0)
            rule(y+26*(len(records)+1))
        baseline=ml.get('baseline_test_metrics') or {}
        metrics=[]
        for key,val in (ml.get('test_metrics') or {}).items():
            if key in ('confusion_matrix','class_labels') or isinstance(val,(list,dict,tuple,np.ndarray)):
                continue
            label={'r2_score':'R-squared','r2':'R-squared','mae':'MAE','rmse':'RMSE','roc_auc':'ROC AUC'}.get(str(key).lower(),str(key).replace('_',' ').capitalize())
            metrics.append((label,score(val),score(baseline.get(key))))
        grid(294,['Metric','Selected model','Baseline'],metrics[:6] or [('No test metrics','N/A','N/A')])
        text(L,498,'Up to 6 numeric metrics in their original scale. Lower error and higher R-squared or accuracy are better.',9,SUB,width=SPAN)
        text(L,535,'Cross-validation',15,INK,True)
        metric=str(ml.get('selection_metric') or 'Model selection score').replace('_',' ')
        text(R,534,metric,10,VIOLET,True,320,right=True)
        results=[(i.get('model','Model'),score(i.get('cv_mean')),score(i.get('cv_std'))) for i in (ml.get('model_comparison') or []) if isinstance(i,dict)]
        grid(550,['Candidate','Mean score','Std. deviation'],results[:4] or [('No scores recorded','N/A','N/A')])
        text(L,698,'Up to 4 candidates. Validation scores guide model selection. The test set measures the selected model.',9,SUB,width=SPAN)
        warnings=(ml.get('data_info') or {}).get('warnings') or []
        box(L,723,SPAN,52,PAPER,7)
        wrapped(L+12,743,'Training note: '+str(warnings[0]) if warnings else 'These scores apply to the selected dataset and test split. Recheck performance on new records before using the predictions.',SPAN-24)
        c.showPage()
    c.save()
    return out.getvalue()
