"""₿lock Letters • single-process multiplayer host."""
import copy, json, os, secrets, string, threading, time, socket
from collections import OrderedDict
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from accounts import open_store, LoginRequired
import sqlite3

ROOT = Path(__file__).parent
HTML = (ROOT/'docs'/'index.html').read_bytes()
from nwl import read_list, EDITION
location=os.environ.get('BLOCK_LETTERS_NWL')
lexicons={'NWL':read_list(location)} if location else {}

HOUSE_DATA=(ROOT/'docs'/'Block-Letters-Words.txt').read_bytes()
house=frozenset(w for w in HOUSE_DATA.decode('utf8').splitlines() if w and not w.startswith('#'))
if not house or any(not (2<=len(w)<=15 and w.isalpha() and w.isascii() and w.isupper()) for w in house):
    raise ValueError('Invalid house list')
RACK_SIZE = 7
rooms = {}
MAX_ROOMS_PER_ACCOUNT=12
rate_lock=threading.Lock()
rate_buckets=OrderedDict()
def allow_request(uid):
    now=time.monotonic()
    with rate_lock:
        start,count=rate_buckets.get(uid,(now,0))
        if now-start>=60: start,count=now,0
        if count>=180:return False
        rate_buckets[uid]=(start,count+1)
        rate_buckets.move_to_end(uid)
        while len(rate_buckets)>10000: rate_buckets.popitem(last=False)
        return True
lock = threading.Lock()
rng = secrets.SystemRandom()
# Both modes use the same embedded [quantity, points] data.
tiles=json.loads(HTML.split(b'<script id="tileData" type="application/json">',1)[1].split(b'</script>',1)[0])
values={letter:points for letter,(_,points) in tiles.items()}
tile_bag=[letter for letter,(count,_) in tiles.items() for _ in range(count)]
# A lowercase letter represents a permanently assigned blank.
def face(c):
    return '?' if c in string.ascii_lowercase else c

def settle(g):
    penalties=[sum(values[c] for c in p['rack']) for p in g['players']]
    changes=[]
    g['adjustments']=[]
    fees=[overtime(t,g.get("limit",1500)) for t in g.get('elapsed',[0]*len(penalties))]
    g['fees']=fees
    for p,cost,fee in zip(g['players'],penalties,fees):
        delta=sum(penalties) if not p['rack'] else -cost
        delta-=fee
        g['adjustments'].append(delta)
        p['score']+=delta
        changes.append(p['name']+(' −₿' if delta<0 else ' +₿')+str(abs(delta)))
    g['log'].insert(0,'Net adjustments · '+' · '.join(changes))

