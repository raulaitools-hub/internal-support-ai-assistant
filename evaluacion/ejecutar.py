"""Evaluación exploratoria reproducible; nunca imprime claves ni contenido del .env."""
import argparse, json, os, sys, time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'backend'))
parser=argparse.ArgumentParser()
parser.add_argument('--mode',choices=['rules','gemini'],default='rules')
parser.add_argument('--output',required=True)
parser.add_argument('--cases',default=str(root/'evaluacion'/'casos.json'))
args=parser.parse_args()
os.environ['AI_MODE']='gemini' if args.mode=='gemini' else 'demo'
os.environ['DATABASE_PATH']=str(root/'evaluacion'/'.evaluacion.db')
import main
cases=json.loads(Path(args.cases).read_text(encoding='utf-8'))
results=[]
for case in cases:
 started=time.monotonic()
 try:
  initial={'subject':case['subject'],'description':case['description']}
  state=main.classify(initial) if args.mode=='rules' else main.graph.invoke(initial)
  sources=state.get('sources') or []
  item={'id':case['id'],'route':state['route'],'source':sources[0]['id'] if sources else None,'draft':state.get('draft'),'reason':state.get('reason'),'coverage':state.get('coverage'),'coverage_error':state.get('coverage_error'),'error':None}
 except Exception as exc:
  item={'id':case['id'],'route':None,'source':None,'draft':None,'reason':None,'error':type(exc).__name__}
 item['seconds']=round(time.monotonic()-started,2)
 item['route_correct']=item['route']==case['expected_route'] if not item['error'] else None
 item['source_correct']=item['source']==case['expected_source'] if not item['error'] else None
 results.append(item)
 print(f"{item['id']} route={item['route']} source={item['source']} coverage={item.get('coverage')} error={item['error']} {item['seconds']}s",flush=True)
Path(args.output).write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
