"""Isolated integration overlay, original shared Gateway files are never edited.
The real Gateway router and discovery execute with a configured TLS HTTPX client.
"""
import ssl,os,httpx
context=ssl.create_default_context(cafile="/lab9/tls/ca.crt")
mode=os.getenv("LAB9_CERT_MODE","valid")
if mode!="none":
 prefix="gateway" if mode=="valid" else "untrusted"
 context.load_cert_chain("/lab9/tls/"+prefix+".crt","/lab9/tls/"+prefix+".key")
Original=httpx.AsyncClient
class MutualTLSClient(Original):
 def __init__(self,*args,**kwargs):
  kwargs["verify"]=context
  super().__init__(*args,**kwargs)
httpx.AsyncClient=MutualTLSClient
import registry
registry.services["catalog-service"]="https://catalog-service:8443"
from main import app
