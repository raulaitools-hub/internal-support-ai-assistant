import os
import tempfile
from pathlib import Path

_temp=tempfile.TemporaryDirectory()
DB=Path(_temp.name)/'test.db'
os.environ['DATABASE_PATH']=str(DB)
os.environ['AI_MODE']='demo'
from fastapi.testclient import TestClient
from main import app
client=TestClient(app)

def test_draft_review_and_persistence():
 response=client.post('/api/tickets',json={'subject':'Error de VPN','description':'No puedo conectar por un error de autenticación'})
 assert response.status_code==201
 ticket=response.json()
 assert ticket['status']=='Pendiente de revisión'
 assert ticket['result']['sources'][0]['id']=='vpn'
 assert ticket['result']['draft']
 reviewed=client.post(f"/api/tickets/{ticket['id']}/review",json={'decision':'approve','final_text':'Texto revisado por soporte'})
 assert reviewed.json()['status']=='Aprobado'
 assert client.get(f"/api/tickets/{ticket['id']}").json()['final_text']=='Texto revisado por soporte'
 assert client.post(f"/api/tickets/{ticket['id']}/review",json={'decision':'escalate'}).status_code==409

def test_sensitive_and_unknown_are_escalated():
 for subject,description in [('Acceso','Necesito permisos de administrador'),('Consulta','Me gustaría reservar una sala')]:
  ticket=client.post('/api/tickets',json={'subject':subject,'description':description}).json()
  assert ticket['result']['route']=='escalate'
  assert not ticket['result'].get('draft')
  assert client.post(f"/api/tickets/{ticket['id']}/review",json={'decision':'approve','final_text':'algo'}).status_code==422
  assert client.post(f"/api/tickets/{ticket['id']}/review",json={'decision':'escalate'}).json()['status']=='Derivado'

def test_failed_provider_is_recorded(monkeypatch):
 import main
 monkeypatch.setattr(main,'MODE','gemini')
 monkeypatch.delenv('GEMINI_API_KEY',raising=False)
 monkeypatch.delenv('GOOGLE_API_KEY',raising=False)
 response=client.post('/api/tickets',json={'subject':'VPN','description':'No puedo conectar con la VPN'})
 assert response.json()['status']=='Pendiente de revisión'
 assert response.json()['result']['route']=='escalate'
 assert not response.json()['result'].get('draft')

def test_uncovered_requests_are_not_answered_from_matching_words():
 for subject,description in [('VPN','La VPN va lenta y quiero cambiar de servidor'),('Seguridad','Recibí un correo sospechoso con mi contraseña'),('Aplicación','La aplicación de nóminas tiene un importe incorrecto')]:
  ticket=client.post('/api/tickets',json={'subject':subject,'description':description}).json()
  assert ticket['result']['route']=='escalate'
  assert not ticket['result'].get('draft')

def test_specific_recovery_intent_and_uncovered_incidents():
 import main
 cases=[('VPN','Olvidé la contraseña para conectarme a la VPN','draft','password'),('Seguridad','Mi contraseña está filtrada','escalate',None),('VPN','Quiero cambiar la región de la VPN','escalate',None),('Aplicación','La aplicación ya instalada se cierra sola','escalate',None)]
 for subject,description,route,source in cases:
  state=main.classify({'subject':subject,'description':description})
  assert state['route']==route
  assert (state.get('sources') or [None])[0] == (next(d for d in main.DOCS if d['id']==source) if source else None)

def test_coverage_gate_allows_only_verified_drafts(monkeypatch):
 import main
 monkeypatch.setattr(main,'MODE','gemini')
 monkeypatch.setattr(main,'assess_coverage_with_gemini',lambda s: main.CoverageAssessment(covered=False,sensitive_or_unsupported=False))
 result=main.graph.invoke({'subject':'VPN','description':'No funciona mi conexión VPN'})
 assert result['route']=='escalate' and result.get('sources')==[] and not result.get('draft')
 monkeypatch.setattr(main,'assess_coverage_with_gemini',lambda s: main.CoverageAssessment(covered=True,sensitive_or_unsupported=True))
 result=main.graph.invoke({'subject':'VPN','description':'No funciona mi conexión VPN'})
 assert result['route']=='escalate' and not result.get('draft')
 monkeypatch.setattr(main,'assess_coverage_with_gemini',lambda s: main.CoverageAssessment(covered=True,sensitive_or_unsupported=False))
 monkeypatch.setattr(main,'draft',lambda s: {'draft':'Propuesta de prueba'})
 # El grafo ya compiló el nodo de borrador; comprobamos directamente la puerta.
 assert main.verify_coverage({'sources':[main.DOCS[0]]})=={'coverage':'verified'}

def test_coverage_rate_limit_fails_closed_without_leaking_exception(monkeypatch):
 import main
 class RateLimit(Exception):
  code=429
 def fail(_):
  raise RateLimit('información que no debe registrarse')
 monkeypatch.setattr(main,'MODE','gemini')
 monkeypatch.setattr(main,'assess_coverage_with_gemini',fail)
 result=main.verify_coverage({'sources':[main.DOCS[0]]})
 assert result['route']=='escalate' and result['coverage_error']=='provider_429'
 assert 'información' not in str(result)

def test_reported_unsupported_cases_are_escalated():
 for subject,description in [('Seguridad','Han robado mi contraseña'),('VPN','Mi VPN se desconecta cada cinco minutos'),('Aplicación','Me denegaron la instalación del programa'),('Cuenta','Me robaron la contraseña y quiero recuperarla'),('VPN','La conexión VPN se corta constantemente'),('Software','La instalación no se completa y muestra un error'),('Cuenta','Un atacante accedió a mi clave corporativa'),('VPN','La VPN pierde la conexión constantemente')]:
  ticket=client.post('/api/tickets',json={'subject':subject,'description':description}).json()
  assert ticket['result']['route']=='escalate'
  assert not ticket['result'].get('draft')

def test_english_requests_and_language_validation():
 for subject,description,route,source in [
  ('VPN access','I cannot connect to the VPN','draft','vpn'),
  ('Password','I forgot my password for the VPN','draft','password'),
  ('Software','Please install an approved application','draft','software'),
  ('Security','My password was stolen','escalate',None),
  ('VPN','The VPN disconnects repeatedly','escalate',None),
  ('Software','The software installation was denied','escalate',None),
 ]:
  response=client.post('/api/tickets',json={'subject':subject,'description':description,'language':'en'})
  assert response.status_code==201
  result=response.json()['result']
  assert result['route']==route
  assert ((result.get('sources') or [{}])[0].get('id'))==source
  assert result['language']=='en'
 assert client.post('/api/tickets',json={'subject':'Hello','description':'A valid description','language':'fr'}).status_code==422
