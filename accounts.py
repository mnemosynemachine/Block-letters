"""Local account store for one ₿lock Letters server."""
import hashlib, os, re, secrets, sqlite3, threading, time
from pathlib import Path

class LoginRequired(ValueError):
    pass

def digest(token):
    return hashlib.sha256(token.encode()).digest()

def derive(password,salt):
    return hashlib.scrypt(password.encode(),salt=salt,n=2**15,r=8,p=3,dklen=32,maxmem=64*1024**2)

class Accounts:
    def __init__(self,path):
        self.lock=threading.Lock()
        self.hashes=threading.BoundedSemaphore(2)
        self.attempts={}
        self.db=sqlite3.connect(path,check_same_thread=False)
        self.db.execute('PRAGMA busy_timeout=5000')
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL COLLATE NOCASE,
            salt BLOB NOT NULL, verifier BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(
            key BLOB PRIMARY KEY, uid INTEGER NOT NULL, expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS house_tournament_results(
            game TEXT NOT NULL, uid INTEGER NOT NULL, score INTEGER NOT NULL,
            win INTEGER NOT NULL, tie INTEGER NOT NULL, PRIMARY KEY(game,uid));
        CREATE INDEX IF NOT EXISTS house_tournament_results_user ON house_tournament_results(uid);
        """)

    def authenticate(self,data,ip):
        name=data.get('name')
        password=data.get('password')
        signup=data['action']=='signup'
        if not isinstance(name,str) or not re.fullmatch('[A-Za-z0-9_]{3,18}',name):
            raise ValueError('Use 3–18 letters, numbers or underscores.')
        if not isinstance(password,str) or not 15<=len(password)<=128:
            raise ValueError('Use a passphrase of 15–128 characters.')
        now=time.time()
        with self.lock:
            self.attempts={k:v for k,v in self.attempts.items() if v[0]>now-60}
            if len(self.attempts)>10000: raise ValueError('Sign-in busy. Please retry.')
            for key,limit in [(('ip',ip),40),(('name',name.lower()),10)]:
                start,count=self.attempts.get(key,(now,0))
                if count>=limit:
                    raise ValueError('Too many attempts. Try again in a minute.')
                self.attempts[key]=(start,count+1)
            row=self.db.execute('SELECT id,name,salt,verifier FROM users WHERE name=?',(name,)).fetchone()
        if not self.hashes.acquire(blocking=False):
            raise ValueError('Sign-in busy. Please retry.')
        try:
            salt=secrets.token_bytes(16) if signup or not row else row[2]
            verifier=derive(password,salt)
        finally:
            self.hashes.release()
        with self.lock,self.db:
            if signup:
                try:
                    uid=self.db.execute('INSERT INTO users(name,salt,verifier) VALUES(?,?,?)',(name,salt,verifier)).lastrowid
                except sqlite3.IntegrityError:
                    raise ValueError('That player name is unavailable.') from None
            else:
                if not row or not secrets.compare_digest(row[3],verifier):
                    raise ValueError('Incorrect player name or passphrase.')
                uid,name=row[:2]
            token=secrets.token_urlsafe(32)
            self.db.execute('DELETE FROM sessions WHERE expires<=?',(now,))
            self.db.execute('INSERT INTO sessions VALUES(?,?,?)',(digest(token),uid,now+43200))
            return dict(session=token,name=name)

    def identify(self,auth):
        if not auth.startswith('Bearer ') or len(auth)!=50:
            raise LoginRequired('Sign in to continue.')
        key=digest(auth[7:])
        with self.lock:
            row=self.db.execute('SELECT id,name FROM users JOIN sessions ON id=uid WHERE key=? AND expires>?',(key,time.time())).fetchone()
        if not row:
            raise LoginRequired('Session expired. Please sign in again.')
        return row

    def logout(self,auth):
        with self.lock,self.db:
            self.db.execute('DELETE FROM sessions WHERE key=?',(digest(auth[7:]),))

    def record(self,game,players,forfeit=None):
        eligible=[p for i,p in enumerate(players) if i!=forfeit]
        best=max(p['score'] for p in eligible)
        shared=sum(p['score']==best for p in eligible)>1
        with self.lock,self.db:
            for i,p in enumerate(players):
                top=i!=forfeit and p['score']==best
                self.db.execute('INSERT OR IGNORE INTO house_tournament_results VALUES(?,?,?,?,?)',
                    (game,p['uid'],p['score'],top and not shared,top and shared))

    def standings(self,uid):
        with self.lock:
            rows=self.db.execute("""
            WITH totals AS (
              SELECT uid,name,COUNT(*) games,SUM(win) wins,SUM(tie) ties,
                     SUM(score) points,MAX(score) best
              FROM house_tournament_results JOIN users ON users.id=house_tournament_results.uid GROUP BY uid),
            ranked AS (
              SELECT ROW_NUMBER() OVER (ORDER BY wins DESC,points DESC,best DESC,name COLLATE NOCASE) place,*
              FROM totals)
            SELECT place,name,games,wins,ties,points,best FROM ranked
            WHERE place<=50 OR uid=? ORDER BY place""",(uid,)).fetchall()
        return dict(rows=rows)

def open_store():
    path=Path(os.getenv('BLOCK_LETTERS_DB',str(Path.home()/'.block-letters'/'game.sqlite3')))
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    return Accounts(path)
