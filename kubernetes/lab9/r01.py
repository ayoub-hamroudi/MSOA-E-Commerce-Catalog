"""LAB9 Catalog only. prepare/deploy/experiment/finalize; real, bounded HTTP load."""
from pathlib import Path
import base64,csv,datetime,hashlib,hmac,json,math,os,re,secrets,shutil,statistics,subprocess,sys,time,uuid,zipfile
W=Path(__file__).resolve().parents[4];S=W/'services/catalog-service';P=Path(__file__).resolve().parent
D=W/'docs/lab9/R01';R=W/'runtime-data/lab9-r01';NS='lab9-catalog-ayoub';CTX='kind-msoa-lab7';DEP='catalog-r01'
D.mkdir(parents=True,exist_ok=True);R.mkdir(parents=True,exist_ok=True)
JP=D/'JOURNAL_VERIFICATIONS_R01.json';J=json.loads(JP.read_text()) if JP.exists() else []
SP=R/'state.json';state=json.loads(SP.read_text()) if SP.exists() else {'run':uuid.uuid4().hex[:8],'topic':'lab9-r01-catalog-events-'+uuid.uuid4().hex[:8]}
def persist():
 SP.write_text(json.dumps(state,indent=2),encoding='utf-8');JP.write_text(json.dumps(J,ensure_ascii=False,indent=2),encoding='utf-8')
