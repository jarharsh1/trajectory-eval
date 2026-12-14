"""Build independent, deterministic S01–S05 counterfactuals from public baseline.
Run: python -m data_generation.inject_scenarios [--scenario S01 ...]
Requires existing populated TechMart database. Never updates public tables.
"""
import argparse
import json
from bisect import bisect_right
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from psycopg import sql
from psycopg.rows import dict_row
from data_generation.config import DatabaseSettings, GenerationSettings, PathSettings
from data_generation.database import get_connection

D = Decimal
ZERO = D(0)
CENT = D('0.01')
IDS = ('S01', 'S02', 'S03', 'S04', 'S05')
COLS = ('transaction_id','customer_id','item_id','centre_id','transaction_date',
        'quantity','unit_price','discount_pct','gross_amount','net_amount',
        'status','channel','payment_method')


def money(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def pct(change, base):
    return round(D(100)*change/base, 4) if base else None


def revenue(rows):
    return sum((r['net_amount'] for r in rows if r['status'] != 'cancelled'), ZERO)


def profit(rows, items):
    return sum((r['net_amount']-r['quantity']*items[r['item_id']]['cost_price']
                for r in rows if r['status'] != 'cancelled'), ZERO)


def grouped(rows, key):
    result = defaultdict(list)
    for r in rows:
        result[r[key]].append(r)
    return result


def closest_prefix(rows, target, value):
    """Deterministic nearest prefix; values must be positive."""
    if target <= 0:
        return []
    running = ZERO
    best = (target, 0)
    for i, row in enumerate(rows, 1):
        v = value(row)
        if v <= 0:
            raise ValueError('Non-positive selection weight')
        running += v
        error = abs(running-target)
        if error < best[0]:
            best = (error, i)
        if running >= target:
            break
    if rows and not best[1]:
        return rows[:1]
    return rows[:best[1]]


def by_value(rows):
    return sorted(rows, key=lambda r: (-r['net_amount'],r['transaction_id']))


def migrate(row, destination):
    return dict(row, centre_id=destination, channel='online',
                payment_method='upi' if row['payment_method']=='cash' else row['payment_method'])


def reprice(row, item=None, quantity=None, discount=None):
    out = dict(row)
    if item is not None:
        out.update(item_id=item['item_id'], unit_price=item['list_price'])
    if quantity is not None:
        out['quantity'] = quantity
    if discount is not None:
        out['discount_pct'] = money(discount)
    out['gross_amount'] = money(out['quantity']*out['unit_price'])
    out['net_amount'] = money(out['gross_amount']*(1-out['discount_pct']/100))
    return out


def cancel(row):
    return dict(row, status='cancelled')


def peers(centres, source, start):
    return [i for i,c in centres.items() if i!=source and
            c['region']==centres[source]['region'] and c['opening_date']<=start]


def s01(rows, eligible, items, centres, start, repeat):
    totals = {i:revenue(rs) for i,rs in grouped(rows,'centre_id').items()}
    groups = defaultdict(lambda: defaultdict(list))
    for r in eligible:
        if r['channel']=='offline' and (r['centre_id'],r['customer_id']) in repeat:
            groups[r['centre_id']][r['customer_id']].append(r)
    candidates=[]
    for source, buyers in groups.items():
        if totals[source]<=0 or not any(totals.get(i,ZERO)>0 for i in peers(centres,source,start)): continue
        ranked=sorted(buyers.values(),key=lambda rs:(-revenue(rs),rs[0]['customer_id']))[:500]
        capacity=sum((revenue(rs) for rs in ranked),ZERO)
        candidates.append((min(capacity/totals[source],D('.25')),capacity,source,ranked))
    if not candidates: raise ValueError('S01: no eligible repeat buyers')
    _,_,source,ranked=max(candidates,key=lambda x:(x[0],x[1],-x[2]))
    chosen=closest_prefix(ranked,totals[source]*D('.25'),revenue)
    selected=[r for rs in chosen for r in rs]
    moved=revenue(selected)
    destination=min((i for i in peers(centres,source,start) if totals.get(i,ZERO)>0),
                    key=lambda i:(abs(moved/totals[i]-D('.30')),i))
    changes=[migrate(r,destination) for r in selected]
    return changes,dict(source_centre_id=source,destination_centre_id=destination,
        customers_migrated=len(chosen),target_source_drop_pct=25,target_destination_gain_pct=30,
        moved_revenue_inr=moved,mechanism='repeat offline buyers migrate to same-region centre online')


def s02(rows, eligible, items, centres, start, repeat):
    totals={i:revenue(rs) for i,rs in grouped(rows,'item_id').items()}
    sales=grouped([r for r in eligible if items[r['item_id']]['category']=='Smartphones'],'item_id')
    options=[]
    for source,rs in sales.items():
        base=totals[source]
        if base<=0 or len(rs)<10: continue
        origin=items[source]
        selected=closest_prefix(by_value(rs),base*D('.40'),lambda r:r['net_amount'])
        lost=revenue(selected)
        for dest,it in items.items():
            if dest==source or it['category']!=origin['category'] or it['subcategory']!=origin['subcategory']: continue
            if it['launch_date']>start or totals.get(dest,ZERO)<=0: continue
            ratio=it['list_price']/origin['list_price']
            if not D('.65')<=ratio<=D('1.35'): continue
            gain=lost*ratio
            score=abs(lost/base-D('.40'))+abs(gain/totals[dest]-D('.55'))
            options.append((score,source,dest,selected))
    if not options: raise ValueError('S02: no suitable comparable smartphone pair')
    _,source,dest,selected=min(options,key=lambda x:(x[0],x[1],x[2]))
    changes=[reprice(r,item=items[dest]) for r in selected]
    return changes,dict(source_item_id=source,destination_item_id=dest,
        target_source_drop_pct=40,target_destination_gain_pct=55,
        mechanism='comparable smartphone substitution at prevailing synthetic list price')


def s03(rows, eligible, items, centres, start, repeat):
    # Increase basket quantity and discount selected sales. Target total centre revenue +18%, GP -12%.
    totals=grouped(rows,'centre_id'); sales=grouped(eligible,'centre_id')
    options=[]
    for centre,rs in sales.items():
        base_rev=revenue(totals[centre]); base_gp=profit(totals[centre],items)
        if base_rev<=0 or base_gp<=0: continue
        rev_gain=base_rev*D('.18'); gp_loss=base_gp*D('.12')
        cost_gain=rev_gain+gp_loss
        # Double quantities on enough eligible sales; cost increase is the extra unit cost.
        cost=lambda r: r['quantity']*items[r['item_id']]['cost_price']
        candidates=sorted(rs,key=lambda r:(-cost(r),r['transaction_id']))
        selected=closest_prefix(candidates,cost_gain,cost)
        extra_cost=sum((cost(r) for r in selected),ZERO)
        if not selected or extra_cost<=0: continue
        # Allocate net uplift proportionally to existing net, then derive a valid discount.
        old_net=revenue(selected)
        multiplier=(old_net+rev_gain)/old_net
        if multiplier>2: continue
        changes=[]
        for r in selected:
            gross=r['gross_amount']*2
            desired=r['net_amount']*multiplier
            discount=100*(1-desired/gross)
            changes.append(reprice(r,quantity=r['quantity']*2,discount=discount))
        new_rev=revenue(changes); new_gp=profit(changes,items)
        actual_rev=new_rev-old_net; actual_gp=new_gp-profit(selected,items)
        score=abs(actual_rev/base_rev-D('.18'))+abs(actual_gp/base_gp+D('.12'))
        options.append((score,centre,changes))
    if not options: raise ValueError('S03: no feasible centre for revenue/profit scenario')
    _,centre,changes=min(options,key=lambda x:(x[0],x[1]))
    return changes,dict(centre_id=centre,target_revenue_gain_pct=18,target_profit_drop_pct=12,
        mechanism='larger baskets with deeper discounts; fixed SKU unit cost')


def s04(rows, eligible, items, centres, start, repeat):
    # Baseline has no order ID or intentional basket affinity. Match same customer/centre within 30 days.
    phones=defaultdict(list); accessories=defaultdict(list)
    for r in eligible:
        key=(r['centre_id'],r['customer_id'])
        category=items[r['item_id']]['category']
        if category=='Smartphones': phones[key].append(r)
        elif category=='Accessories': accessories[key].append(r)
    matched=defaultdict(list)
    for key,rs in accessories.items():
        prior=sorted(phones.get(key,[]),key=lambda r:r['transaction_date'])
        dates=[r['transaction_date'] for r in prior]
        for accessory in rs:
            k=bisect_right(dates,accessory['transaction_date'])-1
            if k>=0 and accessory['transaction_date']-dates[k]<=timedelta(days=30):
                matched[key[0]].append((prior[k],accessory))
    if not matched: raise ValueError('S04: no matched smartphone/accessory purchases')
    centre,pairs=max(matched.items(),key=lambda x:(len(x[1]),-x[0]))
    selected={r['transaction_id']:r for pair in pairs for r in pair}
    changes=[cancel(r) for r in selected.values()]
    return changes,dict(centre_id=centre,matched_pairs=len(pairs),
        matched_customers=len({r['customer_id'] for r in selected.values()}),
        mechanism='cancel paired smartphone and accessory demand within 30 days; unchanged prices',
        limitation='Temporal customer/centre association, not observed basket linkage or causal proof')


def s05(rows, eligible, items, centres, start, repeat):
    totals=grouped(rows,'centre_id'); sales=grouped(eligible,'centre_id')
    # Precompute cheaper substitutes in the same category/subcategory, available throughout window.
    catalog=defaultdict(list)
    for i in items.values():
        if i['launch_date']<=start: catalog[(i['category'],i['subcategory'])].append(i)
    substitute={}
    for ident,it in items.items():
        choices=[x for x in catalog[(it['category'],it['subcategory'])]
                 if D('.45')<=x['list_price']/it['list_price']<=D('.80')]
        if choices: substitute[ident]=min(choices,key=lambda x:(abs(x['list_price']/it['list_price']-D('.65')),x['item_id']))
    options=[]
    for centre,rs in sales.items():
        base=revenue(totals[centre]); destinations=peers(centres,centre,start)
        if base<=0 or not destinations: continue
        dest=min(destinations,key=lambda x:(-revenue(totals.get(x,[])),x))
        target=base*D('.30')
        migration=closest_prefix(by_value([r for r in rs if r['channel']=='offline' and (centre,r['customer_id']) in repeat]),target*D('.45'),lambda r:r['net_amount'])
        if not migration: continue
        used={r['transaction_id'] for r in migration}
        pairs=[]
        for r in rs:
            if r['transaction_id'] not in used and r['item_id'] in substitute:
                new=reprice(r,item=substitute[r['item_id']])
                loss=r['net_amount']-new['net_amount']
                if loss>0: pairs.append((r,new,loss))
        pairs.sort(key=lambda p:(-p[2],p[0]['transaction_id']))
        swaps=closest_prefix(pairs,target*D('.35'),lambda p:p[2])
        if not swaps: continue
        used.update(p[0]['transaction_id'] for p in swaps)
        freq=closest_prefix(by_value([r for r in rs if r['transaction_id'] not in used]),target*D('.20'),lambda r:r['net_amount'])
        if not freq: continue
        losses={'migration':revenue(migration),'substitution':sum((p[2] for p in swaps),ZERO),'frequency':revenue(freq)}
        total_loss=sum(losses.values(),ZERO)
        score=abs(total_loss/base-D('.30'))+sum((abs(losses[k]/total_loss-v) for k,v in [('migration',D('.45')),('substitution',D('.35')),('frequency',D('.20'))]),ZERO)
        changes=[migrate(r,dest) for r in migration]+[p[1] for p in swaps]+[cancel(r) for r in freq]
        options.append((score,centre,dest,changes,losses))
    if not options: raise ValueError('S05: no feasible combined scenario')
    _,centre,dest,changes,losses=min(options,key=lambda x:(x[0],x[1]))
    return changes,dict(centre_id=centre,destination_centre_id=dest,target_revenue_drop_pct=30,
        target_attribution_pct={'migration':45,'substitution':35,'frequency':20},
        attribution_inr=losses,actual_attribution_pct={k:pct(v,sum(losses.values(),ZERO)) for k,v in losses.items()},
        mechanism='disjoint migration, cheaper-product substitution and suppressed purchase frequency')


BUILDERS=dict(zip(IDS,(s01,s02,s03,s04,s05)))


def load_inputs(cur,start,end,prior):
    cur.execute('SELECT * FROM public.items ORDER BY item_id')
    items={r['item_id']:r for r in cur.fetchall()}
    cur.execute('SELECT * FROM public.centres ORDER BY centre_id')
    centres={r['centre_id']:r for r in cur.fetchall()}
    # Only recent six months, not all 1M rows. Preserve exact Decimal money from PostgreSQL.
    cur.execute('''SELECT t.*, NOT EXISTS (
        SELECT 1 FROM public.transactions r WHERE r.customer_id=t.customer_id
          AND r.item_id=t.item_id AND r.status='returned'
        ) AS no_returns FROM public.transactions t
        WHERE t.transaction_date >= %s AND t.transaction_date < %s
        ORDER BY t.transaction_id''',(start,end))
    rows=cur.fetchall()
    eligible=[r for r in rows if r['status']=='completed' and r['no_returns'] and r['net_amount']>0]
    cur.execute('''SELECT DISTINCT centre_id, customer_id FROM public.transactions
        WHERE transaction_date >= %s AND transaction_date < %s
        AND status='completed' AND channel='offline' ''',(prior,start))
    repeat={(r['centre_id'],r['customer_id']) for r in cur.fetchall()}
    return rows,eligible,items,centres,repeat


def totals(cur,schema):
    cur.execute(sql.SQL("""SELECT count(*) AS rows,
        coalesce(sum(net_amount) FILTER (WHERE status IN ('completed','returned')),0) AS revenue
        FROM {}.transactions""").format(sql.Identifier(schema)))
    return cur.fetchone()


def scope_metrics(rows,items,centres,meta):
    result={}
    for k in ('centre_id','source_centre_id','destination_centre_id','source_item_id','destination_item_id'):
        if k not in meta: continue
        ident=meta[k]; column='item_id' if 'item' in k else 'centre_id'
        selected=[r for r in rows if r[column]==ident]
        m={'revenue_inr':revenue(selected),'gross_profit_inr':profit(selected,items),
           'completed_rows':sum(r['status']=='completed' for r in selected),
           'online_revenue_inr':revenue(r for r in selected if r['channel']=='online')}
        if k=='centre_id':
            m['category_revenue_inr']={category:revenue(r for r in selected if items[r['item_id']]['category']==category) for category in ('Smartphones','Accessories')}
        result[k]=m
    return result


def write_report(p,scenario,report):
    p.ground_truth_dir.mkdir(parents=True,exist_ok=True)
    path=p.ground_truth_dir/f'{scenario}.json'
    temp=path.with_suffix('.json.tmp')
    temp.write_text(json.dumps(report,indent=2,default=str),encoding='utf-8')
    temp.replace(path)
    print(f'Ground truth: {path}',flush=True)


def create_scenario(cur,scenario,changes):
    schema=sql.Identifier('scenario_'+scenario.lower()); overlay=sql.Identifier(scenario.lower()+'_overlay')
    cur.execute('CREATE SCHEMA IF NOT EXISTS scenario_admin')
    cur.execute('REVOKE ALL ON SCHEMA scenario_admin FROM PUBLIC')
    cur.execute(sql.SQL('CREATE SCHEMA {}').format(schema))
    cur.execute(sql.SQL('CREATE TABLE scenario_admin.{} (LIKE public.transactions INCLUDING CONSTRAINTS)').format(overlay))
    cur.execute(sql.SQL('ALTER TABLE scenario_admin.{} ADD PRIMARY KEY (transaction_id)').format(overlay))
    for col,table in [('transaction_id','transactions'),('customer_id','customers'),('item_id','items'),('centre_id','centres')]:
        cur.execute(sql.SQL('ALTER TABLE scenario_admin.{} ADD FOREIGN KEY ({}) REFERENCES public.{} ({})').format(overlay,sql.Identifier(col),sql.Identifier(table),sql.Identifier(col)))
    columns=sql.SQL(',').join(map(sql.Identifier,COLS))
    with cur.copy(sql.SQL('COPY scenario_admin.{} ({}) FROM STDIN').format(overlay,columns)) as copy:
        for r in changes: copy.write_row(tuple(r[c] for c in COLS))
    for table in ('customers','items','centres'):
        cur.execute(sql.SQL('CREATE VIEW {}.{} AS SELECT * FROM public.{}').format(schema,sql.Identifier(table),sql.Identifier(table)))
    cur.execute(sql.SQL('''CREATE VIEW {}.transactions AS
        SELECT t.* FROM public.transactions t WHERE NOT EXISTS
        (SELECT 1 FROM scenario_admin.{} d WHERE d.transaction_id=t.transaction_id)
        UNION ALL SELECT * FROM scenario_admin.{}''').format(schema,overlay,overlay))


def run_one(s,p,db,scenario):
    import pandas as pd
    end=s.end_date+timedelta(days=1)
    start=(pd.Timestamp(end)-pd.DateOffset(months=6)).date()
    prior=(pd.Timestamp(start)-pd.DateOffset(months=6)).date()
    schema='scenario_'+scenario.lower()
    with get_connection(db,database=db.postgres_db) as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
            cur.execute("SELECT pg_advisory_xact_lock(hashtext('techmart_scenarios'))")
            cur.execute('SELECT to_regnamespace(%s) IS NOT NULL AS present',(schema,))
            if cur.fetchone()['present']:
                print(f'SKIP {scenario}: {schema} already exists; no overwrite',flush=True)
                return
            baseline=totals(cur,'public')
            if baseline['rows']!=s.num_transactions: raise ValueError('Baseline transaction count differs from config')
            print(f'Building {scenario}: {start} to {s.end_date}',flush=True)
            rows,eligible,items,centres,repeat=load_inputs(cur,start,end,prior)
            changes,meta=BUILDERS[scenario](rows,eligible,items,centres,start,repeat)
            mapping={r['transaction_id']:r for r in changes}
            original={r['transaction_id']:r for r in eligible}
            if not changes or len(mapping)!=len(changes) or not mapping.keys()<=original.keys(): raise ValueError('Invalid or duplicate overlay rows')
            for r in changes:
                old=original[r['transaction_id']]
                if r['customer_id']!=old['customer_id'] or r['transaction_date']!=old['transaction_date']: raise ValueError('Customer/date changed unexpectedly')
                if r['transaction_date'].date()<items[r['item_id']]['launch_date'] or r['transaction_date'].date()<centres[r['centre_id']]['opening_date']: raise ValueError('Temporal violation')
                if r['gross_amount']!=r['quantity']*r['unit_price'] or r['net_amount']!=money(r['gross_amount']*(1-r['discount_pct']/100)): raise ValueError('Money calculation mismatch')
            after=[mapping.get(r['transaction_id'],r) for r in rows]
            before_metrics=scope_metrics(rows,items,centres,meta)
            after_metrics=scope_metrics(after,items,centres,meta)
            delta=revenue(changes)-revenue(original[i] for i in mapping)
            if scenario=='S01' and delta!=0: raise ValueError('Migration must preserve company revenue')
            if scenario=='S03':
                b,a=before_metrics['centre_id'],after_metrics['centre_id']
                if not (a['revenue_inr']>b['revenue_inr'] and a['gross_profit_inr']<b['gross_profit_inr']): raise ValueError('S03 direction not achieved')
            if scenario=='S05':
                b,a=before_metrics['centre_id'],after_metrics['centre_id']
                if b['revenue_inr']-a['revenue_inr']!=sum(meta['attribution_inr'].values(),ZERO): raise ValueError('S05 attribution does not reconcile')
            create_scenario(cur,scenario,changes)
            actual=totals(cur,schema)
            if actual['rows']!=baseline['rows'] or actual['revenue']!=baseline['revenue']+delta: raise ValueError('SQL reconciliation failed')
            if totals(cur,'public')!=baseline: raise ValueError('Public baseline changed')
            report=dict(scenario=scenario,schema=schema,start=str(start),end_exclusive=str(end),changed_rows=len(changes),
                        baseline_company=baseline,scenario_company=actual,company_revenue_change_inr=delta,
                        metadata=meta,before=before_metrics,after=after_metrics,
                        measured_changes_pct={k:{m:pct(after_metrics[k][m]-v,v) for m,v in values.items() if m in ('revenue_inr','gross_profit_inr','completed_rows','online_revenue_inr')} for k,values in before_metrics.items()},
                        comparison='Same six-month period, scenario versus baseline; not YoY',
                        caveats=['Targets are approximate; actual metrics reported.','Only completed sales without any baseline return for that customer/item pair are changed.','Customer segment/status remain baseline snapshot attributes.','Scenario views depend on unchanged public baseline.','Synthetic injected mechanisms, not proof of real-world causality.'])
    print(f'COMMITTED {schema}: {len(changes):,} changed rows; baseline untouched',flush=True)
    print(json.dumps(report,indent=2,default=str),flush=True)
    write_report(p,scenario,report)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario',choices=IDS,nargs='+',help='Default: all enabled scenarios')
    args=parser.parse_args()
    s,p,db=GenerationSettings(),PathSettings(),DatabaseSettings()
    if not s.enable_scenario_injection: raise SystemExit('Scenario injection disabled in config')
    chosen=args.scenario or list(s.enabled_scenarios)
    for scenario in dict.fromkeys(chosen):
        if scenario not in s.enabled_scenarios: raise SystemExit(f'{scenario} disabled in config')
        run_one(s,p,db,scenario)
    print('Scenario pipeline finished.',flush=True)


if __name__=='__main__':
    main()
