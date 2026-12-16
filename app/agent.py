"""Sales policy, intent detection and optional LLM integration."""
import os, time
import httpx
from .catalog import search_products, get_product
from . import database as db

SYSTEM_PROMPT = """You are a careful sales assistant for a fictional SaaS company. Only use the supplied product catalog facts. Never invent features, integrations, availability, guarantees, or discounts. Ask one useful qualification question at a time. Be transparent about pricing. Do not pressure users. If a user opts out, confirm and stop follow-ups. Escalate uncertain contractual/security questions to a human. Never offer a discount unless the catalog explicitly authorizes it (none are authorized)."""


def classify_intent(text):
    t=text.lower()
    if any(x in t for x in ['legal advice','contract terms','security audit','soc 2','custom integration','data residency','sso setup']): return 'human_escalation'
    if any(x in t for x in ['stop messaging','do not contact','dont contact',"don't contact",'unsubscribe','opt out','no further communication']): return 'opt_out'
    if any(x in t for x in ['discount','cheaper','lower the price','reduce the price','special price']): return 'objection'
    if any(x in t for x in ['competitor','compared to','compare with','alternative to','salesforce','hubspot']): return 'competitor_comparison'
    if any(x in t for x in ['buy','purchase','sign up','get started','subscribe','checkout']): return 'purchase_intent'
    if any(x in t for x in ['not sure','undecided','think about','maybe','need time']): return 'undecided'
    if any(x in t for x in ['price','cost','how much','pricing']): return 'pricing'
    if any(x in t for x in ['feature','does it','can it','include','integration']): return 'product_question'
    if any(x in t for x in ['hello','hi','hey']): return 'greeting'
    return 'discovery'


def sentiment(text):
    t=text.lower()
    if any(x in t for x in ['frustrated','angry','terrible','disappointed','expensive']): return 'negative'
    if any(x in t for x in ['great','thanks','love','perfect','interested']): return 'positive'
    return 'neutral'


def lead_score(lead, intent):
    score=20
    if lead.get('need'): score+=20
    if lead.get('budget') is not None: score+=15
    if lead.get('timeline'): score+=15
    if intent in ('purchase_intent','pricing'): score+=20
    if intent=='undecided': score+=5
    return min(score,100)


def _fallback_reply(message, lead, intent, products, history):
    p=products[0]
    if intent=='human_escalation':
        db.update_lead(lead['id'], status='human_review')
        db.log_event(lead['id'],'human_escalation',{'reason':'specialist_required'})
        return "That requires a verified answer from our team. I don't want to guess, so I've flagged this conversation for a human sales specialist."
    if intent=='opt_out':
        db.update_lead(lead['id'], consent=0, status='opted_out')
        return "Understood. I've recorded your request and this demo agent will not schedule or send further follow-ups. You can still contact the team if you choose."
    if intent=='objection' and 'discount' in message.lower():
        return f"I understand wanting the best value. I can't authorize discounts, so I won't promise one. The listed price for {p['name']} is ${p['price']} {p['billing']}. I can help compare the plans or arrange a conversation with a sales representative."
    if intent=='competitor_comparison':
        return f"A fair comparison depends on your team's workflow. Our {p['name']} includes {', '.join(p['features'][:3])}. I don't have verified competitor pricing or feature data, so I won't guess. Which capability matters most in your comparison?"
    if intent=='undecided':
        return f"That makes sense; choosing a sales tool is worth considering carefully. {p['name']} is ${p['price']} {p['billing']} and is best for {p['best_for']}. What is the main thing you still need to feel confident about?"
    if intent=='purchase_intent':
        return f"Great — {p['name']} may be a fit at ${p['price']} {p['billing']}. Before moving ahead, how many people on your team would use it? I can then suggest the right next step."
    if intent=='pricing':
        return "Our current demo catalog lists: " + '; '.join(f"{x['name']} — ${x['price']} {x['billing']}" for x in products) + ". Pricing is per user and month. How many users do you expect?"
    if intent=='product_question':
        return f"{p['name']} includes {', '.join(p['features'])}. It is designed for {p['best_for']}. I don't see a verified answer for every possible integration or custom requirement, but I can flag that for a human specialist. What specific capability are you checking?"
    if intent=='greeting':
        return "Hi! I can help you find a sales workspace that fits your team. What are you hoping to improve — contact management, pipeline visibility, or sales reporting?"
    if not lead.get('need'):
        return "I can help narrow this down. What is the biggest challenge in your current sales process?"
    if not lead.get('budget'):
        return f"Thanks for sharing that. Based on your need, {p['name']} could be a starting point. Do you have a monthly per-user budget in mind?"
    return f"Based on what you've shared, {p['name']} looks relevant: ${p['price']} {p['billing']}. It is best for {p['best_for']}. Would you like a plan comparison or a callback with a human sales specialist?"


async def respond(lead_id, message):
    start=time.perf_counter()
    lead=db.get_lead(lead_id)
    if not lead: raise ValueError('Lead not found')
    intent=classify_intent(message)
    mood=sentiment(message)
    products=search_products(lead.get('need') or message, lead.get('budget'))
    db.add_message(lead_id,'user',message,intent,mood)
    if intent=='opt_out':
        reply=_fallback_reply(message,lead,intent,products,[])
    else:
        reply=None
        api_key=os.getenv('OPENAI_API_KEY')
        if api_key:
            try:
                history=db.get_messages(lead_id)[-10:]
                catalog_text='\n'.join(f"{p['name']}: ${p['price']} {p['billing']}; {p['description']}; features: {', '.join(p['features'])}" for p in products)
                payload={"model":os.getenv('OPENAI_MODEL','gpt-4o-mini'),"messages":[{"role":"system","content":SYSTEM_PROMPT+"\nLead context: "+str({k:lead.get(k) for k in ['name','company','need','budget','timeline']})+"\nVerified catalog:\n"+catalog_text}]+[{"role":m['role'],"content":m['content']} for m in history],"temperature":0.3}
                async with httpx.AsyncClient(timeout=20) as client:
                    res=await client.post('https://api.openai.com/v1/chat/completions',headers={'Authorization':f'Bearer {api_key}'},json=payload)
                    res.raise_for_status()
                    reply=res.json()['choices'][0]['message']['content']
            except Exception:
                reply="I'm having trouble reaching the AI service right now, so I'll use the verified product information available. " + _fallback_reply(message,lead,intent,products,[])
        if not reply: reply=_fallback_reply(message,lead,intent,products,[])
    latency=int((time.perf_counter()-start)*1000)
    score=lead_score(lead,intent)
    db.update_lead(lead_id,score=score)
    db.add_message(lead_id,'assistant',reply,intent,mood,latency,0.0002 if os.getenv('OPENAI_API_KEY') else 0)
    if products and intent not in ('opt_out','greeting','human_escalation'):
        db.log_event(lead_id,'product_recommended',{'product_id':products[0]['id'],'product_name':products[0]['name']})
    if intent=='purchase_intent': db.update_lead(lead_id,status='qualified')
    return {'reply':reply,'intent':intent,'sentiment':mood,'lead_score':score,'recommended_products':products,'latency_ms':latency,'mode':'llm' if os.getenv('OPENAI_API_KEY') else 'fallback'}