# Read the same coordinate list as the static game.
layout=json.loads(HTML.split(b'<script id="boardData" type="application/json">',1)[1].split(b'</script>',1)[0])
bonus={}
for kind,coords in layout.items():
    for cell in coords.split():
        index=15*(int(cell[1:])-1)+ord(cell[0])-65
        if index in bonus or not 0<=index<225:
            raise ValueError(cell)
        bonus[index]=kind

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def step(i, d):
    j = i+d
    if 0<=j<225 and (abs(d)==15 or i//15==j//15):
        return j

def play(g,p,move):
    check(isinstance(move, list) and 1<=len(move)<=RACK_SIZE,'Place at least one tile.')
    board = g['board'].copy()
    rack = list(p['rack'])
    new = set()
    for pair in move:
        check(isinstance(pair,list) and len(pair)==2,'Invalid placement.')
        i,c = pair
        check(isinstance(c,str) and len(c)==1 and c in string.ascii_letters,'Choose a letter for the blank.')
        check(type(i)==int and 0<=i<225 and not board[i] and face(c) in rack,'Check your tiles.')
        new.add(i)
        board[i]=c
        rack.remove(face(c))
    if not any(g['board']):
        check(112 in new,'Cover the center star.')
    else:
        check(any(any(g['board'][j] for j in (step(i,d) for d in (-1,1,-15,15)) if j is not None) for i in new),'Touch an existing letter.')
    lines=set()
    for i in new:
        for d in (1,15):
            a=i
            while (j:=step(a,-d)) is not None and board[j]:
                a=j
            line=[]
            while a is not None and board[a]:
                line.append(a)
                a=step(a,d)
            if len(line)>1:
                lines.add(tuple(line))
    check(any(new.issubset(line) for line in lines),'Use one straight, unbroken line.')
    words=[''.join(board[j] for j in line).upper() for line in sorted(lines)]
    score=0
    word_scores={}
    for line in lines:
        total,multiplier=0,1
        for i in line:
            premium=bonus.get(i) if i in new else None
            total+=values[face(board[i])]*{'DL':2,'TL':3}.get(premium,1)
            multiplier*={'DW':2,'TW':3}.get(premium,1)
        score+=total*multiplier
        word_scores[line]=total*multiplier
    g['lastWordScores']=[word_scores[line] for line in sorted(lines)]
    if len(new)==RACK_SIZE:
        score+=50
    p['score']+=score
    p['rack']=rack
    g.update(board=board,last=list(new))
    return words,score

def deal(g,p):
    while g['bag'] and len(p['rack'])<RACK_SIZE:
        p['rack'].append(g['bag'].pop())

def opening(g):
    ps=g['players']
    pool=list(range(len(ps)))
    while len(pool)>1:
        draw={i:g['bag'].pop() for i in pool}
        g['log'].insert(0,'Opening draw · '+' · '.join(ps[i]['name']+' '+c for i,c in draw.items()))
        g['bag'].extend(draw.values())
        rng.shuffle(g['bag'])
        best=min(draw.values())  # ? sorts before A
        pool=[i for i,c in draw.items() if c==best]
    g['turn']=pool[0]
    for p in ps:
        deal(g,p)
    g['start']=time.monotonic()

def clock(g,now):
    elapsed=g['elapsed'].copy()
    if g['timed'] and g.get('start') is not None and not g['over'] and not g.get('ruling') and not (g['review'] or {}).get('closing'):
        elapsed[g['turn']]+=max(0,now-g['start'])
    return elapsed

SPEEDS={'casual':0,'blitz':5,'rapid':10,'standard':15,'tournament':25}

def settings(data):
    speed=data.get('speed','standard')
    check(isinstance(speed,str) and speed in (*SPEEDS,'custom'),'Choose a game speed.')
    minutes=SPEEDS.get(speed,data.get('minutes'))
    if speed=='custom':
        check(type(minutes)==int and 1<=minutes<=180,'Choose 1–180 whole minutes.')
    return speed,minutes*60

def set_next(g):
    r=g['review']
    seat=r['actor']
    # Don't consume a queued forfeit until this move is resolved.
    lost=g['lost'].copy()
    zeros=g['skips']+1 if r['score']==0 else 0
    r['closing']=not g['bag'] and not g['players'][seat]['rack']
    while True:
        seat=(seat+1)%g['size']
        if g['speed']=='tournament' and zeros>=6:
            r['closing']=True
        if not lost[seat]:
            break
        lost[seat]-=1
        zeros+=1
    g['turn']=seat
    if seat==r['actor']:
        r['closing']=True

def expire_review(g,now):
    r=g['review']
    if not r or g['ruling'] or now<r['deadline']:
        return False
    g['closedReview']=r['id']
    g['elapsed']=clock(g,r['deadline'])
    g['start']=r['deadline']
    resolve(g,True,close=True)
    g['rev']+=1
    return True

def expire(g,now):
    expire_review(g,now)
    if g['over'] or g['speed']!='tournament' or g['ruling'] or 'start' not in g:
        return False
    times=clock(g,now)
    loser=g['turn']
    if times[loser]<g['limit']+600:
        return False
    times[loser]=g['limit']+600
    g.update(elapsed=times,forfeit=loser,over=True,review=None,rev=g['rev']+1)
    settle(g)
    g['log'].insert(0,g['players'][loser]['name']+' · Forfeited on time')
    return True

def save_result(g,store):
    if g['over'] and not g.get('saved'):
        if g['speed']=='tournament' and g.get('ranked',False):
            store.record(g['gameid'],g['players'],g.get('forfeit'))
        g['saved']=True

def watch(store):
    while True:
        time.sleep(0.5)
        with lock:
            for code,g in list(rooms.items()):
                if g['seen']<time.time()-86400:
                    del rooms[code]
                    continue
                expire(g,time.monotonic())
                try:
                    save_result(g,store)
                except sqlite3.Error:
                    continue

def overtime(seconds,limit=1500):
    return 10*((max(0,int(seconds)-limit)+59)//60)

def note_turn(g,actor,r=None,action='Turn lost'):
    turn=dict(actor=actor,action='Play' if r else action,tiles=[],words=[],base=0,score=0)
    if r:
        turn.update(tiles=[[i,g['board'][i]] for i in g['last']],words=r['words'],
                    base=r.get('baseScore',r['score']),score=r['score'],rack=r['oldRack'])
    g.setdefault('turns',[]).append(turn)
    if not g.get('stats'):
        return
    s=g['stats'][actor]
    s['turns']+=1
    if r is None:
        return
    s['plays']+=1
    s['points']+=r.get('baseScore',r['score'])
    s['bingos']+=int(r.get('bingo',False))
    for word,n in zip(r['words'],r.get('wordScores',[])):
        if n>s['bestWordPoints']:
            s['bestWordPoints'],s['bestWord']=n,word

def finish(g,actor,passed,score):
    ps=g['players']
    while True:
        counts=score==0 if g['speed']=='tournament' else passed
        g['skips']=g['skips']+1 if counts else 0
        if not ps[actor]['rack'] or g['skips']>=(6 if g['speed']=='tournament' else 2*len(ps)):
            g['over']=True
            settle(g)
            return
        actor=(actor+1)%len(ps)
        g['turn']=actor
        if not g['lost'][actor]:
            return
        g['lost'][actor]-=1
        note_turn(g,actor)
        g['log'].insert(0,ps[actor]['name']+' · Turn forfeited')
        passed,score=False,0

def challenge_result(g,r,valid,invalid_words):
    player=g['players'][r['actor']]['name']
    penalty=('Next turn forfeited' if g['policy']=='lose' else '+'+str(5*len(r['chosen']))+' points to '+player if g['policy']=='five' else 'No penalty') if valid else 'Play withdrawn; points reversed and tiles returned'
    return ' · Result: '+json.dumps(dict(id=str(r['id'])+':'+str(r['challenger']),challenger=g['players'][r['challenger']]['name'],player=player,valid=valid,invalidWords=[] if valid else invalid_words,penalty=penalty),ensure_ascii=False,separators=(',',':'))

def resolve(g,valid,close=False,invalid_words=None):
    r=g['review']
    actor=r['actor']
    player=g['players'][actor]
    g['ruling']=None
    if not valid:
        g['board'],g['last'],player['rack']=r['oldBoard'],r['oldLast'],r['oldRack']
        player['score']-=r['score']
        g['review']=None
        note_turn(g,actor)
        g['log'].insert(0,'Challenge upheld · Play withdrawn · '+player['name']+' loses turn'+challenge_result(g,r,False,invalid_words))
        finish(g,actor,False,0)
        return
    if r.get('chosen'):
        who=r['challenger']
        note=g['players'][who]['name']+' · Challenge failed'
        if g['policy']=='lose':
            g['lost'][who]+=1
            note+=' · Next turn forfeited'
        elif g['policy']=='five':
            gain=5*len(r['chosen'])
            player['score']+=gain
            r['score']+=gain
            note+=' · '+player['name']+' +₿'+str(gain)
        g['log'].insert(0,note+challenge_result(g,r,True,[]))
        r.pop('chosen')
    if not close and r['eligible'] and g['start']<r['deadline']:
        set_next(g)
        return
    g['review']=None
    deal(g,player)
    note_turn(g,actor,r)
    g['log'].insert(0,player['name']+' · Confirmed · '+' + '.join(r['words'])+' · +₿'+str(r['score']))
    finish(g,actor,False,r['score'])

def act(g,data,me):
    action=data['action']
    p=g['players'][me]
    r=g['review']
    if action=='resign':
        if r:
            maker=g['players'][r['actor']]
            g['board'],g['last'],maker['rack']=r['oldBoard'],r['oldLast'],r['oldRack']
            maker['score']-=r['score']
            g['log'].insert(0,'Play withdrawn · Match ended · '+maker['name']+' loses turn')
        g.update(review=None,ruling=None,forfeit=me,endReason='resigned',over=True)
        g['ranked']=g.get('ranked',False) and g['size']==2 and any(' · Confirmed · ' in x for x in g['log'])
        settle(g)
        g['log'].insert(0,p['name']+' · Resigned')
        return
    if g['ruling']:
        check(action=='rule' and me==r['challenger'] and type(data.get('valid')) is bool,'Enter the agreed ruling.')
        resolve(g,data['valid'])
    elif action in ('accept','challenge'):
        check(r and me in r['eligible'],'Challenge unavailable.')
        if action=='accept':
            r['eligible'].remove(me)
            resolve(g,True)
        else:
            r['eligible'].remove(me)
            r['challenger']=me
            r['chosen']=r['words'].copy()
            g['log'].insert(0,p['name']+' · Challenges '+' + '.join(r['chosen']))
            lex=house if g['dictionary']=='BL' else lexicons.get('NWL')
            if lex is None:
                g['ranked']=False
                g['ruling']=r['chosen']
            else:
                invalid=[w for w in r['chosen'] if w not in lex]
                resolve(g,not invalid,invalid_words=invalid)
    elif r:
        check(not r['closing'],'Wait for the final review.')
        # Commit both operations together. A rejected move must leave the window open.
        staged=copy.deepcopy(g)
        resolve(staged,True,close=True)
        check(not staged['over'] and staged['turn']==me,'Turn changed.')
        act(staged,data,me)
        g.update(staged)
    elif action=='play':
        review=dict(actor=me,oldRack=p['rack'],oldBoard=g['board'],oldLast=g['last'],
                    id=g['rev']+1,deadline=g['start']+60,eligible=[i for i in range(g['size']) if i!=me])
        words,points=play(g,p,data.get('move'))
        review.update(words=words,score=points,baseScore=points,bingo=len(g['last'])==RACK_SIZE,wordScores=g['lastWordScores'])
        g['review']=review
        set_next(g)
        g['log'].insert(0,p['name']+' · Proposed '+' + '.join(words)+' · +₿'+str(points))
    else:
        check(action in ('swap','pass'),'Unknown action.')
        msg='Passed'
        if action=='swap':
            check(len(g['bag'])>=RACK_SIZE,'Too few tiles left.')
            old=data.get('tiles')
            check(isinstance(old,list) and 1<=len(old)<=RACK_SIZE,'Select tiles to swap.')
            kept=p['rack'].copy()
            for tile in old:
                check(tile in kept,'Check your selection.')
                kept.remove(tile)
            p['rack']=kept
            deal(g,p)
            g['bag'].extend(old)
            rng.shuffle(g['bag'])
            msg=f'Swapped {len(old)}'
        g['log'].insert(0,p['name']+' · '+msg)
        note_turn(g,me,None,msg)
        finish(g,me,action=='pass',0)

def request(data,user,store):
    now=time.time()
    action=data.get('action')
    if action=='lists':
        return dict(loaded=sorted(lexicons),edition=EDITION)
    uid,name=user
    code=data.get('code')
    token=data.get('token')
    check(isinstance(code,str) and isinstance(token,str),'Invalid room.')
    if action in ('create','join'):
        if action=='join' and code in rooms and any(q['uid']==uid for q in rooms[code]['players']):
            return request(dict(action='state',code=code,token=''),user,store)
        check(isinstance(name,str) and 0<len(name.strip())<=18,'Enter a name up to 18 characters.')
        for k in list(rooms):
            if rooms[k]['seen']<now-86400:
                del rooms[k]
        if action=='create':
            size=data.get('size',2)
            check(type(size)==int and size in (2,3,4),'Choose 2–4 players.')
            check(len(rooms)<1000,'Server full.')
            check(sum(not g['over'] and any(p['uid']==uid for p in g['players']) for g in rooms.values())<MAX_ROOMS_PER_ACCOUNT,'Too many active rooms.')
            while True:
                code=secrets.token_hex(4).upper()
                if code not in rooms:
                    break
            bag=tile_bag.copy()
            rng.shuffle(bag)
            board=['']*225
            speed,limit=settings(data)
            timed=bool(limit)
            policy=data.get('policy','lose')
            dictionary=data.get('dictionary','BL')
            check(speed!='tournament' or dictionary=='BL','Ranked tournaments use the independent house list.')
            check(type(timed)==bool and policy in ('lose','free','five') and dictionary in ('NWL','BL'),'Invalid settings.')
            rooms[code]=dict(gameid=secrets.token_hex(16),size=size,timed=timed,speed=speed,limit=limit,policy=policy,dictionary=dictionary,ranked=speed=='tournament' and dictionary=='BL',lost=[0]*size,
                             elapsed=[0]*size,review=None,ruling=None,board=board,bag=bag,players=[],turn=0,rev=0,last=[],skips=0,over=False,stats=[dict(turns=0,plays=0,points=0,bingos=0,bestWord='',bestWordPoints=0) for _ in range(size)],log=[],seen=now)
        check(code in rooms,'Room unavailable. Check the code.')
        g=rooms[code]
        check(len(g['players'])<g['size'],'All seats are taken.')
        token=secrets.token_urlsafe(24)
        p=dict(uid=uid,name=name.strip(),token=token,rack=[],score=0)
        g['players'].append(p)
        if len(g['players'])==g['size']:
            opening(g)
        g['rev']+=1
    check(code in rooms,'Room expired. Return to the lobby.')
    g=rooms[code]
    ps=g['players']
    me=next((i for i,p in enumerate(ps) if p['uid']==uid),None)
    check(me is not None,'Invalid seat.')
    p=ps[me]
    token=p['token']
    tick=time.monotonic()
    prior=g['rev']
    expired=expire(g,tick)
    if not expired and action not in ('create','join','state'):
        check(len(ps)==g['size'] and not g['over'],'Game is not active.')
        check(me==g['turn'] or action in ('challenge','accept','rule','resign'),'Wait for your turn.')
        target=g['review']
        if action in ('challenge','accept'):
            check(target and tick<target['deadline'],'Challenge window closed.')
        same_play=target and data.get('reviewId')==target['id'] and action in ('challenge','accept')
        if action in ('challenge','accept') and 'reviewId' in data:
            check(same_play,'This play is no longer open.')
        just_closed=(action in ('play','swap','pass') and not target and g.get('closedReview') is not None
                     and data.get('reviewId')==g['closedReview'] and data.get('rev')==g['rev']-1)
        check(data.get('rev') in (prior,g['rev']) or same_play or just_closed,'Board changed. Try again.')
        g['elapsed']=clock(g,tick)
        g['start']=tick
        act(g,data,me)
        ps=g['players'];p=ps[me]
        g['rev']+=1
    save_result(g,store)
    r=g['review']
    review={k:r[k] for k in ('words','score','actor','eligible','closing','id')} if r else None
    if r:
        review.update(remaining=max(0,r['deadline']-time.monotonic()),challenger=r.get('challenger'))
    g['seen']=now
    del g['log'][200:]
    turns=[{k:v for k,v in t.items() if k!='rack' or t['actor']==me}
           for t in g.get('turns',[])] if g['over'] else []
    return dict(turns=turns,ranked=g.get('ranked',False),edition=EDITION if g['dictionary']=='NWL' else 'BL1',speed=g['speed'],limit=g['limit'],forfeit=g.get('forfeit'),endReason=g.get('endReason'),stats=g.get('stats'),adjustments=g.get('adjustments',[]),size=g['size'],code=code,token=token,me=me,rack=p['rack'],bag=len(g['bag']),bonus=bonus,values=values,
                players=[[s['name'],s['score']] for s in ps],strict=g['dictionary']=='BL' or g['dictionary'] in lexicons,
                review=review,ruling=g['ruling'],elapsed=clock(g,time.monotonic()),fees=g.get('fees',[]),
                policy=g['policy'],dictionary=g['dictionary'],timed=g['timed'],
                **{key:g[key] for key in ('board','rev','last','turn','over','log','skips')})

class BoundedHTTPServer(ThreadingHTTPServer):
    daemon_threads=True
    slots=threading.BoundedSemaphore(64)
    def process_request(self,request,address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request,address)
        except BaseException:
            self.slots.release()
            raise
    def process_request_thread(self,request,address):
        try:
            super().process_request_thread(request,address)
        finally:
            self.slots.release()

class Handler(BaseHTTPRequestHandler):
    timeout=8
    server_version='BlockLetters'
    sys_version=''
    def log_message(self,format,*args):
        # No URL, authorization header, or request body in logs.
        pass
    def origin_allowed(self):
        origin=self.headers.get('Origin')
        if not origin:return True
        configured=os.getenv('CLIENT_ORIGIN')
        if configured:return origin==configured
        try: parsed=urlsplit(origin)
        except ValueError: return False
        return parsed.scheme in ('http','https') and parsed.netloc==self.headers.get('Host') and not parsed.path

    def reply(self,status=204,body=b'',mime='application/json'):
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Frame-Options','DENY')
        origin=self.headers.get('Origin')
        if origin and self.origin_allowed():
            self.send_header('Access-Control-Allow-Origin',origin)
            self.send_header('Vary','Origin')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        self.send_header('Access-Control-Allow-Headers','Content-Type, Authorization')
        self.send_header('Access-Control-Allow-Methods','POST, OPTIONS')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_OPTIONS(self):
        self.reply(204 if self.origin_allowed() else 403)
    def do_GET(self):
        if self.path.split('?')[0] in ('/','/index.html'):
            self.reply(200,HTML,'text/html; charset=utf-8')
        elif self.path.split('?')[0]=='/healthz':
            try:
                with self.server.accounts.lock:
                    self.server.accounts.db.execute('SELECT 1').fetchone()
                self.reply(200,b'{"status":"ok"}')
            except sqlite3.Error:
                self.reply(503,b'{"status":"unavailable"}')
        elif self.path.split('?')[0] in ('/SCOWL-LICENSE','/WORDNET-LICENSE','/BOT-VOCABULARY-LICENSE.txt','/bot-vocabulary.txt'):
            self.reply(200,(ROOT/'docs'/self.path.split('?')[0][1:]).read_bytes(),'text/plain; charset=utf-8')
        elif self.path.split('?')[0] in ('/manifest.webmanifest','/sw.js','/icon.svg','/brand-symbol.svg','/credits.html','/material-marble.svg','/material-black-marble.svg','/material-wood.svg','/material-felt.svg'):
            name=self.path.split('?')[0][1:]
            types={'manifest.webmanifest':'application/manifest+json','sw.js':'text/javascript; charset=utf-8','icon.svg':'image/svg+xml','brand-symbol.svg':'image/svg+xml','credits.html':'text/html; charset=utf-8','material-marble.svg':'image/svg+xml','material-black-marble.svg':'image/svg+xml','material-wood.svg':'image/svg+xml','material-felt.svg':'image/svg+xml'}
            self.reply(200,(ROOT/'docs'/name).read_bytes(),types[name])
        elif self.path.split('?')[0]=='/Block-Letters-Words.txt':
            self.reply(200,HOUSE_DATA,'text/plain; charset=utf-8')
        else:
            self.reply(404)
    def do_POST(self):
        try:
            if not self.origin_allowed():
                self.reply(403,b'{"error":"Origin denied."}')
                return
            check(not self.headers.get('Transfer-Encoding') and len(self.headers.get_all('Content-Length',[]))==1,'Invalid framing.')
            check(self.path=='/game' and self.headers.get_content_type()=='application/json','Bad request.')
            n=int(self.headers.get('Content-Length','0'))
            check(0<n<=4096,'Invalid length.')
            raw=self.rfile.read(n)
            check(len(raw)==n,'Incomplete body.')
            data=json.loads(raw)
            check(isinstance(data,dict),'Invalid request.')
            store=self.server.accounts
            action=data.get('action')
            check(isinstance(action,str) and action in ('login','signup','logout','standings','profile','lists','create','join','state','accept','challenge','rule','play','swap','pass','resign'),'Unknown action.')
            if action in ('login','signup'):
                body=json.dumps(store.authenticate(data,self.client_address[0])).encode()
            elif action=='lists':
                body=json.dumps(dict(loaded=sorted(lexicons),edition=EDITION)).encode()
            else:
                auth=self.headers.get('Authorization','')
                user=store.identify(auth)
                if not allow_request(user[0]):
                    self.reply(429,b'{"error":"Too many requests. Retry shortly."}')
                    return
                if action=='logout':
                    store.logout(auth)
                    body=b'{}'
                elif action=='standings':
                    body=json.dumps(store.standings(user[0])).encode()
                elif action=='profile':
                    body=json.dumps(dict(name=user[1])).encode()
                else:
                    with lock:
                        body=json.dumps(request(data,user,store)).encode()
            self.reply(200,body)
        except LoginRequired as e:
            self.reply(401,json.dumps({'error':str(e)}).encode())
        except sqlite3.Error:
            self.reply(503,b'{"error":"Account database unavailable. Retry shortly."}')
        except (socket.timeout, BrokenPipeError, ConnectionResetError):
            self.close_connection=True
        except (ValueError,RecursionError) as e:
            self.reply(400,json.dumps({'error':str(e)}).encode())

if __name__=='__main__':
    httpd=BoundedHTTPServer(('0.0.0.0',int(os.getenv('PORT','8080'))),Handler)
    httpd.accounts=open_store()
    threading.Thread(target=watch,args=(httpd.accounts,),daemon=True).start()
    httpd.serve_forever()