def stamp():return datetime.datetime.now().astimezone().isoformat()
def run(args,check=True,timeout=60,sensitive=False,input=None):
 t=stamp()
 try:r=subprocess.run(args,cwd=W,input=input,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
 except subprocess.TimeoutExpired:
  J.append({'time':t,'command':args,'exit':124,'stderr':'Timed out'});persist();raise
 J.append({'time':t,'command':args,'exit':r.returncode,'stdout':'[REDACTED]' if sensitive else r.stdout.strip(),'stderr':'[REDACTED]' if sensitive else r.stderr.strip()});persist()
 if check and r.returncode:raise RuntimeError(str(args[:5])+': '+('Sensitive operation failed' if sensitive else r.stderr[-1500:]))
 return r
def k(*args,**kwargs):return run(['kubectl','--context',CTX,'--request-timeout=15s','-n',NS,*args],**kwargs)
def kj(*args):return json.loads(k(*args,'-o','json').stdout)
def write_manifest(name,obj):
 # JSON is a valid YAML1.2 representation understood by kubectl, no extra package needed.
 (P/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def labels(app):return {'app.kubernetes.io/name':app,'app.kubernetes.io/instance':'ayoub-lab9-r01','app.kubernetes.io/managed-by':'lab9-catalog-r01'}
def meta(name,app):return {'name':name,'namespace':NS,'labels':labels(app)}
def apply(name):return k('apply','-f',str(P/name))
def cpums(q):
 if q.endswith('n'):return float(q[:-1])/1e6
 if q.endswith('u'):return float(q[:-1])/1e3
 if q.endswith('m'):return float(q[:-1])
 return float(q)*1000
def mib(q):
 for suf,f in [('Ki',1/1024),('Mi',1),('Gi',1024)]:
  if q.endswith(suf):return float(q[:-len(suf)])*f
 return float(q)/1024**2
def psql(query):
 shell='export PGPASSWORD="$(cat /run/secrets/catalog_app_password)"; exec psql -X -w -h 127.0.0.1 -U catalog_app -d catalog_db -v ON_ERROR_STOP=1 -At'
 return k('exec','-i','catalog-postgres-r01-0','--','sh','-ec',shell,input=query).stdout.strip()
def historical():
 out={}
 for ns in ['lab7-catalog-ayoub']:
  x=json.loads(run(['kubectl','--context',CTX,'-n',ns,'get','deployments,services,pvc','-o','json']).stdout)
  out['lab7_spec_hash']=hashlib.sha256(json.dumps([(v['kind'],v['metadata']['name'],v.get('spec')) for v in x['items']],sort_keys=True).encode()).hexdigest()
  out['lab7_ready']={v['metadata']['name']:v['status'].get('readyReplicas',0) for v in x['items'] if v['kind']=='Deployment'}
 pods=json.loads(run(['kubectl','--context',CTX,'-n','lab7-catalog-ayoub','get','pods','-l','app.kubernetes.io/instance=ayoub-lab7','-o','json']).stdout)['items']
 pod=next(v['metadata']['name'] for v in pods if v['metadata']['name'].startswith('catalog-ayoub-'))
 out['lab7_sqlite']=run(['kubectl','--context',CTX,'-n','lab7-catalog-ayoub','exec',pod,'-c','catalog','--','sqlite3','-readonly','/app/data/catalog.db',"BEGIN; SELECT json_group_array(json_object('id',id,'name',name,'category',category,'price',price,'image',image,'description',description)) FROM (SELECT * FROM products ORDER BY id); PRAGMA integrity_check; COMMIT;"]).stdout.strip()
 shell='export PGPASSWORD="$(cat /run/secrets/catalog_app_password)"; exec psql -X -w -h 127.0.0.1 -U catalog_app -d catalog_db -v ON_ERROR_STOP=1 -At'
 out['lab8_pg']=run(['docker','exec','-i','lab8-catalog-postgres','sh','-ec',shell],input='BEGIN READ ONLY; SELECT json_agg(t ORDER BY id) FROM (SELECT * FROM catalog.products) t; SELECT last_value,is_called FROM catalog.products_id_seq; COMMIT;').stdout.strip()
 out['historic_offsets']=run(['docker','exec','lab6-catalog-it-20131415-kafka-1','/opt/kafka/bin/kafka-get-offsets.sh','--bootstrap-server','kafka:9092','--topic','catalog-events']).stdout.strip()
 return out
def prepare():
 if state.get('initial_three_ready'):raise RuntimeError('Existing R01 installation; prepare is not a reset. Use existing manifests/state and explicit recipe phases.')
 assert run(['git','branch','--show-current']).stdout.strip()=='ayoub/lab9-catalog-resilience-security'
 state['before']=historical();state['started']=stamp()
 inv=json.loads((W/'docs/lab9/R00/INVENTAIRE_TECHNIQUE.json').read_text(encoding='utf-8'))
 assert all(hashlib.sha256((W/f).read_bytes()).hexdigest()==h for f,h in inv['code_hashes'].items())
 state['provenance']={'source_commit':run(['git','rev-parse','HEAD']).stdout.strip(),'catalog_matches_lab8_commit':run(['git','diff','--quiet','bc1c483','HEAD','--','services/catalog-service'],check=False).returncode==0,'image_id':run(['docker','image','inspect','catalog-service:lab8-postgresql','--format','{{.Id}}']).stdout.strip()}
 assert state['provenance']['image_id']=='sha256:e79408137a2819b4c9ffd733d603f4353c473f1504d241b726671af976440e1f'
 helper='lab9-r01-inspect-'+state['run'];run(['docker','create','--name',helper,'--entrypoint','true','catalog-service:lab8-postgresql'])
 try:run(['docker','cp',helper+':/app/catalog-service.jar',str(R/'catalog-inspected.jar')])
 finally:run(['docker','rm',helper])
 with zipfile.ZipFile(R/'catalog-inspected.jar') as z:
  assert 'CATALOG_KAFKA_MAX_BLOCK_MS:10000' in z.read('BOOT-INF/classes/application.properties').decode()
  assert int.from_bytes(z.read('BOOT-INF/classes/com/msoa/catalog/model/Product.class')[6:8],'big')==61
  state['provenance']['libraries']=[x for x in z.namelist() if x.startswith('BOOT-INF/lib/') and any(a in x for a in ['postgresql-','spring-kafka-','kafka-clients-'])]
 for tag,name in [('postgres:17-bookworm','lab9-postgres17.tar'),('catalog-service:lab8-postgresql','lab9-catalog.tar')]:
  archive=R/name
  assert not archive.exists(),'Do not overwrite an unknown existing archive'
  run(['docker','image','save','--platform','linux/amd64','-o',str(archive),tag],timeout=180)
  kind=shutil.which('kind');run([kind,'load','image-archive',str(archive),'--name','msoa-lab7'],timeout=240)
  images=json.loads(run(['docker','exec','msoa-lab7-control-plane','crictl','images','-o','json']).stdout)['images']
  assert any(tag in ' '.join(v.get('repoTags') or []) for v in images),tag+' tag not found after import'
  state.setdefault('imports',[]).append({'tag':tag,'archive_bytes':archive.stat().st_size,'confirmed':True});persist();archive.unlink()
 run(['docker','image','inspect','apache/kafka:4.4.0','--format','{{.Id}}'])
 state['kafka_reused']='lab6-catalog-it-20131415-kafka-1; no new broker or Kafka image import'
 run(['docker','exec','lab6-catalog-it-20131415-kafka-1','/opt/kafka/bin/kafka-topics.sh','--bootstrap-server','kafka:9092','--create','--topic',state['topic'],'--partitions','1','--replication-factor','1','--config','retention.ms=604800000'])
 generate();persist();print('R01-A imports and manifests ready',flush=True)
def generate():
 sec={'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}}
 podsec={'runAsUser':10001,'runAsGroup':10001,'runAsNonRoot':True,'fsGroup':10001,'seccompProfile':{'type':'RuntimeDefault'}}
 write_manifest('00-namespace.yaml',{'apiVersion':'v1','kind':'Namespace','metadata':{'name':NS,'labels':labels('catalog')}})
 scripts={x:(S/'docker/postgresql'/x).read_text(encoding='utf-8').replace('\r\n','\n') for x in ['10-init-catalog.sh','20-catalog.sql']}
 write_manifest('01-postgres-init.yaml',{'apiVersion':'v1','kind':'ConfigMap','metadata':meta('catalog-pg-init-r01','catalog-postgres'),'data':scripts})
 write_manifest('02-postgres-service.yaml',{'apiVersion':'v1','kind':'Service','metadata':meta('catalog-postgres-r01','catalog-postgres'),'spec':{'selector':labels('catalog-postgres'),'ports':[{'name':'postgres','port':5432,'targetPort':5432}],'type':'ClusterIP'}})
 pg={'name':'postgres','image':'postgres:17-bookworm','imagePullPolicy':'IfNotPresent','securityContext':sec,'ports':[{'containerPort':5432,'name':'postgres'}],'env':[{'name':k,'value':v} for k,v in {'POSTGRES_DB':'catalog_db','POSTGRES_USER':'catalog_admin','POSTGRES_PASSWORD_FILE':'/run/secrets/catalog_admin_password','POSTGRES_INITDB_ARGS':'--auth-host=scram-sha-256','PGDATA':'/var/lib/postgresql/data/pgdata'}.items()], 'resources':{'requests':{'cpu':'100m','memory':'128Mi'},'limits':{'cpu':'500m','memory':'256Mi'}},'volumeMounts':[{'name':'pgdata','mountPath':'/var/lib/postgresql/data'},{'name':'pg-init','mountPath':'/docker-entrypoint-initdb.d','readOnly':True},{'name':'pg-secret','mountPath':'/run/secrets','readOnly':True}]}
 for probe in ['startupProbe','readinessProbe','livenessProbe']:pg[probe]={'exec':{'command':['pg_isready','-h','127.0.0.1','-U','catalog_app','-d','catalog_db']},'periodSeconds':5 if probe!='livenessProbe' else 15,'timeoutSeconds':3,'failureThreshold':30 if probe=='startupProbe' else 3}
 write_manifest('03-postgres.yaml',{'apiVersion':'apps/v1','kind':'StatefulSet','metadata':meta('catalog-postgres-r01','catalog-postgres'),'spec':{'serviceName':'catalog-postgres-r01','replicas':1,'selector':{'matchLabels':labels('catalog-postgres')},'template':{'metadata':{'labels':labels('catalog-postgres')},'spec':{'automountServiceAccountToken':False,'securityContext':{'runAsUser':999,'runAsGroup':999,'runAsNonRoot':True,'fsGroup':999,'seccompProfile':{'type':'RuntimeDefault'}},'containers':[pg],'volumes':[{'name':'pg-init','configMap':{'name':'catalog-pg-init-r01','defaultMode':292}},{'name':'pg-secret','secret':{'secretName':'catalog-db-r01','defaultMode':292}}]}},'volumeClaimTemplates':[{'metadata':{'name':'pgdata'},'spec':{'accessModes':['ReadWriteOnce'],'storageClassName':'standard','resources':{'requests':{'storage':'1Gi'}}}}]}})
 cfg={'SPRING_PROFILES_ACTIVE':'postgresql','CATALOG_DATABASE_URL':'jdbc:postgresql://catalog-postgres-r01:5432/catalog_db?currentSchema=catalog','CATALOG_DATABASE_USER':'catalog_app','CATALOG_DATABASE_PASSWORD_FILE':'/run/secrets/catalog_app_password','CATALOG_BIND_ADDRESS':'0.0.0.0','CATALOG_PORT':'8082','KAFKA_BOOTSTRAP_SERVERS':'127.0.0.1:19100','CATALOG_EVENTS_TOPIC':state['topic'],'JAVA_TOOL_OPTIONS':'-Xms64m -Xmx192m -XX:MaxMetaspaceSize=160m -XX:ReservedCodeCacheSize=48m -XX:ActiveProcessorCount=1 -XX:+ExitOnOutOfMemoryError'}
 write_manifest('04-catalog-config.yaml',{'apiVersion':'v1','kind':'ConfigMap','metadata':meta('catalog-config-r01','catalog'),'data':cfg})
 cat={'name':'catalog','image':'catalog-service:lab8-postgresql','imagePullPolicy':'IfNotPresent','ports':[{'name':'http','containerPort':8082}],'envFrom':[{'configMapRef':{'name':'catalog-config-r01'}}],'env':[{'name':'MSOA_JWT_SECRET','valueFrom':{'secretKeyRef':{'name':'catalog-jwt-r01','key':'MSOA_JWT_SECRET'}}}],'resources':{'requests':{'cpu':'200m','memory':'384Mi'},'limits':{'cpu':'750m','memory':'512Mi'}},'securityContext':sec,'volumeMounts':[{'name':'app-secret','mountPath':'/run/secrets','readOnly':True}],'startupProbe':{'tcpSocket':{'port':'http'},'periodSeconds':5,'failureThreshold':60},'readinessProbe':{'httpGet':{'path':'/products','port':'http'},'periodSeconds':5,'timeoutSeconds':3,'failureThreshold':3},'livenessProbe':{'tcpSocket':{'port':'http'},'periodSeconds':20,'timeoutSeconds':3,'failureThreshold':6}}
 relay={'name':'kafka-relay','image':'alpine/socat:1.8.1.3@sha256:2443f596b9f49110a2c7de7d55cf64f5398caa1943b9552ff11469afab3137ed','imagePullPolicy':'IfNotPresent','restartPolicy':'Always','args':['TCP4-LISTEN:19100,bind=127.0.0.1,reuseaddr,fork','TCP4:host.docker.internal:19100,connect-timeout=5'],'resources':{'requests':{'cpu':'10m','memory':'8Mi'},'limits':{'cpu':'100m','memory':'32Mi'}},'securityContext':dict(sec,readOnlyRootFilesystem=True),'startupProbe':{'exec':{'command':['/bin/sh','-ec','socat -u OPEN:/dev/null TCP4:127.0.0.1:19100,connect-timeout=2 >/dev/null']},'periodSeconds':2,'timeoutSeconds':3,'failureThreshold':30}}
 write_manifest('05-catalog.yaml',{'apiVersion':'apps/v1','kind':'Deployment','metadata':meta(DEP,'catalog'),'spec':{'replicas':3,'selector':{'matchLabels':labels('catalog')},'strategy':{'type':'RollingUpdate','rollingUpdate':{'maxSurge':0,'maxUnavailable':1}},'template':{'metadata':{'labels':labels('catalog')},'spec':{'automountServiceAccountToken':False,'terminationGracePeriodSeconds':35,'securityContext':podsec,'containers':[cat],'initContainers':[relay],'volumes':[{'name':'app-secret','secret':{'secretName':'catalog-db-r01','defaultMode':292,'items':[{'key':'catalog_app_password','path':'catalog_app_password'}]}}]}}}})
 write_manifest('06-service.yaml',{'apiVersion':'v1','kind':'Service','metadata':meta(DEP,'catalog'),'spec':{'type':'ClusterIP','selector':labels('catalog'),'ports':[{'name':'http','port':8082,'targetPort':'http'}]}})
 write_manifest('07-hpa.yaml',{'apiVersion':'autoscaling/v2','kind':'HorizontalPodAutoscaler','metadata':meta(DEP,'catalog'),'spec':{'scaleTargetRef':{'apiVersion':'apps/v1','kind':'Deployment','name':DEP},'minReplicas':1,'maxReplicas':6,'metrics':[{'type':'ContainerResource','containerResource':{'name':'cpu','container':'catalog','target':{'type':'Utilization','averageUtilization':70}}}]}})
def secret(name,files):
 result=k('get','secret',name,'-o','json',check=False,sensitive=True)
 if result.returncode==0:
  obj=json.loads(result.stdout);assert obj['metadata'].get('labels',{}).get('app.kubernetes.io/managed-by')=='lab9-catalog-r01'
  assert obj['data']=={key:base64.b64encode(path.read_bytes()).decode() for key,path in files.items()},'Existing secret differs; not overwritten'
  return
 k('create','secret','generic',name,*['--from-file='+key+'='+str(path) for key,path in files.items()]);k('label','secret',name,'app.kubernetes.io/managed-by=lab9-catalog-r01')
def deploy():
 if k('get','hpa',DEP,check=False).returncode==0:raise RuntimeError('HPA already active; do not reapply initial replicas3 blindly.')
 apply('00-namespace.yaml')
 for name in ['admin_password','app_password']:
  p=R/name
  if not p.exists():p.write_text(secrets.token_urlsafe(36),encoding='utf-8')
 jwt=R/'jwt_base64'
 if not jwt.exists():jwt.write_text(base64.b64encode(secrets.token_bytes(64)).decode(),encoding='utf-8')
 secret('catalog-db-r01',{'catalog_admin_password':R/'admin_password','catalog_app_password':R/'app_password'});secret('catalog-jwt-r01',{'MSOA_JWT_SECRET':jwt})
 for name in ['01-postgres-init.yaml','02-postgres-service.yaml','03-postgres.yaml']:apply(name)
 k('rollout','status','statefulset/catalog-postgres-r01','--timeout=180s',timeout=195)
 initial=psql('BEGIN READ ONLY; SELECT json_agg(t ORDER BY id) FROM (SELECT * FROM catalog.products) t; SELECT last_value,is_called FROM catalog.products_id_seq; SELECT current_user,rolsuper,rolcreatedb,rolcreaterole FROM pg_roles WHERE rolname=current_user; COMMIT;')
 assert '7|f' in initial and 'catalog_app|f|f|f' in initial
 state['pg_initial']=initial;state['pg_initial_rows']=json.loads(initial[initial.index('['):initial.rindex(']')+1]);assert [r['id'] for r in state['pg_initial_rows']]==list(range(1,7))
 psql('CREATE TABLE catalog.r01_persistence_probe(id integer PRIMARY KEY); INSERT INTO catalog.r01_persistence_probe VALUES(101);')
 uid=kj('get','pod','catalog-postgres-r01-0')['metadata']['uid'];k('delete','pod','catalog-postgres-r01-0','--wait=true',timeout=60)
 end=time.monotonic()+150
 while time.monotonic()<end:
  obj=kj('get','pod','catalog-postgres-r01-0')
  if obj['metadata']['uid']!=uid and any(c['type']=='Ready' and c['status']=='True' for c in obj.get('status',{}).get('conditions',[])):break
  time.sleep(3)
 else:raise RuntimeError('PG did not recover')
 assert psql('SELECT id FROM catalog.r01_persistence_probe;')=='101';psql('DROP TABLE catalog.r01_persistence_probe;');assert psql('SELECT last_value,is_called FROM catalog.products_id_seq;')=='7|f';state['pg_persistence']=True
 for name in ['04-catalog-config.yaml','05-catalog.yaml','06-service.yaml']:apply(name)
 k('rollout','status','deployment/'+DEP,'--timeout=240s',timeout=255)
 dep=kj('get','deployment',DEP);assert dep['status']['readyReplicas']==3
 slices=kj('get','endpointslices','-l','kubernetes.io/service-name='+DEP)['items'];assert sum(1 for s in slices for e in s['endpoints'] if e.get('conditions',{}).get('ready'))==3
 state['initial_three_ready']=stamp();state['initial_endpoints']=slices
 javac=str(Path(os.environ['JAVA_HOME'])/'bin'/('javac.exe' if os.name=='nt' else 'javac'));classes=R/'loadclasses';classes.mkdir(exist_ok=True)
 run([javac,'--release','17','-d',str(classes),str(P/'tools/HttpLoad.java')])
 k('create','configmap','catalog-r01-loadclasses',*['--from-file='+str(p) for p in classes.glob('*.class')])
 persist();print('R01-B/C ready: PG persistence, 6 products, initial 3 endpoints verified',flush=True)
if __name__=='__main__':
 phase=sys.argv[1]
 if phase=='prepare':prepare()
 elif phase=='deploy':deploy()
 else:raise ValueError(phase)
