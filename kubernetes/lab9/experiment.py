from r01 import *
import ctypes
from urllib.parse import quote

FIELDS=['timestamp','scenario','target_rps','load_pod','cpu_per_catalog_m','cpu_mean_m','cpu_util_percent','metrics_pods','current_replicas','desired_replicas','ready_replicas','hpa_desired','hpa_util_percent','naive_recommendation','http_ok_total','http_errors_total','measured_rps','p50_ms','p95_ms','probe_http','node_cpu_m','node_memory_mib','windows_free_mib']
FILES={'normal':'MESURES_CHARGE_NORMALE.csv','flash':'MESURES_FLASH_SALE.csv','return':'MESURES_RETOUR_NORMAL.csv'}
live=None;target=0;previous={};rows=state.get('samples',[])
def hostfree():
 class MEM(ctypes.Structure):
  _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(x,ctypes.c_ulonglong) for x in ['total','available','page','pagefree','virtual','virtualfree','extended']]
 m=MEM();m.length=ctypes.sizeof(m);ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));return m.available/1024**2
def stop_load():
 global live,target
 if live:
  k('delete','pod',live,'--grace-period=15','--wait=true',timeout=35,check=False)
  live=None;target=0
def start_load(rate,seconds=900):
 global live,target
 stop_load();name='r01-load-'+uuid.uuid4().hex[:7];target=round(rate);live=name
 obj={'apiVersion':'v1','kind':'Pod','metadata':meta(name,'load'),'spec':{'automountServiceAccountToken':False,'restartPolicy':'Never','terminationGracePeriodSeconds':15,'securityContext':{'runAsUser':10001,'runAsGroup':10001,'runAsNonRoot':True,'seccompProfile':{'type':'RuntimeDefault'}},'containers':[{'name':'http-load','image':'catalog-service:lab8-postgresql','imagePullPolicy':'IfNotPresent','command':['java','-Xms16m','-Xmx96m','-Xss256k','-XX:MaxMetaspaceSize=64m','-XX:ReservedCodeCacheSize=32m','-XX:ActiveProcessorCount=2','-cp','/load','HttpLoad','http://catalog-r01.'+NS+'.svc.cluster.local:8082/products',str(target),'48',str(seconds)],'resources':{'requests':{'cpu':'100m','memory':'128Mi'},'limits':{'cpu':'2000m','memory':'256Mi'}},'securityContext':{'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}},'volumeMounts':[{'name':'classes','mountPath':'/load','readOnly':True}]}],'volumes':[{'name':'classes','configMap':{'name':'catalog-r01-loadclasses'}}]}}
 # Transient recipe object, not a final app manifest.
 k('apply','-f','-',input=json.dumps(obj));k('wait','pod/'+name,'--for=condition=Ready','--timeout=60s',timeout=70)
 state.setdefault('loads',[]).append({'pod':name,'rps':target,'max_duration_seconds':seconds,'concurrency':48,'started':stamp()});persist()
 return name
def sample(scenario,group):
 dep=kj('get','deployment',DEP);pods=kj('get','pods','-l','app.kubernetes.io/name=catalog')['items']
 valid={p['metadata']['name']:p for p in pods if not p['metadata'].get('deletionTimestamp')}
 for p in pods:
  for c in p.get('status',{}).get('containerStatuses',[]):
   if c.get('lastState',{}).get('terminated',{}).get('reason')=='OOMKilled':raise RuntimeError('Safety abort: Catalog OOMKilled')
 metrics=json.loads(k('get','--raw','/apis/metrics.k8s.io/v1beta1/namespaces/'+NS+'/pods').stdout)
 values={x['metadata']['name']:cpums(c['usage']['cpu']) for x in metrics['items'] if x['metadata']['name'] in valid for c in x['containers'] if c['name']=='catalog'}
 h=k('get','hpa',DEP,'-o','json',check=False);hp=json.loads(h.stdout) if h.returncode==0 else {}
 hm=next((v['containerResource']['current'] for v in (hp.get('status',{}).get('currentMetrics') or []) if v.get('type')=='ContainerResource'),{})
 telemetry={}
 if live:
  logs=k('logs',live,'--tail=3',check=False).stdout.splitlines()
  telemetry=next((json.loads(x) for x in reversed(logs) if x.startswith('{')),{} )
  if not telemetry:
   obj=kj('get','pod',live)
   if obj.get('status',{}).get('phase') in ['Failed','Succeeded']:raise RuntimeError('Load client exited before observation: '+str(logs))
 ready=[p for p in valid.values() if any(c['type']=='Ready' and c['status']=='True' for c in p.get('status',{}).get('conditions',[]))]
 probe=0
 if ready:
  result=k('exec',ready[0]['metadata']['name'],'-c','catalog','--','curl','--silent','--show-error','--max-time','5','-o','/dev/null','-w','%{http_code}','http://catalog-r01:8082/products',check=False)
  if result.returncode==0:probe=int(result.stdout.strip() or 0)
 nodes=json.loads(k('get','--raw','/apis/metrics.k8s.io/v1beta1/nodes').stdout)['items'];nm=nodes[0]['usage'];win=hostfree()
 lab7=json.loads(run(['kubectl','--context',CTX,'-n','lab7-catalog-ayoub','get','deployments','-o','json']).stdout)
 assert all(x['status'].get('readyReplicas',0)>=x['spec']['replicas'] for x in lab7['items']),'Safety abort: historical deployment not Ready'
 if win<400 or mib(nm['memory'])>int(7850676)/1024*.88:raise RuntimeError('Safety abort: memory pressure (WindowsMiB '+str(win)+')')
 now=time.monotonic();last=previous.get(live);ok=telemetry.get('ok',0);bad=telemetry.get('errors',0)
 throughput=(ok-last[1])/(now-last[0]) if live and last else telemetry.get('mean_rps',0)
 if live:previous[live]=(now,ok)
 if bad>10 and bad/max(ok+bad,1)>.02:raise RuntimeError('Safety abort: HTTP error ratio >2%')
 mean=statistics.mean(values.values()) if values else None;current=dep.get('status',{}).get('replicas',0)
 row=dict(timestamp=stamp(),scenario=scenario,target_rps=target,load_pod=live or '',cpu_per_catalog_m=json.dumps({p:round(v,2) for p,v in values.items()},sort_keys=True),cpu_mean_m=round(mean,3) if mean is not None else '',cpu_util_percent=round(mean/200*100,2) if mean is not None else '',metrics_pods=len(values),current_replicas=current,desired_replicas=dep['spec']['replicas'],ready_replicas=dep.get('status',{}).get('readyReplicas',0),hpa_desired=hp.get('status',{}).get('desiredReplicas',''),hpa_util_percent=hm.get('averageUtilization',''),naive_recommendation=max(1,min(6,math.ceil(current*mean/140))) if mean is not None else '',http_ok_total=ok,http_errors_total=bad,measured_rps=round(throughput,2),p50_ms=telemetry.get('p50_ms',''),p95_ms=telemetry.get('p95_ms',''),probe_http=probe,node_cpu_m=round(cpums(nm['cpu']),2),node_memory_mib=round(mib(nm['memory']),2),windows_free_mib=round(win,2))
 path=D/FILES[group];exists=path.exists()
 with path.open('a',newline='',encoding='utf-8') as f:
  writer=csv.DictWriter(f,fieldnames=FIELDS)
  if not exists:writer.writeheader()
  writer.writerow(row)
 rows.append(row);state['samples']=rows;persist()
 print(scenario,'RPS',row['measured_rps'],'CPU',row['cpu_mean_m'],'m','replicas',current,'desired',row['desired_replicas'],'ready',row['ready_replicas'],'HPA',row['hpa_desired'],'hostfree',row['windows_free_mib'],flush=True)
 return row
def watch(seconds,scenario,group,stop=None):
 end=time.monotonic()+seconds;out=[]
 while time.monotonic()<end:
  before=time.monotonic();row=sample(scenario,group);out.append(row)
  if stop and stop(row,out):return out
  time.sleep(max(0,15-(time.monotonic()-before)))
 return out
def calibrate(group,goal,rate):
 for trial in range(1,4):
  start_load(rate)
  result=watch(75,group+'_calibration_'+str(trial),group)
  means=[r['cpu_mean_m'] for r in result[-2:] if r['cpu_mean_m']!='' and r['metrics_pods']==3]
  value=statistics.median(means) if means else None
  state.setdefault('calibrations',[]).append({'group':group,'trial':trial,'target_cpu_m':goal,'rps':rate,'measured_cpu_m':value});persist()
  if value and ((.88 if group=='flash' else .72)*goal)<=value<=1.3*goal:break
  if not value or value<1:rate=min(2500,rate*2)
  else:rate=round(min(2500,max(10,rate*min(2.2,max(.45,goal/value)))))
  stop_load()
  if trial==3:break
 if not live:start_load(rate)
 return rate
def reset_three():
 stop_load();k('delete','hpa',DEP,'--ignore-not-found=true');k('scale','deployment',DEP,'--replicas=3');k('rollout','status','deployment/'+DEP,'--timeout=150s',timeout=165)
 assert kj('get','deployment',DEP).get('status',{}).get('readyReplicas')==3
 state.setdefault('resets',[]).append({'timestamp':stamp(),'action':'Delete only own HPA; scale only LAB9 Catalog to3; restore final HPA after calibration. No manual scaling to1 or4.'});persist()
def main():
 try:
  assert kj('get','deployment',DEP)['status']['readyReplicas']==3
  rate=calibrate('normal',40,200);state['normal_rps']=rate
  apply('07-hpa-normal-experiment.yaml');state['normal_hpa_started']=stamp();persist()
  watch(180,'normal','normal',lambda r,x:r['ready_replicas']==1 and len(x)>=6)
  reset_three();rate=calibrate('flash',180,min(2500,max(300,int(rate*4.5))));state['flash_rps']=rate
  apply('07-hpa.yaml');state['flash_hpa_started']=stamp();persist()
  series=watch(180,'flash','flash',lambda r,x:r['ready_replicas']>=4 and len(x)>=7)
  for trial in range(1,4):
   if max(r['ready_replicas'] for r in series)>3:break
   means=[r['cpu_mean_m'] for r in series[-2:] if r['cpu_mean_m']!='']
   value=statistics.median(means) if means else 100
   rate=min(2500,round(rate*max(1.4,180/max(value,10))))
   start_load(rate);state['flash_progressive_rps']=rate;persist()
   series=watch(120,'flash_retry_'+str(trial),'flash',lambda r,x:r['ready_replicas']>=4 and len(x)>=6)
  stop_load();state['return_started']=stamp();persist()
  watch(450,'return','return',lambda r,x:r['ready_replicas']==1 and len(x)>=5)
  state['experiment_completed']=stamp();persist()
 finally:
  stop_load()
  for pod in kj('get','pods','-l','app.kubernetes.io/name=load')['items']:
   k('delete','pod',pod['metadata']['name'],'--wait=true','--grace-period=15',check=False,timeout=35)
  state['load_stopped']=stamp();persist()
if __name__=='__main__':main()
