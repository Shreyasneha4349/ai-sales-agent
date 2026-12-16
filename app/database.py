"""Small SQLite persistence layer for the demo sales agent."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = os.getenv("DATABASE_PATH", "./data/sales_agent.db")


def _connect():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def connection():
    conn = _connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with connection() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS leads (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL, email TEXT, company TEXT, budget REAL,
          need TEXT, timeline TEXT, consent INTEGER NOT NULL DEFAULT 1,
          status TEXT NOT NULL DEFAULT 'new', score INTEGER NOT NULL DEFAULT 0,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          lead_id INTEGER NOT NULL REFERENCES leads(id), role TEXT NOT NULL,
          content TEXT NOT NULL, intent TEXT, sentiment TEXT,
          latency_ms INTEGER DEFAULT 0, estimated_cost_usd REAL DEFAULT 0,
          created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS followups (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          lead_id INTEGER NOT NULL REFERENCES leads(id), due_at TEXT NOT NULL,
          channel TEXT NOT NULL DEFAULT 'email', note TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'scheduled', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS events (
          id INTEGER PRIMARY KEY AUTOINCREMENT, lead_id INTEGER,
          event_type TEXT NOT NULL, details TEXT NOT NULL,
          created_at TEXT NOT NULL
        );
        """)


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create_lead(data):
    with connection() as db:
        cur = db.execute("""INSERT INTO leads
          (name,email,company,budget,need,timeline,consent,status,score,created_at)
          VALUES (?,?,?,?,?,?,?,'new',0,?)""",
          (data.get('name','Guest'), data.get('email'), data.get('company'), data.get('budget'),
           data.get('need'), data.get('timeline'), int(data.get('consent', True)), now_iso()))
        lead_id = cur.lastrowid
        db.execute("INSERT INTO events(lead_id,event_type,details,created_at) VALUES(?,?,?,?)",
                   (lead_id, 'lead_created', json.dumps({'source':'web_demo'}), now_iso()))
    return get_lead(lead_id)


def get_lead(lead_id):
    with connection() as db:
        row = db.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()
        return dict(row) if row else None


def list_leads():
    with connection() as db:
        return [dict(r) for r in db.execute("SELECT * FROM leads ORDER BY id DESC").fetchall()]


def update_lead(lead_id, **fields):
    allowed = {'name','email','company','budget','need','timeline','consent','status','score'}
    fields = {k:v for k,v in fields.items() if k in allowed}
    if not fields: return get_lead(lead_id)
    sql = ",".join(f"{k}=?" for k in fields)
    with connection() as db:
        db.execute(f"UPDATE leads SET {sql} WHERE id=?", (*fields.values(), lead_id))
    return get_lead(lead_id)


def add_message(lead_id, role, content, intent=None, sentiment=None, latency_ms=0, cost=0):
    with connection() as db:
        cur = db.execute("""INSERT INTO messages
          (lead_id,role,content,intent,sentiment,latency_ms,estimated_cost_usd,created_at)
          VALUES(?,?,?,?,?,?,?,?)""",
          (lead_id,role,content,intent,sentiment,latency_ms,cost,now_iso()))
        return cur.lastrowid


def get_messages(lead_id):
    with connection() as db:
        return [dict(r) for r in db.execute("SELECT * FROM messages WHERE lead_id=? ORDER BY id", (lead_id,)).fetchall()]


def schedule_followup(lead_id, due_at, channel, note):
    with connection() as db:
        cur = db.execute("INSERT INTO followups(lead_id,due_at,channel,note,created_at) VALUES(?,?,?,?,?)",
                         (lead_id,due_at,channel,note,now_iso()))
        return cur.lastrowid


def log_event(lead_id, event_type, details):
    with connection() as db:
        db.execute("INSERT INTO events(lead_id,event_type,details,created_at) VALUES(?,?,?,?)",
                   (lead_id,event_type,json.dumps(details),now_iso()))


def analytics():
    with connection() as db:
        totals = db.execute("SELECT COUNT(*) leads, SUM(status='converted') converted, SUM(status='lost') lost, AVG(score) avg_score FROM leads").fetchone()
        intents = db.execute("SELECT intent,COUNT(*) count FROM messages WHERE role='user' AND intent IS NOT NULL GROUP BY intent ORDER BY count DESC").fetchall()
        objections = db.execute("SELECT content FROM messages WHERE role='user' AND intent='objection' ORDER BY id DESC LIMIT 20").fetchall()
        products = db.execute("SELECT details FROM events WHERE event_type='product_recommended'").fetchall()
        perf = db.execute("SELECT AVG(latency_ms) latency, SUM(estimated_cost_usd) cost, COUNT(*) interactions FROM messages WHERE role='assistant'").fetchone()
        followups = db.execute("SELECT COUNT(*) count FROM followups WHERE status='scheduled'").fetchone()
    return {
      'leads': totals['leads'] or 0, 'converted': totals['converted'] or 0,
      'lost': totals['lost'] or 0, 'avg_score': round(totals['avg_score'] or 0,1),
      'conversion_rate': round((totals['converted'] or 0)*100/(totals['leads'] or 1),1),
      'intents':[dict(x) for x in intents], 'recent_objections':[x['content'] for x in objections],
      'product_recommendations':[json.loads(x['details']) for x in products],
      'avg_latency_ms':round(perf['latency'] or 0), 'estimated_cost_usd':round(perf['cost'] or 0,5),
      'assistant_interactions':perf['interactions'] or 0, 'scheduled_followups':followups['count'] or 0
    }
