from pathlib import Path
import json,time,urllib.request,urllib.parse,urllib.error,ssl,base64
w=Path(__file__).resolve().parents[5];r=w/'runtime-data/lab9-final';d=w/'docs/lab9/FINAL'
base='http://127.0.0.1:18090'
def request(path,data=None,token=None,method=None):
 headers={}
 if token:headers['Authorization']='Bearer '+token
 if isinstance(data,dict):data=json.dumps(data).encode();headers['Content-Type']='application/json'
 req=urllib.request.Request(base+path,data=data,headers=headers,method=method)
 with urllib.request.urlopen(req,timeout=20) as res:
  body=res.read();return json.loads(body) if body else None
admin=request('/realms/master/protocol/openid-connect/token',urllib.parse.urlencode({'grant_type':'password','client_id':'admin-cli','username':'lab9-admin','password':(r/'kc_admin').read_text()}).encode())['access_token']
client=request('/admin/realms/lab9-catalog/clients?clientId=supplier-a',token=admin)[0]
original=dict(client.get('attributes',{}));client['attributes']={**original,'access.token.lifespan':'1'}
request('/admin/realms/lab9-catalog/clients/'+client['id'],client,admin,'PUT')
try:
 issued=request('/realms/lab9-catalog/protocol/openid-connect/token',urllib.parse.urlencode({'grant_type':'client_credentials','client_id':'supplier-a','client_secret':(r/'supplier_a').read_text()}).encode());token=issued['access_token'];claims=json.loads(base64.urlsafe_b64decode(token.split('.')[1]+'=='));assert issued['expires_in']<=2
 while time.time()<=claims['exp']+62:time.sleep(1)
 c=ssl.create_default_context(cafile=str(r/'tls/ca.crt'));c.load_cert_chain(str(r/'tls/gateway.crt'),str(r/'tls/gateway.key'))
 req=urllib.request.Request('https://127.0.0.1:18443/supplier/products',data=b'{"name":"must-not-exist","category":"LAB9","price":1}',headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},method='POST')
 try:
  with urllib.request.urlopen(req,context=c,timeout=15) as res:code=res.status
 except urllib.error.HTTPError as e:code=e.code
 assert code==401
 (d/'EXPIRATION_KEYCLOAK_REELLE.json').write_text(json.dumps({'test':'Genuine Keycloak RS256 access token expired beyond validator clock tolerance','issued_ttl_seconds':issued['expires_in'],'elapsed_after_exp_seconds':round(time.time()-claims['exp'],1),'status':code,'pass':True},indent=2),encoding='utf-8');print('Authentic expired Keycloak token rejected HTTP401')
finally:
 admin=request('/realms/master/protocol/openid-connect/token',urllib.parse.urlencode({'grant_type':'password','client_id':'admin-cli','username':'lab9-admin','password':(r/'kc_admin').read_text()}).encode())['access_token']
 client['attributes']={**original,'access.token.lifespan':'300'};request('/admin/realms/lab9-catalog/clients/'+client['id'],client,admin,'PUT')
