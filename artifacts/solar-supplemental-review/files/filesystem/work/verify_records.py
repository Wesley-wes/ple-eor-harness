import openpyxl, json
out={}
def rows(path, sheet, minrow=1):
    wb=openpyxl.load_workbook(path, data_only=True)
    ws=wb[sheet]
    return [r for r in ws.iter_rows(min_row=minrow, values_only=True)]

A=rows('Queue/2025-07-14_Active_Queue_Report.xlsx','Active Queue',2)
A=[r for r in A if r and r[0] and str(r[0]).startswith('PXA')]
out['active_total']=len(A)
out['active_ALN214']=[list(map(str,r)) for r in A if str(r[4]).strip().upper()=='ALN-214']
out['active_max_capacity_MW']=max(str(r[3]) for r in A)
out['active_distinct_feeders']=len({r[4] for r in A})

H=rows('Queue/2025-07-14_On_Hold_Queue_Report.xlsx','Holds',2)
H=[r for r in H if r and r[0] and str(r[0]).startswith('PXA')]
out['onhold_total']=len(H)
out['onhold_has_feeder_col']=False
out['onhold_bramwick']=[list(map(str,r)) for r in H if 'bram' in (str(r[1])+str(r[2])).lower()]
from collections import Counter
out['onhold_by_reason']=dict(Counter(r[4] for r in H))

R=rows('Screening/Existing_DER_Register_Extract.xlsx','Register')
hdr_i=[i for i,r in enumerate(R) if r[0]=='Service Address'][0]
out['register_header']=[c for c in R[hdr_i]]
reg=[r for r in R[hdr_i+1:] if r[0] and str(r[0]).startswith(('1420','208','4400','71','3300','5800','950','1780','12','6600','220','15','4100','88','2650','505','3025','480','199','7700','1315'))]
out['register_n']=len(reg)
out['register_sites']=[(r[2], r[3], r[5]) for r in reg]
out['register_total_kw']=sum(r[3] for r in reg)
out['register_has_feeder_col']=any('feeder' in str(c).lower() for c in R[hdr_i] if c)
out['register_bramwick']=[list(map(str,r)) for r in reg if 'bram' in (str(r[0])+str(r[1])+str(r[2])).lower()]
out['register_total_kw_active']=sum(r[3] for r in reg if not ('decommissioned' in str(r[5]).lower() or 'site inactive' in str(r[5]).lower()))

wb=openpyxl.load_workbook('Planning/Hosting_Capacity_Map_Export_2024-05-15.xlsx', data_only=True)
ws=wb['Feeder Capacity']
for r in ws.iter_rows(values_only=True):
    if r[0]=='ALN-214' and isinstance(r[3],(int,float)):
        out['hcm_ALN214']={'substation':r[1],'kv':r[2],'available_MW':r[3],'category':r[4],'last_study':r[5]}
    if r[0]=='ALN-205' and isinstance(r[3],(int,float)):
        out['hcm_ALN205']={'substation':r[1],'kv':r[2],'available_MW':r[3],'category':r[4],'last_study':r[5]}

# withdrawal log / NOIW
W=rows('Queue/Withdrawal_Notice_Log.xlsx','Withdrawal Notice Log')
out['noiw_projects']=[r[0] for r in W if r and r[0] and str(r[0]).startswith('PXA')]
S=rows('Studies/SIS_Backlog_Status_2025-07.xlsx','SIS Backlog')
out['sis_bramwick']=[list(map(str,r)) for r in S if r and any('BRAMWICK' in str(c).upper() or 'ALN-214' in str(c).upper() for c in r if c)]
out['sis_total']=len([r for r in S if r and r[0] and str(r[0]).startswith('SIS-')])
print(json.dumps(out, indent=1, default=str))
json.dump(out, open('work/facts_records.json','w'), indent=1, default=str)
