from r01 import *
import importlib.util
from urllib.request import Request

def curl(method='GET',suffix='',body=None):
 pods=kj('get','pods','-l','app.kubernetes.io/name=catalog')['items'];pod=next(p['metadata']['name'] for p in pods if not p['metadata'].get('deletionTimestamp') and any(x['type']=='Ready' and x['status']=='True' for x in p.get('status',{}).get('conditions',[])))
 config=['silent','show-error','max-time = 12','url = "http://catalog-r01:8082/products'+suffix+'"','request = "'+method+'"','write-out = "\\n%{http_code}"']
 if method!='GET':
  secret=base64.b64decode((R/'jwt_base64').read_text().strip());b64=lambda x:base64.urlsafe_b64encode(x).rstrip(b'=')
  unsigned=b64(b'{"alg":"HS256","typ":"JWT"}')+b'.'+b64(json.dumps({'sub':'lab9-r01-fixture','role':'ADMIN','exp':int(time.time())+300}).encode())
  token=(unsigned+b'.'+b64(hmac.new(secret,unsigned,hashlib.sha256).digest())).decode()
  config.append('header = "Authorization: Bearer '+token+'"')
 if body is not None:config+=['header = "Content-Type: application/json"','data = '+json.dumps(json.dumps(body,ensure_ascii=False),ensure_ascii=False)]
 # Token only in stdin, never argv or journal.
 result=k('exec','-i',pod,'-c','catalog','--','curl','--config','-',input='\n'.join(config)+'\n')
 text,code=result.stdout.rstrip().rsplit('\n',1);return int(code),json.loads(text) if text.strip() else None
def main():
 assert state.get('load_stopped'),'Do not finalize while experiment is active'
 assert not kj('get','pods','-l','app.kubernetes.io/name=load')['items']
 code,rows=curl();assert code==200 and rows==state['pg_initial_rows']
 body={'name':'R01 Kafka isolated fixture','category':'LAB9-R01','price':17.125,'description':'Only isolated LAB9 data'}
 code,created=curl('POST',body=body);assert code==201
 body['name']='R01 Kafka updated';code,updated=curl('PUT','/'+str(created['id']),body);assert code==200
 assert curl('DELETE','/'+str(created['id']))[0]==204
 consumed=run(['docker','exec','lab6-catalog-it-20131415-kafka-1','/opt/kafka/bin/kafka-console-consumer.sh','--bootstrap-server','kafka:9092','--topic',state['topic'],'--from-beginning','--max-messages','3','--timeout-ms','20000','--property','print.key=true','--property','key.separator=\t'],timeout=35)
 records=[line.split('\t',1) for line in consumed.stdout.splitlines() if '\t' in line];assert len(records)==3
 events=[json.loads(v) for key,v in records];assert all(key==str(created['id']) for key,v in records)
 assert [x['eventType'] for x in events]==['ProductCreated','ProductUpdated','ProductDeleted']
 assert events[0]['data']=={'before':None,'after':created} and events[1]['data']=={'before':created,'after':updated} and events[2]['data']=={'before':updated,'after':None}
 assert len({x['eventId'] for x in events})==3
 state['kafka_smoke']={'expected':3,'consumed':3,'events':events,'fixture_id':created['id']};assert curl()[1]==state['pg_initial_rows']
 state['pg_version']=psql('SHOW server_version;');state['pg_permissions']=psql("SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,has_database_privilege(current_user,'catalog_db','CREATE'),has_schema_privilege(current_user,'public','CREATE') FROM pg_roles WHERE rolname=current_user;")
 state['pg_final_sequence']=psql('SELECT last_value,is_called FROM catalog.products_id_seq;')
 for args in [('get','deployments'),('get','pods','-o','wide'),('get','services'),('get','endpointslices'),('get','hpa'),('describe','hpa',DEP),('top','pods','--containers'),('top','nodes'),('get','events','--sort-by=.lastTimestamp')]:k(*args)
 h=kj('get','hpa',DEP);assert any(c['type']=='ScalingActive' and c['status']=='True' for c in h['status']['conditions'])
 assert h['spec']['minReplicas']==1 and h['spec']['maxReplicas']==6 and h['spec']['metrics'][0]['containerResource']['target']['averageUtilization']==70
 state['hpa_final']=h
 state['after']=historical();assert state['after']==state['before'],'Historical configuration/data/offsets diverged'
 inv=json.loads((W/'docs/lab9/R00/INVENTAIRE_TECHNIQUE.json').read_text(encoding='utf-8'))
 assert all(hashlib.sha256((W/f).read_bytes()).hexdigest()==sha for f,sha in inv['code_hashes'].items())
 original=W.parent/'API-Gateway-and-Service-Discovery';assert all(hashlib.sha256((original/f).read_bytes()).hexdigest()==sha for f,sha in inv['analytics_hashes_before'].items())
 # Small regression suite only; no tests against the historical databases/topics.
 env=os.environ.copy();env['JAVA_HOME']=r'C:\Program Files\Eclipse Adoptium\jdk-17.0.17.10-hotspot';env['PATH']=env['JAVA_HOME']+'\\bin;'+env['PATH'];env['MAVEN_OPTS']='-Xmx256m'
 command=['cmd','/c','mvnw.cmd','-o','--batch-mode','--no-transfer-progress','-Dtest=ProductServiceEventsTest,ProductEventPublicationTest,ProductEventContractTest','-DargLine=-Xmx192m','test']
 proc=subprocess.run(command,cwd=S,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=180)
 (D/'TESTS_MAVEN.log').write_text(proc.stdout+'\n'+proc.stderr,encoding='utf-8');state['maven_exit']=proc.returncode;assert proc.returncode==0,proc.stdout[-1500:]
 state['preservation_pass']=True;state['finalized']=stamp();persist()
 print('Final Kafka 3/3, historical fingerprints/SQL/offsets identical, regression tests pass',flush=True)
if __name__=='__main__':main()
