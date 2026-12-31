"""Catalog-only LAB9 integration recipe. Credentials stay under ignored runtime-data.
Run stages infra, tests, regression. Never uses historical databases for writes.
"""
from pathlib import Path
import base64,datetime,hashlib,hmac,json,os,secrets,shutil,socket,ssl,subprocess,sys,time,urllib.request,urllib.error,urllib.parse,xml.etree.ElementTree as ET
W=Path(__file__).resolve().parents[5];S=W/'services/catalog-service';P=S/'kubernetes/lab9/final';R=W/'runtime-data/lab9-final';D=W/'docs/lab9/FINAL'
R.mkdir(parents=True,exist_ok=True);D.mkdir(parents=True,exist_ok=True)
JP=D/'PREUVES_EXECUTION.json';log=json.loads(JP.read_text()) if JP.exists() else []
SP=R/'state.json';state=json.loads(SP.read_text()) if SP.exists() else {}
def save(): SP.write_text(json.dumps(state,indent=2),encoding='utf-8');JP.write_text(json.dumps(log,indent=2,ensure_ascii=False),encoding='utf-8')
def run(args,input=None,check=True,timeout=90,private=False,cwd=W,env=None):
 t=datetime.datetime.now().astimezone().isoformat()
 p=subprocess.run([str(x) for x in args],input=input,cwd=cwd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout)
 log.append({'time':t,'command':[str(x) for x in args],'exit':p.returncode,'stdout':'[PRIVATE]' if private else p.stdout,'stderr':'[PRIVATE]' if private else p.stderr});save()
 if check and p.returncode: raise RuntimeError(str(args[:4])+' failed: '+('[PRIVATE]' if private else p.stderr[-1200:]))
 return p
def d(*a,**kw):return run(['docker',*a],**kw)
def secret(name,n=36):
 p=R/name
 if not p.exists():p.write_text(secrets.token_urlsafe(n),encoding='utf-8')
 return p.read_text().strip()
def wait(url,context=None,timeout=180):
 end=time.time()+timeout
 while time.time()<end:
  try:
   with urllib.request.urlopen(url,context=context,timeout=4) as r:
    if r.status==200:return
  except Exception:time.sleep(2)
 raise RuntimeError('Not ready: '+url)
def port(n):
 with socket.socket() as s:
  try:s.bind(('127.0.0.1',n))
  except OSError:raise RuntimeError('Required isolated port busy: '+str(n))
