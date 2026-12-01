import math, json
D=3.00
f=1.5/math.sqrt(D); T=1.0/f
wi=T/25.0
win20=20*T
startup=8.00
end=startup+win20
# cost
t_sim_rec=40.00; wall_rec_h=5+45/60.0
min_per_s = (wall_rec_h*60)/t_sim_rec
case_min = end*min_per_s
matrix_min = 6*case_min
att3_s=24060.4; att3_min=att3_s/60; att3_h=att3_min/60
ratio=att3_min/case_min
# delivered
deliv_wi_s=100*0.01
spp=T/deliv_wi_s
coarse=25/spp
dt_ratio=0.01/2.2e-3; co_at=0.90*dt_ratio
steps=end/2.2e-3
writes=end/wi
# attempt3 naive
naive_s=800*0.01
naive_min_per_s=att3_min/naive_s
naive_case=naive_min_per_s*end
pilot=5.00*min_per_s
res={
 'D_m':D,'f_Hz':round(f,2),'f_exact':f,'T_s':round(T,2),'T_exact':T,
 'writeInterval_s_4dp':round(wi,4),'wi_exact':wi,'window20_s':round(win20,2),'endTime_s':round(end,2),
 'samples_per_period_at_wi':T/round(wi,4),
 'min_per_sim_s':round(min_per_s,2),'case_min':case_min,'case_h':case_min/60,
 'matrix_min':matrix_min,'matrix_h':matrix_min/60,
 'att3_min':att3_min,'att3_h':att3_h,'ratio_att3_case':ratio,
 'deliv_wi_s':deliv_wi_s,'spp_deliv':spp,'coarse_factor':coarse,
 'dt_ratio':dt_ratio,'co_at_001':co_at,'steps_case':steps,'writes_case':writes,
 'naive_min_per_s':naive_min_per_s,'naive_case_min':naive_case,'naive_matrix_min':naive_case*6,
 'pilot_min':pilot,
 'pct_T':(T-1.15)/T*100,'pct_f':((1/1.15)-f)/f*100,
 'f_declared_base':1/1150*1000,'pct_declared':(1/1150*1000)/f*100,
 'dstar':3.76,'dstar_dx':3.76/0.5,
}
for k,v in res.items(): print(f'{k:28s} {v}')
json.dump(res,open('numbers.json','w'),indent=1)
print()
print('4h28?', divmod(case_min,60))
print('26h49?', divmod(matrix_min,60))
print('att3', divmod(att3_min,60))
print('naive case', divmod(naive_case,60), 'matrix', divmod(naive_case*6,60))
