"""Run with python -m data_generation.main [--generate-only | --load-only | --direct-load]."""
import argparse
import hashlib
import json
import numpy as np
import pandas as pd
from data_generation.config import GenerationSettings, PathSettings
from data_generation.generate_business_knowledge import get_product_knowledge
from data_generation.generate_data import generate_all, _money
from data_generation.ingestion import ingest, TABLE_COLUMNS


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(s, frames, links):
    c, i, b, t = (frames[k] for k in ('customers','items','centres','transactions'))
    for table, key, count in [('customers','customer_id',s.num_customers),('items','item_id',s.num_items),('centres','centre_id',s.num_centres),('transactions','transaction_id',s.num_transactions)]:
        f = frames[table]
        require(list(f.columns)==TABLE_COLUMNS[table], f'{table}: unexpected columns')
        require(len(f)==count and f[key].is_unique and f[key].notna().all(), f'{table}: count or ID failure')
        required = [col for col in f.columns if col!='mobile_number']
        require(not f[required].isna().any().any(), f'{table}: null required value')
    require(i.category.value_counts().to_dict()==s.category_distribution,'Invalid category counts')
    require(b.region.value_counts().to_dict()==s.regional_distribution,'Invalid regional counts')
    require(c.age.between(18,100).all(),'Invalid age')
    require((i.list_price>0).all() and (i.cost_price>0).all() and (i.cost_price<=i.list_price).all(),'Invalid item price')
    dates = pd.to_datetime(t.transaction_date)
    require(dates.between(pd.Timestamp(s.start_date),pd.Timestamp(s.end_date)+pd.Timedelta(days=1),inclusive='left').all(),'Invalid transaction date')
    for f, key, temporal in [(c,'customer_id','registered_at'),(i,'item_id','launch_date'),(b,'centre_id','opening_date')]:
        require(t[key].isin(f[key]).all(),f'Orphan {key}')
        earliest = pd.to_datetime(t[key].map(f.set_index(key)[temporal]))
        require((dates>=earliest).all(),f'Temporal integrity failed: {key}')
    require(t.status.isin(['completed','returned','cancelled']).all(),'Invalid status')
    require(t.channel.isin(['online','offline']).all(),'Invalid channel')
    require(t.payment_method.isin(['cash','card','upi','net_banking','emi']).all(),'Invalid payment method')
    require(np.where(t.status=='returned',t.quantity<0,t.quantity>0).all(),'Invalid quantity sign')
    require((t.unit_price>0).all() and t.discount_pct.between(0,100).all(),'Invalid unit price or discount')
    gross, net = _money(t.quantity.to_numpy(),np.rint(t.unit_price.to_numpy()*100).astype(np.int64),np.rint(t.discount_pct.to_numpy()*100).astype(np.int64))
    require(np.array_equal(gross,np.rint(t.gross_amount.to_numpy()*100).astype(np.int64)),'Gross arithmetic failed')
    require(np.array_equal(net,np.rint(t.net_amount.to_numpy()*100).astype(np.int64)),'Net arithmetic failed')
    by_id = t.set_index('transaction_id')
    require(len(links)==(t.status=='returned').sum() and links.return_transaction_id.is_unique and links.original_transaction_id.is_unique,'Invalid return links')
    if len(links):
        returns = by_id.loc[links.return_transaction_id].reset_index(drop=True)
        sales = by_id.loc[links.original_transaction_id].reset_index(drop=True)
        require((returns.status=='returned').all() and (sales.status=='completed').all(),'Invalid return status')
        delay = pd.to_datetime(returns.transaction_date)-pd.to_datetime(sales.transaction_date)
        require(delay.between(pd.Timedelta(days=1),pd.Timedelta(days=s.max_return_days)).all(),'Invalid return delay')
        for key in ['customer_id','item_id','centre_id','unit_price','discount_pct','channel','payment_method']:
            require(returns[key].equals(sales[key]),f'Return mismatch {key}')
        for key in ['quantity','gross_amount','net_amount']:
            require(returns[key].equals(-sales[key]),f'Return mismatch {key}')
    report = {'baseline_only':True,'annual':{},'counts':{k:len(v) for k,v in frames.items()},'deferred':['S01-S05 scenario overlays','data quality injection/quarantine','exact retention and spend-share calibration','evaluation question/answer ground truth']}
    prior = None
    for year, target in sorted(s.annual_transaction_targets.items()):
        start = pd.Timestamp(s.start_date)+pd.DateOffset(years=year-1)
        end = start+pd.DateOffset(years=1)
        group = t[(dates>=start)&(dates<end)]
        require(len(group)==target,f'Year {year}: transaction target mismatch')
        good = group[group.status!='cancelled']
        revenue = float(good.net_amount.sum())
        current = set(group.loc[group.status=='completed','customer_id'])
        report['annual'][str(year)] = {'rows':len(group),'net_revenue_inr':round(revenue,2),'revenue_target_inr':s.annual_revenue_targets[year],
            'revenue_target_error_pct':round((revenue/s.annual_revenue_targets[year]-1)*100,3),
            'online_revenue_share':round(float(good.loc[good.channel=='online','net_amount'].sum()/revenue),5) if revenue else None,
            'online_target':s.annual_online_share[year],'completed':int((group.status=='completed').sum()),'returned':int((group.status=='returned').sum()),'cancelled':int((group.status=='cancelled').sum()),
            'active_customers':len(current),'retention_from_prior_year':len(current & prior)/len(prior) if prior else None}
        prior = current
    valid = t[t.status!='cancelled']
    report['high_value_revenue_share'] = float(valid.loc[valid.customer_id.isin(c.loc[c.segment=='high_value','customer_id']),'net_amount'].sum()/valid.net_amount.sum()) if valid.net_amount.sum() else None
    print(json.dumps(report,indent=2),flush=True)
    return report


