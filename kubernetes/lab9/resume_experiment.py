from experiment import *
try:
 state.setdefault('collector_notes',[]).append('Initial HPA currentMetrics=null was not accepted by the collector. Collector fixed; load stopped by finally. Existing calibration retained; only normal/flash/return recipe resumed.')
 reset_three()
 start_load(state.get('normal_rps',47))
 apply('07-hpa.yaml');state['normal_hpa_started']=stamp();persist()
 watch(180,'normal','normal',lambda r,x:r['ready_replicas']==1 and len(x)>=6)
 reset_three()
 rate=calibrate('flash',180,min(2500,max(300,int(state.get('normal_rps',47)*4.5))));state['flash_rps']=rate
 apply('07-hpa.yaml');state['flash_hpa_started']=stamp();persist()
 series=watch(210,'flash','flash',lambda r,x:r['ready_replicas']>=4 and len(x)>=9)
 if max(r['ready_replicas'] for r in series)<4:
  rate=min(2500,round(rate*1.6));state['flash_escalation_rps']=rate;start_load(rate)
  watch(180,'flash_progressive','flash',lambda r,x:r['ready_replicas']>=4 and len(x)>=7)
 stop_load();state['return_started']=stamp();persist()
 watch(450,'return','return',lambda r,x:r['ready_replicas']==1 and len(x)>=5)
 state['experiment_completed']=stamp();persist()
finally:
 stop_load()
 state['load_stopped']=stamp();persist()
