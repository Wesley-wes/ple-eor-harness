import pandas as pd, numpy as np, json

SRC='Studies/ALN-214_AMI_Interval_Load_Export.xlsx'
df = pd.read_excel(SRC, sheet_name='AMI Interval Load', skiprows=3)
df['Timestamp']=pd.to_datetime(df['Timestamp'])
s = df.set_index('Timestamp').sort_index()['Feeder Load (kW)'].astype(float)

facts={}
facts['interval_count']=int(len(s))
facts['first']=str(s.index.min()); facts['last']=str(s.index.max())
full=pd.date_range(s.index.min(), s.index.max(), freq='15min')
facts['expected_intervals']=len(full)
facts['missing']=int(len(full.difference(s.index)))
facts['duplicates']=int(s.index.duplicated().sum())
facts['nulls']=int(s.isna().sum())
facts['days']=int((s.index.max().normalize()-s.index.min().normalize()).days+1)
per_day = s.groupby(s.index.normalize()).size()
facts['days_not_96']={str(k):int(v) for k,v in per_day.items() if v!=96}
facts['months']=int(per_day.index.to_period('M').nunique())

# daytime window: start time 10:00 <= t < 16:00
day = s[(s.index.hour>=10) & (s.index.hour<16)]
facts['daytime_intervals']=int(len(day))
facts['daytime_days']=int(day.index.normalize().nunique())
facts['daytime_min']=float(day.min()); facts['daytime_min_ts']=str(day.idxmin())
facts['daytime_max']=float(day.max()); facts['daytime_max_ts']=str(day.idxmax())
facts['daytime_mean']=round(float(day.mean()),2)
facts['daytime_median']=float(day.median())
facts['daytime_p01']=float(np.percentile(day,1))
facts['n_daytime_below_1800']=int((day<1800).sum())
facts['n_daytime_below_2400']=int((day<2400).sum())

# absolute / overnight
facts['abs_min']=float(s.min()); facts['abs_min_ts']=str(s.idxmin())
night = s[(s.index.hour<10)|(s.index.hour>=16)]
facts['night_min']=float(night.min()); facts['night_min_ts']=str(night.idxmin())
s_no_single = s.drop(pd.Timestamp('2025-03-23 03:45'))
facts['night_min_excl_artifact']=float(s_no_single[(s_no_single.index.hour<10)|(s_no_single.index.hour>=16)].min())

# context of the two single-interval dips
for ts in ['2025-03-23 03:45','2025-02-12 11:30']:
    t=pd.Timestamp(ts)
    prev=s.get(t-pd.Timedelta(minutes=15)); nxt=s.get(t+pd.Timedelta(minutes=15))
    facts[f'ctx_{ts}']={'value':float(s[t]),'prev':float(prev),'next':float(nxt),
                        'local_median_5h':float(s[t-pd.Timedelta(hours=2):t+pd.Timedelta(hours=2)].median())}

# deduplicated / anomaly-trimmed sensitivity: drop both single-interval dips
clean = s.drop([pd.Timestamp('2025-03-23 03:45'), pd.Timestamp('2025-02-12 11:30')])
dclean = clean[(clean.index.hour>=10)&(clean.index.hour<16)]
facts['daytime_min_excl_two_dips']=float(dclean.min()); facts['daytime_min_excl_two_dips_ts']=str(dclean.idxmin())
facts['daytime_second_lowest']=float(day.nsmallest(2).iloc[1]); facts['daytime_second_lowest_ts']=str(day.nsmallest(2).index[1])

# monthly daytime minima
mm=day.resample('MS').agg(['min','count'])
facts['monthly_daytime']={str(k.date()):{'min':float(v['min']),'count':int(v['count'])} for k,v in mm.iterrows()}
mmn=s.resample('MS').min()
facts['monthly_absolute_min']={str(k.date()):float(v) for k,v in mmn.items()}
# monthly absolute min excluding the 03-23 dip
facts['monthly_absolute_min_excl']={}
for k,v in s.groupby(s.index.to_period('M')):
    vv = v.drop(pd.Timestamp('2025-03-23 03:45'), errors='ignore')
    facts['monthly_absolute_min_excl'][str(k)]=float(vv.min())

REQ=1800.0
facts['requested_kw']=REQ
facts['margin_kw']=facts['daytime_min']-REQ
facts['ratio']=round(REQ/facts['daytime_min'],4)
facts['screenD_result']='PASS' if REQ<=facts['daytime_min'] else 'FAIL'
facts['screenD_result_excl']='PASS' if REQ<=facts['daytime_min_excl_two_dips'] else 'FAIL'

print(json.dumps(facts, indent=1, default=str))
json.dump(facts, open('work/facts_screenD.json','w'), indent=1, default=str)
