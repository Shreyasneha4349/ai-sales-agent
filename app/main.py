from datetime import datetime, timedelta, timezone
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from . import database as db
from .agent import respond
from .catalog import PRODUCTS

@asynccontextmanager
async def lifespan(app):
    db.init_db()
    yield

app=FastAPI(title='AI Sales Agent',version='1.0.0',description='End-to-end sales assistant demo with grounded catalog retrieval, lead CRM and reporting.',lifespan=lifespan)
STATIC=Path(__file__).parent/'static'
app.mount('/static',StaticFiles(directory=STATIC),name='static')

class LeadIn(BaseModel):
    name:str=Field(min_length=1,max_length=100)
    email:str|None=None
    company:str|None=None
    budget:float|None=Field(default=None,ge=0)
    need:str|None=None
    timeline:str|None=None
    consent:bool=True
class MessageIn(BaseModel): message:str=Field(min_length=1,max_length=4000)
class FollowupIn(BaseModel):
    due_at:str|None=None
    channel:str='email'
    note:str=Field(min_length=1,max_length=500)

@app.get('/')
def home(): return FileResponse(STATIC/'index.html')
@app.get('/api/health')
def health(): return {'status':'ok','service':'ai-sales-agent'}
@app.get('/api/products')
def products(): return PRODUCTS
@app.post('/api/leads')
def create_lead(data:LeadIn): return db.create_lead(data.model_dump())
@app.get('/api/leads')
def leads(): return db.list_leads()
@app.get('/api/leads/{lead_id}')
def lead(lead_id:int):
    item=db.get_lead(lead_id)
    if not item: raise HTTPException(404,'Lead not found')
    return {'lead':item,'messages':db.get_messages(lead_id)}
@app.post('/api/leads/{lead_id}/messages')
async def chat(lead_id:int,data:MessageIn):
    if not db.get_lead(lead_id): raise HTTPException(404,'Lead not found')
    try: return await respond(lead_id,data.message)
    except ValueError as e: raise HTTPException(400,str(e))
@app.post('/api/leads/{lead_id}/followups')
def followup(lead_id:int,data:FollowupIn):
    lead=db.get_lead(lead_id)
    if not lead: raise HTTPException(404,'Lead not found')
    if not lead['consent'] or lead['status']=='opted_out': raise HTTPException(409,'Cannot schedule follow-up: customer has opted out.')
    due=data.due_at or (datetime.now(timezone.utc)+timedelta(days=2)).isoformat(timespec='minutes')
    fid=db.schedule_followup(lead_id,due,data.channel,data.note)
    return {'id':fid,'status':'scheduled','due_at':due,'channel':data.channel}
@app.patch('/api/leads/{lead_id}/status')
def status(lead_id:int,status:str):
    if status not in ('new','qualified','converted','lost','opted_out','human_review'): raise HTTPException(400,'Invalid status')
    item=db.get_lead(lead_id)
    if not item: raise HTTPException(404,'Lead not found')
    if item['status']=='opted_out' and status!='opted_out': raise HTTPException(409,'Opt-out status cannot be overridden in this demo.')
    return db.update_lead(lead_id,status=status,consent=0 if status=='opted_out' else item['consent'])
@app.get('/api/analytics')
def report(): return db.analytics()
@app.get('/api/report/daily')
def daily_report():
    a=db.analytics()
    recommendations=[]
    if a['leads'] and a['conversion_rate']<20: recommendations.append('Review qualification questions and follow up with consented, high-score leads.')
    if a['recent_objections']: recommendations.append('Review the latest price/discount objections and prepare approved value comparisons.')
    if not recommendations: recommendations.append('Continue monitoring lead quality, product demand and response latency as more interactions arrive.')
    return {'generated_at':datetime.now(timezone.utc).isoformat(),'summary':a,'recommended_actions':recommendations}
