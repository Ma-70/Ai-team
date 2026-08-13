import os, json, uuid, asyncio
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional, Any, List
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

KEY=os.getenv('AI_TEAM_API_KEY','change-me')
OPENAI_KEY=os.getenv('OPENAI_API_KEY','')
ANTHROPIC_KEY=os.getenv('ANTHROPIC_API_KEY','')
GEMINI_KEY=os.getenv('GEMINI_API_KEY','')
DATA=Path('data'); DATA.mkdir(exist_ok=True)

def now(): return datetime.now(timezone.utc).isoformat()
def load(n,d):
 p=DATA/n
 if not p.exists(): p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
 return json.loads(p.read_text(encoding='utf-8'))
def save(n,d): (DATA/n).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def auth(k):
 if k!=KEY: raise HTTPException(401,'Invalid API key')
DEFAULT=[
 {'id':'agent-01','name':'司令塔AI','provider':'openai','model':'gpt-5.6','role':'全体の指示・最終統合','system_prompt':'あなたは司令塔です。仕事を整理し、前の結果を統合してください。','enabled':True},
 {'id':'agent-02','name':'分析AI','provider':'anthropic','model':'claude-opus-5','role':'分析','system_prompt':'課題を分解し、事実、論点、リスクを整理してください。','enabled':True},
 {'id':'agent-03','name':'アイデアAI','provider':'google','model':'gemini-3.6-flash','role':'アイデア','system_prompt':'分析をもとに実行可能な案を作ってください。','enabled':True},
 {'id':'agent-04','name':'チェックAI','provider':'anthropic','model':'claude-opus-5','role':'検証','system_prompt':'内容を厳しくレビューし、問題点と修正案を示してください。','enabled':True}]
class Agent(BaseModel):
 id:str; name:str; provider:str='openai'; model:str=''; role:str=''; system_prompt:str=''; enabled:bool=True
class Task(BaseModel): title:str; input:Any; workflow:List[str]=Field(default_factory=list)

FRONTEND='''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AI TEAM</title><style>*{box-sizing:border-box}body{margin:0;background:#f4f6f8;color:#18202a;font-family:system-ui,sans-serif}header{background:#111827;color:#fff;padding:16px 20px;font-weight:700}main{max-width:1000px;margin:auto;padding:20px}.card{background:#fff;border:1px solid #ddd;border-radius:14px;padding:18px;margin:14px 0}input,textarea,select{width:100%;padding:10px;margin:5px 0;border:1px solid #ccd1d8;border-radius:8px;font:inherit}textarea{min-height:100px}button{border:0;border-radius:8px;padding:10px 14px;margin:5px;cursor:pointer}.go{background:#111827;color:#fff}.agent{border:1px solid #eee;padding:10px;margin:8px 0;border-radius:10px}.step{display:inline-block;background:#eef2f7;padding:8px;border-radius:20px;margin:4px}.item{border:1px solid #e5e7eb;padding:10px;margin:8px 0;border-radius:8px}pre{white-space:pre-wrap;background:#f7f8fa;padding:8px}</style><header>AI TEAM — Multi AI</header><main><div class=card><h2>AIメンバー</h2><div id=agents></div><button onclick=add()>＋ AI追加</button><button onclick=save()>設定を保存</button></div><div class=card><h2>仕事を依頼</h2><input id=title placeholder="仕事のタイトル"><textarea id=input placeholder="AIチームへの依頼内容"></textarea><div id=flow></div><button class=go onclick=create()>▶ 実行</button></div><div class=card><h2>タスク</h2><div id=tasks></div></div><div class=card><h2>AI間の引き継ぎ</h2><div id=msgs></div></div></main><script>const K='change-me';let A=[];async function api(u,o={}){o.headers={...(o.headers||{}),'X-API-Key':K};let r=await fetch(u,o);if(!r.ok)throw Error(await r.text());return r.json()}const e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));function draw(){agents.innerHTML=A.map((a,i)=>`<div class=agent><input value="${e(a.name)}" onchange="A[${i}].name=this.value"><select onchange="A[${i}].provider=this.value">${['openai','anthropic','google','custom'].map(x=>`<option ${a.provider==x?'selected':''}>${x}</option>`).join('')}</select><input value="${e(a.model)}" placeholder="モデル" onchange="A[${i}].model=this.value"><input value="${e(a.role)}" placeholder="役割" onchange="A[${i}].role=this.value"><textarea placeholder="システム指示" onchange="A[${i}].system_prompt=this.value">${e(a.system_prompt)}</textarea><label><input type=checkbox style="width:auto" ${a.enabled?'checked':''} onchange="A[${i}].enabled=this.checked">有効</label><button onclick="A.splice(${i},1);draw()">削除</button></div>`).join('');flow.innerHTML=A.filter(x=>x.enabled).map(x=>`<label class=step><input type=checkbox value="${x.id}" checked> ${e(x.name)}</label>`).join('')}function add(){A.push({id:'agent-'+Date.now(),name:'新しいAI',provider:'openai',model:'',role:'',system_prompt:'',enabled:true});draw()}async function save(){A=await api('/api/agents',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(A)});draw();alert('保存しました')}async function create(){let t=await api('/api/tasks',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({title:title.value||'無題',input:input.value,workflow:[...document.querySelectorAll('#flow input:checked')].map(x=>x.value)})});alert('AIチームが開始します');try{await api('/api/tasks/'+t.id+'/run',{method:'POST'});alert('完了しました')}catch(x){alert('実行エラー: '+x.message)}refresh()}async function refresh(){let[t,m]=await Promise.all([api('/api/tasks'),api('/api/messages')]);tasks.innerHTML=t.map(x=>`<div class=item><b>${e(x.title)}</b><pre>${e(x.output||JSON.stringify(x.input,null,2))}</pre></div>`).join('');msgs.innerHTML=m.slice(0,30).map(x=>`<div class=item><b>${e(x.sender)} → ${e(x.recipient)}</b><pre>${e(x.content)}</pre></div>`).join('')}api('/api/agents').then(x=>{A=x;draw();refresh()}).catch(x=>alert(x.message))</script></html>'''