def checksum(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()


def stage(s, paths, frames, links, report):
    folder = paths.processed_dir / 'baseline_v1'
    folder.mkdir(parents=True,exist_ok=True)
    manifest = folder/'manifest.json'
    manifest.unlink(missing_ok=True)
    hashes = {}
    for name, frame in {**frames,'return_links':links}.items():
        path = folder/f'{name}.parquet'
        tmp = folder/f'{name}.tmp.parquet'
        frame.to_parquet(tmp,index=False,engine='pyarrow')
        tmp.replace(path)
        hashes[path.name]=checksum(path)
    result = {'settings':s.model_dump(mode='json'),'files':hashes,'report':report}
    temp=folder/'manifest.tmp'
    temp.write_text(json.dumps(result,indent=2),encoding='utf-8')
    temp.replace(manifest)
    print(f'Validated Parquet snapshot: {folder}',flush=True)


def read_stage(s, paths):
    folder=paths.processed_dir/'baseline_v1'
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
    require(manifest['settings']==s.model_dump(mode='json'),'Staged settings differ; regenerate first')
    names=[*TABLE_COLUMNS,'return_links']
    for name in names:
        file=folder/f'{name}.parquet'
        require(checksum(file)==manifest['files'][file.name],f'Corrupted staging file: {file}')
    frames={name:pd.read_parquet(folder/f'{name}.parquet',engine='pyarrow') for name in TABLE_COLUMNS}
    links=pd.read_parquet(folder/'return_links.parquet',engine='pyarrow')
    return frames,links


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument('--generate-only',action='store_true')
    modes.add_argument('--load-only',action='store_true')
    modes.add_argument('--direct-load',action='store_true',help='Validate and load in memory without Parquet staging')
    args=parser.parse_args()
    s,p=GenerationSettings(),PathSettings()
    p.create_directories()
    print('BASELINE MODE: scenario and data-quality overlays deferred; no CSV files.',flush=True)
    if args.load_only:
        frames,links=read_stage(s,p)
        validate(s,frames,links)
    else:
        knowledge=get_product_knowledge(s,p)
        frames,links=generate_all(s,knowledge)
        report=validate(s,frames,links)
        if args.direct_load:
            folder = p.processed_dir / 'baseline_direct_v1'
            folder.mkdir(parents=True, exist_ok=True)
            (folder / 'validation_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
            links.to_json(folder / 'return_links.jsonl', orient='records', lines=True)
            print('Direct load: validated DataFrames; Parquet staging skipped.', flush=True)
        else:
            stage(s,p,frames,links,report)
    if not args.generate_only:
        ingest(frames)


if __name__=='__main__':
    main()
