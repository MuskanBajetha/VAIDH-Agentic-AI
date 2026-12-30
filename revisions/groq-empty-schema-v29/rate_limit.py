"""Local sliding-window token pacing shared across agent worker processes."""
import os, sqlite3, time, uuid
from .config import RUNTIME

class TokenPacer:
    def __init__(self,provider,model):
        self.google=provider=='google'
        self.enabled=provider=='groq'; self.model=model; self.limit=int(os.getenv('GROQ_TPM_LIMIT','8000')); self.path=RUNTIME/'provider-token-window.sqlite3'
    def reserve(self,estimate):
        if self.google:
            RUNTIME.mkdir(exist_ok=True);start=time.monotonic();interval=max(0,float(os.getenv('GOOGLE_MIN_INTERVAL_SECONDS','6')))
            while True:
                now=time.time()
                with sqlite3.connect(self.path,timeout=15) as conn:
                    conn.execute('CREATE TABLE IF NOT EXISTS google_call_spacing (model TEXT PRIMARY KEY, ts REAL NOT NULL)')
                    conn.execute('BEGIN IMMEDIATE');row=conn.execute('SELECT ts FROM google_call_spacing WHERE model=?',(self.model,)).fetchone()
                    wait=max(0,(row[0]+interval-now) if row else 0)
                    if not wait:conn.execute('INSERT OR REPLACE INTO google_call_spacing VALUES(?,?)',(self.model,now))
                    conn.commit()
                if not wait:return None,round(time.monotonic()-start,3)
                time.sleep(min(wait,10))
        if not self.enabled or self.limit<=0:return None,0
        RUNTIME.mkdir(exist_ok=True); budget=max(1,int(self.limit*.74)); estimate=max(1,min(int(estimate),budget)); ident=uuid.uuid4().hex; start=time.monotonic()
        while True:
            now=time.time(); conn=sqlite3.connect(self.path,timeout=15)
            try:
                conn.execute('CREATE TABLE IF NOT EXISTS reservations (id TEXT PRIMARY KEY, model TEXT, ts REAL, tokens INTEGER)'); conn.commit();conn.execute('BEGIN IMMEDIATE');conn.execute('DELETE FROM reservations WHERE ts<?',(now-60,)); rows=conn.execute('SELECT ts,tokens FROM reservations WHERE model=? ORDER BY ts',(self.model,)).fetchall()
                if sum(r[1] for r in rows)+estimate<=budget:
                    conn.execute('INSERT INTO reservations VALUES(?,?,?,?)',(ident,self.model,now,estimate));conn.commit();return ident,round(time.monotonic()-start,3)
                wait=max(.3,rows[0][0]+60-now+.2);conn.commit()
            finally:conn.close()
            time.sleep(wait)
    def finish(self,ident,tokens=None):
        if not ident:return
        with sqlite3.connect(self.path,timeout=15) as conn:
            if tokens is None:conn.execute('DELETE FROM reservations WHERE id=?',(ident,))
            else:conn.execute('UPDATE reservations SET tokens=? WHERE id=?',(int(tokens),ident))
    def reconcile(self,reported_used):
        """Account for provider-reported quota usage outside measured successful local calls."""
        if not self.enabled or self.limit<=0 or not self.path.exists():return
        now=time.time(); ident='provider-debt:'+self.model
        with sqlite3.connect(self.path,timeout=15) as conn:
            conn.execute('BEGIN IMMEDIATE');conn.execute('DELETE FROM reservations WHERE ts<? OR id=?',(now-60,ident));measured=conn.execute('SELECT COALESCE(SUM(tokens),0) FROM reservations WHERE model=?',(self.model,)).fetchone()[0];debt=max(0,reported_used-measured)
            if debt:conn.execute('INSERT INTO reservations VALUES(?,?,?,?)',(ident,self.model,now,debt))
