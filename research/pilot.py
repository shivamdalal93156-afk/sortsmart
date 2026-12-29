"""Use python pilot.py paired-audits.csv on a locally verified audit sheet. No uploads."""
import csv,sys
from datetime import date
from decimal import Decimal
def compare(rows):
    windows={}
    batches={}
    receipts=set()
    for r in rows:
        k=r['household_code'].strip()
        t=r['period']
        source=r['evidence_id'].strip()
        if t not in ('before','after') or not k or not source or source in receipts or (k,t) in batches:
            raise ValueError('Use one row per home and period with distinct evidence IDs.')
        receipts.add(source)
        w=date.fromisoformat(r['start']),date.fromisoformat(r['end'])
        if w[0]>w[1] or w[1]>date.today() or windows.setdefault(t,w)!=w:
            raise ValueError('Check period dates and ensure consistent windows.')
        mass,loss=Decimal(r['dry_stream_kg']),Decimal(r['contaminants_kg'])
        if not 0<=loss<=mass or not mass or not mass.is_finite():
            raise ValueError('Require positive audited mass with contaminants between zero and total.')
        batches[k,t]=(mass,loss)
    if len(windows)!=2:raise ValueError('Need both observed periods. No result available.')
    start,end=windows['before']
    first,last=windows['after']
    if first<=end or last-first!=end-start:raise ValueError('Use equal, nonoverlapping periods in sequence.')
    homes={k for k,t in batches}
    if len(batches)!=2*len(homes):raise ValueError('Both periods must include the same households.')
    rates=[]
    for period in ('before','after'):
        mass=sum(batches[h,period][0] for h in homes)
        dirty=sum(batches[h,period][1] for h in homes)
        rates.append(100*dirty/mass)
    return len(homes),*rates,rates[1]-rates[0]
if __name__=='__main__':
    try:
        with open(sys.argv[1],encoding='utf-8-sig') as f:
            count,b,a,change=compare(csv.DictReader(f))
        print(f"Matched homes {count} | Before {b:.2f}% | After {a:.2f}% | Change {change:+.2f} percentage points")
        print('User-supplied audit data. Association only. Check source evidence independently.')
    except (ValueError,KeyError,ArithmeticError,IndexError) as e:sys.exit(str(e))
