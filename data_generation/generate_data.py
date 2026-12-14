"""Deterministic baseline synthetic data. Currency math uses integer paise."""
import numpy as np
import pandas as pd
from faker import Faker
from data_generation.config import GenerationSettings
from data_generation.knowledge_schemas import ProductKnowledge

LOCATIONS = {
    'North': [('Delhi','Dwarka'),('Noida','Sector 18'),('Chandigarh','Sector 17'),('Jaipur','Malviya Nagar')],
    'South': [('Bengaluru','Whitefield'),('Chennai','T Nagar'),('Hyderabad','Gachibowli'),('Kochi','Edappally')],
    'West': [('Mumbai','Andheri'),('Pune','Hinjewadi'),('Ahmedabad','Navrangpura'),('Surat','Adajan')],
    'East': [('Kolkata','Salt Lake'),('Patna','Boring Road'),('Bhubaneswar','Patia')],
    'Central': [('Indore','Vijay Nagar'),('Bhopal','MP Nagar'),('Raipur','Pandri')],
}


def generate_items(s: GenerationSettings, knowledge: ProductKnowledge):
    rng = np.random.default_rng(s.random_seed + 101)
    categories = {c.category: c.products for c in knowledge.categories}
    if len(categories) != len(knowledge.categories) or set(categories) != set(s.category_distribution):
        raise ValueError('Knowledge categories do not match settings')
    start = pd.Timestamp(s.start_date)
    total_days = (pd.Timestamp(s.end_date) - start).days
    rows, popularity = [], []
    for category, count in s.category_distribution.items():
        templates = categories[category]
        # Round-robin allocation ensures diversity; weighted sampling happens in transactions.
        for i in range(count):
            p = templates[i % len(templates)]
            price = int(round(rng.uniform(p.min_price, p.max_price) * 100))
            cost = max(1, int(round(price * (1 - rng.uniform(p.min_margin_pct, p.max_margin_pct) / 100))))
            offset = int(rng.integers(-730, 1)) if rng.random() < .8 else int(rng.integers(0, total_days + 1))
            ident = len(rows) + 1
            rows.append((ident, f'{p.product_name} TM-{ident:04d}', category, p.subcategory, p.brand,
                         price / 100, cost / 100, (start + pd.Timedelta(days=offset)).date(), True))
            popularity.append(p.popularity_score * rng.lognormal(0, .6))
    return pd.DataFrame(rows, columns=['item_id','item_name','category','subcategory','brand','list_price','cost_price','launch_date','is_active']), np.array(popularity)


def generate_centres(s: GenerationSettings):
    rng = np.random.default_rng(s.random_seed + 102)
    rows = []
    for region, count in s.regional_distribution.items():
        locs = LOCATIONS[region]
        for i in range(count):
            city, area = locs[i % len(locs)]
            ident = len(rows) + 1
            opened = pd.Timestamp(s.start_date) - pd.Timedelta(days=int(rng.integers(1, 1461)))
            rows.append((ident, f'TechMart {city} {area} {ident:02d}', area, city, region, s.country, opened.date()))
    return pd.DataFrame(rows, columns=['centre_id','centre_name','area','city','region','country','opening_date'])


def generate_customers(s: GenerationSettings, centres: pd.DataFrame):
    rng = np.random.default_rng(s.random_seed + 103)
    fake = Faker('en_IN')
    fake.seed_instance(s.random_seed + 103)
    n = s.num_customers
    genders = rng.choice(['Male','Female'], n, p=[.51,.49])
    names = [fake.name_male() if g == 'Male' else fake.name_female() for g in genders]
    home = rng.integers(0, len(centres), n)
    dates = pd.Timestamp(s.start_date) + pd.to_timedelta(rng.integers(-1095, (s.end_date-s.start_date).days + 1, n), unit='D')
    # All customers have a synthetic identity. Null phones avoid accidental real contact numbers.
    premium = rng.permutation(n) < round(n * s.high_value_customer_share)
    df = pd.DataFrame({'customer_id':np.arange(1,n+1),'customer_name':names,'mobile_number':None,
        'gender':genders,'age':np.clip(np.rint(rng.normal(36,12,n)),18,90).astype(int),
        'city':centres.city.to_numpy()[home],'country':s.country,'registered_at':dates.date,
        'segment':'unclassified','status':'inactive'})
    return df, home, premium


def _day_offsets(series, start):
    return (pd.to_datetime(series) - start).dt.days.to_numpy()