def java17():
 candidate=os.environ.get('JAVA_HOME')
 if candidate and Path(candidate).exists() and '17' in candidate:return Path(candidate)
 paths=list((Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Eclipse Adoptium').glob('jdk-17*'))
 if not paths:raise RuntimeError('Select an existing JDK 17 with JAVA_HOME')
 return paths[0]
def certs():
 T=R/'tls';T.mkdir(exist_ok=True);o=shutil.which('openssl') or str(Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Git/usr/bin/openssl.exe');keytool=str(java17()/'bin/keytool.exe')
 if (T/'server.p12').exists():return
 for prefix in ['ca','rogue-ca']:
  run([o,'req','-x509','-newkey','rsa:2048','-nodes','-sha256','-days','3','-subj','/CN=LAB9 '+prefix,'-addext','basicConstraints=critical,CA:TRUE','-addext','keyUsage=critical,keyCertSign,cRLSign','-keyout',T/(prefix+'.key'),'-out',T/(prefix+'.crt')],timeout=30)
 for name,ca,usage,san in [('catalog','ca','serverAuth','DNS:catalog-service,DNS:localhost,IP:127.0.0.1'),('gateway','ca','clientAuth','URI:spiffe://lab9/gateway'),('untrusted','rogue-ca','clientAuth','URI:spiffe://lab9/untrusted')]:
  run([o,'req','-new','-newkey','rsa:2048','-nodes','-subj','/CN='+name,'-keyout',T/(name+'.key'),'-out',T/(name+'.csr')],timeout=30)
  ext=T/(name+'.ext');ext.write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage='+usage+'\nsubjectAltName='+san+'\n')
  run([o,'x509','-req','-in',T/(name+'.csr'),'-CA',T/(ca+'.crt'),'-CAkey',T/(ca+'.key'),'-CAcreateserial','-days','2','-sha256','-extfile',ext,'-out',T/(name+'.crt')],timeout=30)
  run([o,'verify','-CAfile',T/(ca+'.crt'),'-purpose','sslserver' if name=='catalog' else 'sslclient',T/(name+'.crt')])
  run([o,'x509','-in',T/(name+'.crt'),'-noout','-subject','-issuer','-dates','-fingerprint','-sha256','-ext','subjectAltName,extendedKeyUsage'])
 pw=secret('tls_password');(T/'password').write_text(pw)
 run([o,'pkcs12','-export','-inkey',T/'catalog.key','-in',T/'catalog.crt','-certfile',T/'ca.crt','-name','catalog','-out',T/'server.p12','-passout','file:'+str(T/'password')])
 run([keytool,'-importcert','-noprompt','-alias','lab9-ca','-file',T/'ca.crt','-keystore',T/'trust.p12','-storetype','PKCS12','-storepass:file',T/'password'])
 # Protect host keys with an ACL scoped to the current user and SYSTEM, recursively to the private directory only.
 who=run(['whoami']).stdout.strip();run(['icacls',str(R),'/inheritance:r','/grant:r',who+':(OI)(CI)F','SYSTEM:(OI)(CI)F'])
def infra():
 assert run(['git','branch','--show-current']).stdout.strip()=='ayoub/lab9-catalog-resilience-security'
 certs()
 for name in ['lab9-final-postgres','lab9-keycloak','lab9-final-catalog']:
  if d('container','inspect',name,check=False,private=True).returncode==0:raise RuntimeError('Existing final resource; do not reset: '+name)
 for n in [18443,18090,18091]:port(n)
 baseline=W/'runtime-data/lab9-r01/state.json'
 state['before_final_historical']=json.loads(baseline.read_text(encoding='utf-8'))['after'] if baseline.exists() else {'note':'No local historical snapshot: do not claim historical comparison on this fresh clone.'}
 state['network']=os.getenv('LAB9_DOCKER_NETWORK','lab6-catalog-it-20131415_dsbd-network')
 state['topic']='lab9-final-catalog-'+secrets.token_hex(4)
 d('exec',os.getenv('LAB9_KAFKA_CONTAINER','lab6-catalog-it-20131415-kafka-1'),'/opt/kafka/bin/kafka-topics.sh','--bootstrap-server','kafka:9092','--create','--topic',state['topic'],'--partitions','1','--replication-factor','1','--config','retention.ms=604800000')
 # Private Keycloak realm import; only its template (without credentials) is shipped.
 scopes=[{'name':n,'protocol':'openid-connect','attributes':{'include.in.token.scope':'true','display.on.consent.screen':'false'}} for n in ['catalog:products:create','catalog:products:update-own']]
 clients=[]
 for suffix,scope in [('a',[x['name'] for x in scopes]),('b',[x['name'] for x in scopes]),('noscope',[])]:
  mapper=lambda name,typ,config:{'name':name,'protocol':'openid-connect','protocolMapper':typ,'consentRequired':False,'config':config}
  clients.append({'clientId':'supplier-'+suffix,'secret':secret('supplier_'+suffix),'enabled':True,'protocol':'openid-connect','publicClient':False,'serviceAccountsEnabled':True,'standardFlowEnabled':False,'directAccessGrantsEnabled':False,'fullScopeAllowed':False,'defaultClientScopes':scope,'optionalClientScopes':[], 'protocolMappers':[
   mapper('supplier identity','oidc-hardcoded-claim-mapper',{'claim.name':'supplier_id','claim.value':'supplier-'+suffix,'jsonType.label':'String','access.token.claim':'true','id.token.claim':'false'}),
   mapper('catalog audience','oidc-audience-mapper',{'included.custom.audience':'catalog-suppliers','access.token.claim':'true','id.token.claim':'false'})]})
 realm={'realm':'lab9-catalog','enabled':True,'sslRequired':'none','accessTokenLifespan':300,'defaultDefaultClientScopes':[],'defaultOptionalClientScopes':[],'clientScopes':scopes,'clients':clients}
 (R/'realm.json').write_text(json.dumps(realm),encoding='utf-8')
 template=json.loads(json.dumps(realm))
 for c in template['clients']:c['secret']='${GENERATE_PRIVATE_CLIENT_SECRET}'
 (P/'keycloak-realm.template.json').write_text(json.dumps(template,indent=2),encoding='utf-8')
 admin=secret('pg_admin');app=secret('pg_app');jwt=base64.b64encode(secrets.token_bytes(48)).decode();(R/'jwt').write_text(jwt)
 (R/'pg_admin').write_text(admin);(R/'pg_app').write_text(app)
 init=R/'pg-init';init.mkdir(exist_ok=True)
 for f in ['10-init-catalog.sh','20-catalog.sql']:(init/f).write_bytes((S/'docker/postgresql'/f).read_text().encode('utf-8'))
 d('run','-d','--name','lab9-final-postgres','--label','lab9.catalog.final=true','--network',state['network'],'--memory','256m','--cpus','0.5','-e','POSTGRES_DB=catalog_db','-e','POSTGRES_USER=catalog_admin','-e','POSTGRES_PASSWORD_FILE=/run/secrets/catalog_admin_password','-e','POSTGRES_INITDB_ARGS=--auth-host=scram-sha-256','-v','lab9_final_catalog_pgdata:/var/lib/postgresql/data','-v',str(R/'pg_admin')+':/run/secrets/catalog_admin_password:ro','-v',str(R/'pg_app')+':/run/secrets/catalog_app_password:ro','-v',str(init)+':/docker-entrypoint-initdb.d:ro','postgres:17-bookworm')
 (R/'kc.env').write_text('KC_BOOTSTRAP_ADMIN_USERNAME=lab9-admin\nKC_BOOTSTRAP_ADMIN_PASSWORD='+secret('kc_admin')+'\nJAVA_OPTS_KC_HEAP=-Xms64m -Xmx256m\nKC_HOSTNAME=http://lab9-keycloak:8080\n')
 d('run','-d','--name','lab9-keycloak','--label','lab9.catalog.final=true','--network',state['network'],'--memory','512m','--cpus','1','-p','127.0.0.1:18090:8080','--env-file',str(R/'kc.env'),'-v',str(R/'realm.json')+':/opt/keycloak/data/import/realm.json:ro','quay.io/keycloak/keycloak:26.8.4','start-dev','--import-realm')
 wait('http://127.0.0.1:18090/realms/lab9-catalog/.well-known/openid-configuration',timeout=240)
 for _ in range(45):
  if d('exec','lab9-final-postgres','pg_isready','-U','catalog_app','-d','catalog_db',check=False).returncode==0:break
  time.sleep(2)
 sql((P/'supplier-ownership.sql').read_text())
 state['initial_rows']=json.loads(sql("SELECT json_agg(t ORDER BY id) FROM (SELECT * FROM catalog.products) t;"));assert len(state['initial_rows'])==6
 build=R/'build';build.mkdir(exist_ok=True);shutil.copy2(S/'target/catalog-service-0.0.1-SNAPSHOT.jar',build/'catalog-service.jar');shutil.copy2(P/'Dockerfile.runtime',build/'Dockerfile')
 d('build','--pull=false','-t','catalog-service:lab9-security',str(build),timeout=180)
 env={'SPRING_PROFILES_ACTIVE':'postgresql,supplier-oauth','CATALOG_DATABASE_URL':'jdbc:postgresql://lab9-final-postgres:5432/catalog_db?currentSchema=catalog','CATALOG_DATABASE_USER':'catalog_app','CATALOG_DATABASE_PASSWORD_FILE':'/run/secrets/catalog_app_password','MSOA_JWT_SECRET':jwt,'KAFKA_BOOTSTRAP_SERVERS':os.getenv('LAB9_KAFKA_BOOTSTRAP','kafka:9092'),'CATALOG_EVENTS_TOPIC':state['topic'],'CATALOG_OAUTH_ISSUER':'http://lab9-keycloak:8080/realms/lab9-catalog','CATALOG_OAUTH_JWKS_URI':'http://lab9-keycloak:8080/realms/lab9-catalog/protocol/openid-connect/certs','CATALOG_PORT':'8443','SERVER_SSL_ENABLED':'true','SERVER_SSL_KEY_STORE':'file:/lab9/tls/server.p12','SERVER_SSL_KEY_STORE_TYPE':'PKCS12','SERVER_SSL_KEY_STORE_PASSWORD':secret('tls_password'),'SERVER_SSL_TRUST_STORE':'file:/lab9/tls/trust.p12','SERVER_SSL_TRUST_STORE_TYPE':'PKCS12','SERVER_SSL_TRUST_STORE_PASSWORD':secret('tls_password'),'SERVER_SSL_CLIENT_AUTH':'need','SERVER_SSL_ENABLED_PROTOCOLS':'TLSv1.3,TLSv1.2','JAVA_TOOL_OPTIONS':'-Xms64m -Xmx192m -XX:MaxMetaspaceSize=160m -XX:ReservedCodeCacheSize=48m -XX:ActiveProcessorCount=1 -XX:+ExitOnOutOfMemoryError'}
 (R/'catalog.env').write_text('\n'.join(k+'='+v for k,v in env.items())+'\n')
 d('run','-d','--name','lab9-final-catalog','--network',state['network'],'--network-alias','catalog-service','--label','lab9.catalog.final=true','--memory','512m','--cpus','1','-p','127.0.0.1:18443:8443','--env-file',str(R/'catalog.env'),'-v',str(R/'pg_app')+':/run/secrets/catalog_app_password:ro','-v',str(R/'tls')+':/lab9/tls:ro','--health-cmd','curl --cacert /lab9/tls/ca.crt --cert /lab9/tls/gateway.crt --key /lab9/tls/gateway.key --fail --silent https://localhost:8443/products >/dev/null','catalog-service:lab9-security')
 wait('https://127.0.0.1:18443/products',ctx())
 state['infra_ready']=True;save();print('Final Catalog mTLS/OAuth, PostgreSQL, Keycloak ready',flush=True)
def sql(q):
 shell='export PGPASSWORD="$(cat /run/secrets/catalog_app_password)"; exec psql -X -w -h 127.0.0.1 -U catalog_app -d catalog_db -v ON_ERROR_STOP=1 -At'
 return d('exec','-i','lab9-final-postgres','sh','-ec',shell,input=q).stdout.strip()
def ctx(mode='valid'):
 c=ssl.create_default_context(cafile=str(R/'tls/ca.crt'))
 if mode!='none':
  n='gateway' if mode=='valid' else 'untrusted';c.load_cert_chain(str(R/'tls'/(n+'.crt')),str(R/'tls'/(n+'.key')))
 return c
def token(role='ADMIN',expired=False,bad=False,claims=None):
 enc=lambda x:base64.urlsafe_b64encode(x).rstrip(b'=')
 payload={'sub':'lab9-local-admin-test','role':role,'iat':int(time.time())-1,'exp':int(time.time())+300 if not expired else int(time.time())-180}
 if claims:payload.update(claims)
 body=enc(b'{"alg":"HS256","typ":"JWT"}')+b'.'+enc(json.dumps(payload).encode())
 key=secrets.token_bytes(48) if bad else base64.b64decode((R/'jwt').read_text())
 return (body+b'.'+enc(hmac.new(key,body,hashlib.sha256).digest())).decode()
def call(method,path,token=None,body=None,mode='valid',base='https://127.0.0.1:18443'):
 headers={}
 if token:headers['Authorization']='Bearer '+token
 if body is not None:headers['Content-Type']='application/json'
 req=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers=headers,method=method)
 try:
  with urllib.request.urlopen(req,context=ctx(mode) if base.startswith('https') else None,timeout=20) as r:return r.status,r.read().decode()
 except urllib.error.HTTPError as e:return e.code,e.read().decode()
def oauth(client):
 data=urllib.parse.urlencode({'grant_type':'client_credentials','client_id':'supplier-'+client,'client_secret':secret('supplier_'+client)}).encode()
 with urllib.request.urlopen('http://127.0.0.1:18090/realms/lab9-catalog/protocol/openid-connect/token',data=data,timeout=15) as r:out=json.load(r)
 t=out['access_token'];c=json.loads(base64.urlsafe_b64decode(t.split('.')[1]+'=='))
 log.append({'time':datetime.datetime.now().astimezone().isoformat(),'action':'Keycloak real token issued, token omitted','client':client,'issuer':c['iss'],'aud':c.get('aud'),'scope':c.get('scope'),'supplier_id':c.get('supplier_id'),'expires_in':out['expires_in']});save();return t
def gateway(mode):
 name='lab9-final-gateway-'+mode
 ip=json.loads(d('inspect','lab9-final-catalog',private=True).stdout)[0]['NetworkSettings']['Networks'][state['network']]['IPAddress']
 port(18091)
 exists=d('container','inspect',name,check=False,private=True).returncode==0
 if exists:d('start',name)
 else:d('run','-d','--name',name,'--label','lab9.catalog.final=true','--network',state['network'],'--add-host','catalog-service:'+ip,'--memory','128m','--cpus','0.5','-p','127.0.0.1:18091:8080','-e','LAB9_CERT_MODE='+mode,'-v',str(R/'tls')+':/lab9/tls:ro','-v',str(P/'gateway_mtls.py')+':/lab9/gateway_mtls.py:ro','--entrypoint','sh','mouadboulatar/dsbd-gateway:v2','-ec','export PYTHONPATH=/lab9:/app; exec uvicorn gateway_mtls:app --host 0.0.0.0 --port 8080')
 try:
  wait('http://127.0.0.1:18091/health',timeout=45)
  code,body=call('GET','/catalog/products',base='http://127.0.0.1:18091')
  return {'gateway_mode':mode,'status':code,'products':len(json.loads(body)) if code==200 else None,'response':None if code==200 else body}
 finally:
  d('logs',name,check=False);d('stop','--time','5',name)
def tests():
 assert state.get('infra_ready');out={};checks=[]
 def check(name,expected,method,path,t=None,body=None):
  code,text=call(method,path,t,body);row={'test':name,'expected':expected,'actual':code,'pass':code==expected};checks.append(row);log.append(row);save()
  assert row['pass'],row
  return json.loads(text) if text.strip() else None
 body={'name':'LAB9 final fixture','category':'LAB9','price':12.50,'image':'','description':'Isolated integration data'}
 out['public_count']=len(check('public direct Catalog no token',200,'GET','/products'));assert out['public_count']==6
 for name,t,expected in [('no JWT',None,401),('invalid signature',token(bad=True),401),('expired JWT',token(expired=True),401),('USER role',token('USER'),403)]:check(name,expected,'POST','/products',t,body)
 admin=token();created=check('ADMIN create',201,'POST','/products',admin,body);aid=created['id'];check('ADMIN update price',200,'PUT','/products/'+str(aid),admin,{**body,'price':19.75});check('ADMIN delete',204,'DELETE','/products/'+str(aid),admin)
 out['jwt']=checks.copy();checks.clear()
 # Full service-to-service communication through the REAL Gateway router.
 out['mtls']=[]
 for mode,status in [('valid',200),('none',500),('untrusted',500)]:
  result=gateway(mode);assert result['status']==status,result;out['mtls'].append(result)
 # Direct TLS handshake evidence distinguishes TLS rejection from JWT authorization.
 out['tls_direct']=[]
 for mode in ['none','untrusted']:
  try:call('GET','/products',mode=mode);raise AssertionError('TLS unexpectedly accepted')
  except (urllib.error.URLError,ssl.SSLError,ConnectionError) as e:out['tls_direct'].append({'mode':mode,'rejected':True,'error':str(e)})
 a=oauth('a');b=oauth('b');none=oauth('noscope')
 first=check('supplier A create',201,'POST','/supplier/products',a,{**body,'name':'Supplier A LAB9'});pa=first['id']
 second=check('supplier B create',201,'POST','/supplier/products',b,{**body,'name':'Supplier B LAB9'});pb=second['id']
 check('supplier A updates own',200,'PUT','/supplier/products/'+str(pa),a,{**body,'name':'Supplier A updated'})
 check('supplier A cannot edit B',403,'PUT','/supplier/products/'+str(pb),a,body)
 check('supplier B cannot edit A',403,'PUT','/supplier/products/'+str(pa),b,body)
 check('supplier cannot claim historic product',403,'PUT','/supplier/products/1',a,body)
 check('supplier no scope cannot create',403,'POST','/supplier/products',none,body)
 check('supplier cannot delete',403,'DELETE','/supplier/products/'+str(pa),a)
 check('supplier cannot use ADMIN create',403,'POST','/products',a,body)
 check('supplier cannot use ADMIN delete',403,'DELETE','/products/'+str(pb),a)
 check('supplier malformed token',401,'POST','/supplier/products','invalid',body)
 # Authentic RS256 token mutated -> signature rejection, no trusted token forgery.
 part=a.split('.');part[1]=base64.urlsafe_b64encode(json.dumps({'iss':'http://lab9-keycloak:8080/realms/lab9-catalog','exp':int(time.time())-180}).encode()).rstrip(b'=').decode()
 check('OAuth altered payload',401,'POST','/supplier/products','.'.join(part),body)
 # Immutable association from validated identity, absent for old products.
 owners=sql('SELECT product_id,supplier_id FROM catalog.supplier_product_ownership ORDER BY product_id;');assert str(pa)+'|supplier-a' in owners and str(pb)+'|supplier-b' in owners
 out['ownership_rows']=owners
 check('ADMIN deletes A fixture',204,'DELETE','/products/'+str(pa),admin)
 check('ADMIN deletes B fixture',204,'DELETE','/products/'+str(pb),admin)
 out['oauth']=checks.copy();out['final_rows']=json.loads(sql('SELECT json_agg(t ORDER BY id) FROM (SELECT * FROM catalog.products) t;'));assert out['final_rows']==state['initial_rows']
 assert sql('SELECT count(*) FROM catalog.supplier_product_ownership;')=='0'
 out['pg_version']=sql('SHOW server_version;');out['pg_integrity']=sql('SELECT count(*),count(DISTINCT id),bool_and(price>=0) FROM catalog.products;')
 state['tests']=out;save();(D/'RESULTATS_SECURITE.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8');print('JWT, real Gateway mTLS positive/negative, OAuth ownership all passed',flush=True)
def regression():
 env=os.environ.copy();env['JAVA_HOME']=str(java17());env['PATH']=env['JAVA_HOME']+'\\bin;'+env['PATH'];env['MAVEN_OPTS']='-Xmx256m';key=base64.b64encode(secrets.token_bytes(64)).decode();env['MSOA_JWT_SECRET']=key;env['CATALOG_SECURITY_TEST_SECRET']=key
 p=run(['cmd','/c','mvnw.cmd','-o','--batch-mode','--no-transfer-progress','-DargLine=-Xmx256m','test'],cwd=S,env=env,check=False,timeout=300)
 (D/'TESTS_MAVEN_FINAL.log').write_text(p.stdout+'\n'+p.stderr,encoding='utf-8');counts={k:0 for k in ['tests','errors','failures','skipped']}
 for f in (S/'target/surefire-reports').glob('TEST-*.xml'):
  x=ET.parse(f).getroot()
  for k in counts:counts[k]+=int(x.attrib[k])
 state['maven']={'exit':p.returncode,**counts};save();assert p.returncode==0;print(json.dumps(state['maven']),flush=True)
if __name__=='__main__':globals()[sys.argv[1]]()