app=FastAPI(title='AI Team Web App')
@app.get('/',response_class=HTMLResponse)
def home(): return FRONTEND
@app.get('/api/health')
def health(): return {'status':'ok','providers':{'openai':bool(OPENAI_KEY),'anthropic':bool(ANTHROPIC_KEY),'google':bool(GEMINI_KEY)}}
@app.get('/api/agents')
def get_agents(x_api_key:Optional[str]=None): auth(x_api_key); return load('agents.json',DEFAULT)
@app.put('/api/agents')
def put_agents(items:List[Agent],x_api_key:Optional[str]=None): auth(x_api_key); d=[x.model_dump() for x in items]; save('agents.json',d); return d
@app.get('/api/tasks')
def get_tasks(x_api_key:Optional[str]=None): auth(x_api_key); return load('tasks.json',[])
@app.get('/api/messages')
def get_messages(x_api_key:Optional[str]=None): auth(x_api_key); return load('messages.json',[])
async def call_ai(a,prompt):
 provider=a['provider']; model=a['model']; system=a.get('system_prompt') or a.get('role') or ''
 if provider=='openai':
  if not OPENAI_KEY: raise RuntimeError('OPENAI_API_KEY が未設定です')
  from openai import OpenAI; c=OpenAI(api_key=OPENAI_KEY)
  return await asyncio.to_thread(lambda:c.responses.create(model=model,instructions=system,input=prompt).output_text)
 if provider=='anthropic':
  if not ANTHROPIC_KEY: raise RuntimeError('ANTHROPIC_API_KEY が未設定です')
  import anthropic; c=anthropic.Anthropic(api_key=ANTHROPIC_KEY)
  def f():
   r=c.messages.create(model=model,max_tokens=4096,system=system,messages=[{'role':'user','content':prompt}]); return ''.join(getattr(b,'text','') for b in r.content if getattr(b,'type','')=='text')
  return await asyncio.to_thread(f)
 if provider=='google':
  if not GEMINI_KEY: raise RuntimeError('GEMINI_API_KEY が未設定です')
  from google import genai; c=genai.Client(api_key=GEMINI_KEY)
  return await asyncio.to_thread(lambda:c.models.generate_content(model=model,contents=prompt).text)
 raise RuntimeError('未対応のproviderです')
@app.post('/api/tasks')
def add_task(body:Task,x_api_key:Optional[str]=None):
 auth(x_api_key); d=load('tasks.json',[]); t={'id':str(uuid.uuid4()),'title':body.title,'input':body.input,'workflow':body.workflow,'status':'queued','current_agent':None,'output':None,'created_at':now()}; d.insert(0,t); save('tasks.json',d); return t
@app.post('/api/tasks/{tid}/run')
async def run_task(tid:str,x_api_key:Optional[str]=None):
 auth(x_api_key); tasks=load('tasks.json',[]); msgs=load('messages.json',[]); agents=load('agents.json',DEFAULT); t=next((x for x in tasks if x['id']==tid),None)
 if not t: raise HTTPException(404,'Task not found')
 amap={a['id']:a for a in agents}; wf=[amap[x] for x in t['workflow'] if x in amap and amap[x].get('enabled')]
 if not wf: raise HTTPException(400,'有効なAIがありません')
 context=str(t['input']); results=[]; t['status']='running'; save('tasks.json',tasks)
 try:
  for i,a in enumerate(wf):
   t['current_agent']=a['id']; save('tasks.json',tasks); prompt=f"仕事: {t['title']}\n元の依頼:\n{t['input']}\n前段の結果:\n{context}\n\nあなたの役割: {a.get('role','')}\n次のAIが使えるように、結論・根拠・注意点・引継ぎを明確にしてください。"; out=await call_ai(a,prompt); msgs.insert(0,{'id':str(uuid.uuid4()),'sender':a['name'],'recipient':wf[i+1]['name'] if i+1<len(wf) else 'USER','content':out,'task_id':tid,'created_at':now()}); save('messages.json',msgs); results.append(out); context=out
  t['status']='completed'; t['output']=results[-1]; t['current_agent']=None
 except Exception as ex: t['status']='error'; t['output']=str(ex); t['current_agent']=None
 t['updated_at']=now(); save('tasks.json',tasks)
 if t['status']=='error': raise HTTPException(500,t['output'])
 return {'task':t,'results':results}