def _money(quantity, price, discount):
    gross = quantity.astype(np.int64) * price
    # PostgreSQL ROUND(numeric, 2) rounds ties away from zero.
    net = np.sign(gross) * ((np.abs(gross) * (10000 - discount) + 5000) // 10000)
    return gross, net


def generate_transactions(s, items, centres, customers, popularity, home, premium):
    rng = np.random.default_rng(s.random_seed + 104)
    start = pd.Timestamp(s.start_date)
    registered = _day_offsets(customers.registered_at, start)
    launched = _day_offsets(items.launch_date, start)
    price = np.rint(items.list_price.to_numpy()*100).astype(np.int64)
    high_share = s.high_value_customer_share
    target_share = s.high_value_revenue_share
    weights = np.where(premium, target_share/high_share, (1-target_share)/(1-high_share))
    customer_order = np.argsort(registered)
    cum_weights = np.cumsum(weights[customer_order])
    frames, links = [], []
    next_id = 1
    # Share is an approximate spend proxy; actual spend and segment are computed after generation.
    for year, total in sorted(s.annual_transaction_targets.items()):
        begin = start + pd.DateOffset(years=year-1)
        end = start + pd.DateOffset(years=year)
        days = pd.date_range(begin, end-pd.Timedelta(days=1), freq='D')
        offsets = (days-start).days.to_numpy()
        daily_weights = np.array([s.monthly_demand_weights[d.month] for d in days], dtype=float)
        n_cancel = round(total*s.cancellation_rate)
        n_return = round((total-n_cancel)*s.return_rate/(1+s.return_rate))
        n_sale = total-n_cancel-n_return
        if n_sale <= 0 or n_return > n_sale:
            raise ValueError('Infeasible status counts')
        n = n_sale+n_cancel
        counts = rng.multinomial(n, daily_weights/daily_weights.sum())
        tx_day = np.repeat(offsets, counts)
        ci = np.empty(n, dtype=int); ii = np.empty(n, dtype=int)
        # Approximate target annual basket value with a popularity-weighted price tilt.
        desired_price = s.annual_revenue_targets[year]*100 / max(1,n_sale-n_return) / (1.12*.94)
        scaled = price / max(1, desired_price)
        lo, hi = -15., 15.
        for _ in range(32):
            mid = (lo+hi)/2
            w = popularity*np.exp(np.clip(mid*(scaled-1),-50,50))
            mean = np.dot(w,price)/w.sum()
            if mean < desired_price: lo = mid
            else: hi = mid
        item_weights = popularity*np.exp(np.clip(((lo+hi)/2)*(scaled-1),-50,50))
        pos = 0
        for day, count in zip(offsets,counts):
            if count == 0: continue
            k = np.searchsorted(registered[customer_order], day, side='right')
            available = np.flatnonzero(launched <= day)
            if k == 0 or len(available) == 0: raise ValueError('No eligible customers or items')
            ci[pos:pos+count] = customer_order[np.searchsorted(cum_weights[:k],rng.random(count)*cum_weights[k-1],side='right')]
            w = item_weights[available]
            ii[pos:pos+count] = rng.choice(available,count,p=w/w.sum())
            pos += count
        channel = np.where(rng.random(n)<s.annual_online_share[year], 'online','offline')
        centre = home[ci].copy()
        online = channel=='online'
        centre[online] = rng.integers(0,len(centres),online.sum())
        qty = rng.choice([1,2,3],n,p=[.89,.10,.01])
        discount = rng.choice([0,300,500,1000,1500,2000],n,p=[.25,.15,.25,.20,.10,.05]).astype(np.int64)
        gross, net = _money(qty,price[ii],discount)
        status = np.full(n,'completed',dtype='U9')
        status[rng.choice(n,n_cancel,replace=False)] = 'cancelled'
        timestamp = start + pd.to_timedelta(tx_day,unit='D') + pd.to_timedelta(rng.integers(9*3600,22*3600,n),unit='s')
        payment = rng.choice(['upi','card','cash','net_banking','emi'],n,p=[.5,.25,.13,.07,.05])
        cash_online = online & (payment=='cash'); payment[cash_online]='upi'
        frame = pd.DataFrame({'transaction_id':np.arange(next_id,next_id+n), 'customer_id':ci+1,'item_id':ii+1,'centre_id':centre+1,
            'transaction_date':timestamp,'quantity':qty,'unit_price':price[ii]/100,'discount_pct':discount/100,
            'gross_amount':gross/100,'net_amount':net/100,'status':status,'channel':channel,'payment_method':payment})
        # Return a unique completed sale, no later than max_return_days and inside the same business year.
        if n_return:
            end_offset = (end-start).days-1
            eligible = np.flatnonzero((status=='completed') & (tx_day<end_offset))
            if len(eligible)<n_return: raise ValueError('Insufficient eligible completed sales')
            chosen = rng.choice(eligible,n_return,replace=False)
            returned = frame.iloc[chosen].copy().reset_index(drop=True)
            new_ids = np.arange(next_id+n,next_id+total)
            links.append(pd.DataFrame({'return_transaction_id':new_ids,'original_transaction_id':returned.transaction_id.to_numpy()}))
            returned['transaction_id'] = new_ids
            delay = rng.integers(1,np.minimum(s.max_return_days,end_offset-tx_day[chosen])+1)
            returned['transaction_date'] += pd.to_timedelta(delay,unit='D')
            for col in ('quantity','gross_amount','net_amount'): returned[col] = -returned[col]
            returned['status']='returned'
            frame = pd.concat([frame,returned],ignore_index=True)
        frames.append(frame)
        next_id += total
        print(f'Generated business year {year}: {len(frame):,} rows',flush=True)
    tx = pd.concat(frames,ignore_index=True).sort_values(['transaction_date','transaction_id']).reset_index(drop=True)
    links = pd.concat(links,ignore_index=True) if links else pd.DataFrame(columns=['return_transaction_id','original_transaction_id'])
    # Derive customer status and value segment from realized transactions, not from generation assumptions.
    valid = tx[tx.status!='cancelled']
    spend = valid.groupby('customer_id').net_amount.sum().sort_values(ascending=False)
    last = tx[tx.status=='completed'].groupby('customer_id').transaction_date.max()
    customers['segment'] = np.where(customers.customer_id.isin(spend.head(round(s.num_customers*high_share)).index),'high_value','regular')
    cutoff = pd.Timestamp(s.end_date)-pd.Timedelta(days=s.churn_threshold_days)
    customers['status'] = np.where(customers.customer_id.isin(last[last>=cutoff].index),'active',np.where(customers.customer_id.isin(last.index),'churned','inactive'))
    return tx, links


def generate_all(s, knowledge):
    items, popularity = generate_items(s,knowledge)
    centres = generate_centres(s)
    customers, home, premium = generate_customers(s,centres)
    tx, links = generate_transactions(s,items,centres,customers,popularity,home,premium)
    return {'customers':customers,'items':items,'centres':centres,'transactions':tx}, links
