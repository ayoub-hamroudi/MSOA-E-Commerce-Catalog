from experiment import *
try:
 assert not kj('get','pods','-l','app.kubernetes.io/name=load')['items']
 assert kj('get','deployment',DEP)['status']['readyReplicas']==3
 state.setdefault('collector_notes',[]).append('First flash300/480rps did not exceed effective CPU threshold. Its return observation was interrupted while no client was active. Only the flash/return experiment resumed with higher real HTTP load; all earlier CSV rows retained. Auxiliary client attempt stopped immediately and yielded no sampled traffic.')
 state['flash_hpa_started']=stamp();state['flash_retry_started']=stamp();persist()
 rate=700
 for trial in range(1,4):
  start_load(rate);state['flash_retry_rps']=rate;persist()
  series=watch(105,'flash_retry_'+str(trial),'flash',lambda r,x:r['ready_replicas']>3 and len(x)>=6)
  if max(r['ready_replicas'] for r in series)>3:break
  means=[r['cpu_mean_m'] for r in series[-2:] if r['cpu_mean_m']!='']
  value=statistics.median(means) if means else 100
  rate=min(2500,round(rate*max(1.4,180/max(value,10))))
  stop_load()
 stop_load();state['return_started']=stamp();persist()
 watch(450,'return','return',lambda r,x:r['ready_replicas']==1 and len(x)>=5)
 state['experiment_completed']=stamp();persist()
finally:
 stop_load()
 for p in kj('get','pods','-l','app.kubernetes.io/name=load')['items']:k('delete','pod',p['metadata']['name'],'--grace-period=15','--wait=true',check=False)
 state['load_stopped']=stamp();persist()
