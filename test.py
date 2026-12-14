"""Run with python3 test.py. Exercises real HTTP requests on a temporary port."""
from http.client import HTTPConnection
import threading, json
import server, tempfile, secrets
from accounts import Accounts
tmp=tempfile.TemporaryDirectory()
path=tmp.name+'/game.db'
store=Accounts(path)

from collections import Counter
letters='ABCDEFGHIJKLMNOPQRSTUVWXYZ?'
assert [server.values[c] for c in letters]==[1,3,3,2,1,4,2,4,1,8,5,1,3,1,1,3,10,1,1,1,1,4,4,8,4,10,0]
counts=Counter(server.tile_bag)
assert [counts[c] for c in letters]==[9,2,2,4,12,2,3,2,9,1,1,4,2,6,8,2,1,6,4,6,4,2,2,1,2,1,2]
assert len(server.tile_bag)==100 and sum(map(server.values.get,server.tile_bag))==187
host=server.BoundedHTTPServer(('127.0.0.1',0),server.Handler)
host.accounts=store
threading.Thread(target=host.serve_forever,daemon=True).start()
def raw(data,token='',status=200):
    conn=HTTPConnection(*host.server_address,timeout=8)
    conn.request('POST','/game',json.dumps(data),{'Content-Type':'application/json','Authorization':'Bearer '+token})
    response=conn.getresponse()
    result=json.load(response)
    assert response.status==status,result
    return result
raw(dict(action='standings'),status=401)
raw(dict(action='create'),status=401)
for bad in ({}, {'action': []}, {'action':'unknown'}):
    raw(bad,status=400)
conn=HTTPConnection(*host.server_address,timeout=3)
conn.request('GET','/healthz')
response=conn.getresponse()
assert response.status==200 and json.load(response)=={'status':'ok'}
assert response.getheader('X-Content-Type-Options')=='nosniff'
conn.close()
for private in ('/accounts.py','/game.sqlite3','/NWL2023.txt','/../server.py'):
    conn=HTTPConnection(*host.server_address,timeout=3)
    conn.request('GET',private)
    response=conn.getresponse()
    assert response.status==404,private
    response.read()
    conn.close()
conn=HTTPConnection(*host.server_address,timeout=3)
conn.request('POST','/game',json.dumps({'action':'lists'}),{'Content-Type':'application/json','Origin':'https://evil.example'})
response=conn.getresponse(); assert response.status==403 and response.getheader('Access-Control-Allow-Origin') is None
response.read(); conn.close()
assert raw({'action':'lists'})['edition']=='NWL2023'
for notice in ('SCOWL-LICENSE','WORDNET-LICENSE'):
    conn=HTTPConnection(*host.server_address,timeout=3);conn.request('GET','/'+notice)
    response=conn.getresponse();assert response.status==200 and b'Copyright' in response.read();conn.close()
assert all(server.allow_request(-99) for _ in range(180)) and not server.allow_request(-99)
print('Health, private paths, rate limit, origin and malformed request checks passed')
password=secrets.token_urlsafe(28)
users={key:raw(dict(action='signup',name='Tester'+key,password=password))['session'] for key in ('A','Host','1','2','3','extra')}
raw(dict(action='signup',name='testera',password=password),status=400)
raw(dict(action='login',name='TesterA',password=password+'x'),status=400)
one=raw(dict(action='login',name='TesterA',password=password))['session']
raw(dict(action='logout'),one)
raw(dict(action='standings'),one,401)
def call(action,seat=None,bad=False,**fields):
    conn=HTTPConnection(*host.server_address,timeout=3)
    params={k:seat[k] for k in ['token','code','rev']} if seat else {'token':'','code':''}
    params.update(fields,action=action)
    key=seat['account'] if seat else fields['name']
    result=raw(params,users[key],400 if bad else 200)
    result['account']=key
    return result

for size in [2,3,4]:
    a=call('create',name='A',size=size)
    seats=[a]
    code=a['code']
    for i in range(1,size):
        call('pass',call('state',a),bad=True)
        seats.append(call('join',code=code,name=str(i)))
    call('join',code=code,name='extra',bad=True)
    start=call('state',a)['turn']
    seats=seats[start:]+seats[:start]
    a=seats[0]
    call('pass',call('state',seats[-1]),bad=True)
    a=call('state',a)
    assert all(len(p)==2 for p in a['players'])
    assert len(a['rack'])==7 and a['bag']==100-7*size
    c=a['rack'][0]
    call('play',a,move=[[0,c]],bad=True)
    call('play',a,move=[[112,c]],bad=True)
    letter=lambda c:'a' if c=='?' else c
    s=call('play',a,move=[[112,letter(c)],[113,letter(a['rack'][1])]])
    assert len(s['rack'])==5 and s['bag']==a['bag']
    call('challenge',call('state',seats[0]),bad=True,words=[0])
    for other in seats[1:]:
        call('accept',call('state',other))
    s=call('state',a)
    assert len(s['rack'])==7 and s['bag']==a['bag']-2
    assert s['players'][start][1]==2*(s['values'][c]+s['values'][a['rack'][1]])
    assert all(call('state',p)['board'][112]==letter(c) for p in seats)
    for i in range(2*size+2):
        p=call('state',seats[(i+1)%size])
        assert p['turn']==p['me'] and not p['over']
        if i==0:
            call('swap',p,bad=True,tiles=['?']*6)
            s=call('swap',p,tiles=p['rack'][:2])
            assert s['rack'][:5]==p['rack'][2:] and p['bag']==s['bag']
        elif i==1:
            s=call('swap',p,tiles=p['rack'])
            assert len(s['rack'])==7 and s['bag']==p['bag']
        else:
            s=call('pass',p)
    assert s['over']
    print(size,'players passed')
    first=call("create",name="Host",size=size)
    tie=[first]+[call("join",name=str(i),code=first["code"]) for i in range(1,size)]
    start=call('state',first)['turn']
    for p in (tie[start:]+tie[:start])*2:
        end=call("pass",call("state",p))
    assert end["over"]
    for x in tie:
        assert end['players'][x['me']][1]==-sum(x['values'][c] for c in call('state',x)['rack'])
    first=call('create',name='Host',size=size,speed='tournament')
    group=[first]+[call('join',name=str(i),code=first['code']) for i in range(1,size)]
    game=server.rooms[first['code']]
    game['bag']=[]
    game['board'][112]='A'
    who=game['turn']
    for i,player in enumerate(game['players']):
        player['rack']=['T'] if i==who else ['?','Q']
    active=call('state',group[who])
    final=call('play',active,move=[[113,'T']])
    assert not final['over'] and final['review']
    for j in range(1,size):
        final=call('accept',call('state',group[(who+j)%size]))
    assert final['over']
    for i,(_,score) in enumerate(final['players']):
        assert score==(2+10*(size-1) if i==who else -10)
    call('play',active,bad=True,move=[[113,'T']])
    assert call('state',first)['players']==final['players']
    assert call('join',code=first['code'],name='Host')['me']==0
    raw(dict(action='state',code=first['code'],token=first['token']),users['extra'],400)
    ranks=raw(dict(action='standings'),users['Host'])['rows']
    assert next(r[2] for r in ranks if r[1]=='TesterHost')==size-1
host.shutdown()
store.db.close()
store=Accounts(path)
assert len(store.standings(1)['rows'])==4
print('Sign-up, login, isolation, logout, standings and restart passed')
assert Counter(server.bonus.values())==dict(DW=17,TW=8,DL=24,TL=12)
for i in range(225):
    r,c=divmod(i,15)
    for a,b in [(14-r,c),(r,14-c),(c,r),(14-c,14-r)]:
        assert server.bonus.get(i)==server.bonus.get(a*15+b)
print('Symmetry, counts and terminal scoring passed')


def check_score(existing,move,score):
    board=['']*225
    for i,c in existing:
        board[i]=c
    p=dict(score=0,rack=[c for _,c in move])
    server.play(dict(board=board),p,list(map(list,move)))
    assert p['score']==score,(p,score)
check_score([(112,'A'),(113,'T')],[(97,'I')],2)
# New DW at B2 makes AT and IT.
check_score([(15,'A'),(1,'I')],[(16,'T')],8)
check_score([(79,'A')],[(80,'T')],4)
check_score([(106,'A')],[(105,'T')],6)
check_score([(107,'A')],[(108,'T')],3)
check_score([],list(zip(range(107,113),'STREAM')),18)
check_score([],list(zip(range(107,114),'STREAMS')),70)
check_score([],list(zip(range(112,116),'QUIZ')),44)
# N2 doubles the word and J2 triples Q. The U already exists.
check_score([(25,'U')],[(24,'Q'),(26,'A'),(27,'R'),(28,'T')],68)
# B2 and N2 double the same word. Existing TL cells no longer count.
word='INTERNATIONAL'
check_score(list(zip(range(17,28),word[1:-1])),[(16,'I'),(28,'L')],52)
# A1 and H1 triple the word. D1 already covered. Seven new letters.
word='TRAINERS'
check_score([(3,'I')],[(j,c) for j,c in enumerate(word) if j!=3],8*9+50)
# TL blank at F6 stays zero.
player=dict(score=0,rack=['?'])
board=['']*225
board[79]='A'
server.play(dict(board=board),player,[[80,'t']])
assert player['score']==1
# Hypothetical QUIT with TL and DW three steps apart.
from unittest.mock import patch
with patch.dict(server.bonus,{109:'TL'}):
    check_score([],list(zip(range(109,113),'QUIT')),66)
print('Bonuses passed')

g=dict(board=['']*225)
p=dict(name='First',score=0,rack=['?','T'])

server.play(g,p,[[112,'a'],[113,'T']])
assert p['score']==2 and not p['rack']
q=dict(name='Second',score=0,rack=['N','?','Z'])
server.play(g,q,[[127,'N']])
assert q['score']==1
server.settle(dict(players=[p,q],log=[]))
assert p['score']==12 and q['score']==-9
print('Blanks and settlement passed')

server.MAX_ROOMS_PER_ACCOUNT=1000 # isolated rule fixtures intentionally create many rooms
def match(policy='lose',timed=False,size=2):
    s=server.request(dict(action='create',code='',token='',name='Host',size=size,policy=policy,dictionary='BL' if timed else 'NWL',speed='tournament' if timed else 'casual'),(2,'Host'),store)
    for i in range(1,size):
        server.request(dict(action='join',code=s['code'],token='',name=str(i)),(i+2,str(i)),store)
    g=server.rooms[s['code']]
    g['turn']=0
    g['players'][0]['rack']=list('ATHELLO')
    return g

def move(g,action,**fields):
    p=g['players'][g['turn']]
    code=next(k for k,v in server.rooms.items() if v is g)
    return server.request(dict(action=action,code=code,token=p['token'],rev=g['rev'],**fields),(p['uid'],p['name']),store)

server.lexicons={'NWL':{'AT','IT'}}
for policy in ['lose','five','free']:
    g=match(policy)
    before=g['bag'].copy()
    move(g,'play',move=[[112,'H'],[113,'L']])
    result=move(g,'challenge',words=[0])
    assert not any(g['board']) and result['turn']==1 and g['players'][0]['rack']==list('ATHELLO')
    assert g['bag']==before and g['players'][0]['score']==0
    g=match(policy)
    g['board'][15]='A';g['board'][1]='I'
    move(g,'play',move=[[16,'T']])
    move(g,'challenge',words=[0,1])
    assert g['players'][0]['score']==(18 if policy=='five' else 8)
    assert g['turn']==(0 if policy=='lose' else 1)

g=match('free')
g['board'][15]='A';g['board'][1]='X'
move(g,'play',move=[[16,'T']])
assert len(g['review']['words'])==2
good=g['review']['words'].index('AT')
move(g,'challenge',words=[good])
assert not g['board'][16] and g['players'][0]['score']==0
g=match('five')
g['board'][15]='A';g['board'][1]='I'
move(g,'play',move=[[16,'T']])
move(g,'challenge')
assert g['players'][0]['score']==18

g=match(timed=True)
g['bag']=[]
g['players'][0]['rack']=list('HL')
move(g,'play',move=[[112,'H'],[113,'L']])
move(g,'challenge',words=[0])
assert not g['over'] and g['skips']==1 and not any(g['board'])
g=match(timed=True,size=4)
g['elapsed'][0]=1561
move(g,'swap',tiles=['T'])
for i in range(5):
    assert not g['over']
    move(g,'pass')
assert g['over'] and g['fees']==[20,0,0,0]
assert [server.overtime(t) for t in (1499,1500,1500.9,1501,1560,1561)]==[0,0,0,10,10,20]
g=match()
move(g,'pass')
move(g,'swap',tiles=g['players'][1]['rack'][:1])
assert g['skips']==0
server.lexicons={}
g=match()
g['timed']=True
g['limit']=1500
move(g,'play',move=[[112,'A'],[113,'T']])
move(g,'challenge',words=[0])
assert g['ruling']==['AT']
assert server.clock(g,g['start']+100)==g['elapsed']
move(g,'rule',valid=False)
assert not any(g['board']) and g['turn']==1
g=match()
g['bag']=['?','A']
server.opening(g)
assert g['turn']==1 and len(g['bag'])==2
print('Draw, review, challenge, rollback, streaks and overtime passed')

assert server.settings({})==('standard',900)
assert server.settings({'timed':True})==('standard',900)
for value in (0,181,2.5,True,'25'):
    try:
        server.settings(dict(speed='custom',minutes=value))
    except ValueError:
        continue
    raise AssertionError('invalid custom length')
prior=store.standings(2)
store.db.execute('CREATE TABLE results(game,uid,score,win,tie)')
store.db.execute("INSERT INTO results VALUES('legacy',2,9999,1,0)")
store.db.commit()
for preset in ('casual','blitz','rapid','standard','custom'):
    g=match()
    g['speed'],g['limit']=server.settings(dict(speed=preset,minutes=25))
    g['timed']=bool(g['limit'])
    for j in range(4):
        move(g,'pass')
    assert g['over'] and store.standings(2)==prior
for size in (2,3,4):
    g=match(timed=True,size=size)
    for i,p in enumerate(g['players']):
        p['rack']=['A']
        p['score']=500 if i==0 else 200-i
    g['elapsed'][0]=2099
    assert not server.expire(g,g['start']+.99)
    before={r[1]:r[3] for r in store.standings(2)['rows']}
    assert server.expire(g,g['start']+1)
    assert g['forfeit']==0 and g['fees'][0]==100 and g['over']
    server.save_result(g,store)
    after={r[1]:r[3] for r in store.standings(2)['rows']}
    assert after['TesterHost']==before['TesterHost']
    assert after['Tester1']==before['Tester1']+1
    assert not server.expire(g,g['start']+5)
    server.save_result(g,store)
    assert after=={r[1]:r[3] for r in store.standings(2)['rows']}
print('Tournament-only leaderboard, preserved legacy data, custom validation and forfeit winners passed')

def as_player(g,seat,action,**kwargs):
    player=g['players'][seat]
    code=next(k for k,v in server.rooms.items() if v is g)
    return server.request(dict(action=action,code=code,token='',rev=g['rev'],**kwargs),(player['uid'],player['name']),store)

def denied(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError('Action should be denied')

g=match(size=4)
server.lexicons={'NWL':{'AT','IT'}}
result=move(g,'play',move=[[112,'H'],[113,'L']])
assert 59<=result['review']['remaining']<=60
assert result['review']['eligible']==[1,2,3] and g['turn']==1
denied(lambda:as_player(g,0,'challenge',words=[0]))
denied(lambda:as_player(g,3,'pass'))
with patch('server.time.monotonic',return_value=g['review']['deadline']-.001):
    as_player(g,3,'challenge',words=[0])
assert not g['review'] and g['turn']==1 and not any(g['board'])
g=match(size=3)
move(g,'play',move=[[112,'A'],[113,'T']])
with patch('server.time.monotonic',return_value=g['review']['deadline']):
    denied(lambda:as_player(g,2,'challenge',words=[0]))
assert not g['review'] and g['board'][112]=='A'
g=match(size=4)
g['players'][1]['rack']=list('SONRIME')
move(g,'play',move=[[112,'A'],[113,'T']])
old=g['review']['id']
denied(lambda:move(g,'play',move=[[1,'S']]))
assert g['review']['id']==old
move(g,'play',move=[[114,'S']])
assert g['review']['words']==['ATS'] and g['turn']==2
denied(lambda:as_player(g,3,'challenge',words=[0],reviewId=old))
as_player(g,0,'challenge',words=[0])
assert g['board'][112:115]==['A','T',''] and g['turn']==2
for action in ('pass','swap'):
    g=match(size=3)
    move(g,'play',move=[[112,'A'],[113,'T']])
    move(g,action,tiles=g['players'][1]['rack'][:1])
    assert g['turn']==2 and not g['review']
    denied(lambda:as_player(g,2,'challenge',words=[0]))
g=match(size=4)
move(g,'play',move=[[112,'A'],[113,'T']])
as_player(g,3,'challenge',words=[0])
assert g['turn']==1 and g['lost'][3]==1
denied(lambda:as_player(g,3,'challenge',words=[0]))
move(g,'pass');move(g,'pass')
assert g['turn']==0 and g['lost'][3]==0
server.lexicons={}
g=match(size=4)
move(g,'play',move=[[112,'H'],[113,'L']])
as_player(g,2,'challenge',words=[0])
denied(lambda:as_player(g,3,'challenge',words=[0]))
denied(lambda:as_player(g,1,'rule',valid=True))
with patch('server.time.monotonic',return_value=g['review']['deadline']+20):
    as_player(g,2,'rule',valid=False)
assert not g['review'] and not any(g['board'])
g=match(size=4,timed=True)
g['bag']=[];g['players'][0]['rack']=['A','T']
move(g,'play',move=[[112,'A'],[113,'T']])
assert g['review']['closing'] and not g['over']
denied(lambda:move(g,'pass'))
deadline=g['review']['deadline']
assert server.expire_review(g,deadline) and g['over'] and g['elapsed'][1]==0
print('Shared deadline, turn handoff, stale submissions, non-active challengers, manual decisions and final plays passed')

# Synthetic fixtures test import mechanics, not official dictionary contents.
from nwl import read_list
from itertools import product,islice
from pathlib import Path
with tempfile.TemporaryDirectory() as folder:
    fixture=Path(folder)/'mock.txt'
    fixture.write_text('AT\nIT\n')
    denied(lambda:read_list(fixture))
    fixture.write_text(json.dumps(dict(lexicon='OTHER',words=[['AT']])))
    denied(lambda:read_list(fixture))
    fixture.write_text('\n'.join(''.join(chars) for chars in islice(product(letters[:26],repeat=4),196599))+'\nAT\nIT\n')
    imported=read_list(fixture)
    assert len(imported)==196601 and 'AT' in imported and 'HL' not in imported
    with patch('nwl.COUNT',2):
        fixture.write_text(json.dumps(dict(lexicon='NWL2023',words=[['at'],['at'],['it']])))
        assert read_list(fixture)=={'AT','IT'}
    server.lexicons={'NWL':imported}
    g=match(size=3)
    result=move(g,'play',move=[[112,'H'],[113,'L']])
    assert result['strict'] and result['edition']=='NWL2023' and result['review']
    as_player(g,2,'challenge',words=[0])
    assert not any(g['board']) and not g['ruling']
    denied(lambda:server.request(dict(action='create',code='',token='',dictionary='other'),(2,'Host'),store))
print('NWL2023 import, wrong edition, incomplete file, dictionary override and challenge checks passed')

assert all(w in server.house for w in ['QI','ZA','PHO','AT','BITCOIN','BLOCKCHAIN'])
assert 'ZXQZX' not in server.house
assert all(2<=len(w)<=15 and w.isascii() and w.isalpha() and w.isupper() for w in server.house)
denied(lambda:server.request(dict(action='create',code='',token='',speed='tournament',dictionary='NWL'),(2,'Host'),store))
for w,valid in [('QI',True),('ZA',True),('ZXQZX',False)]:
    g=match(size=3)
    g['dictionary']='BL'
    g['players'][0]['rack']=list(w.ljust(7,'A'))
    s=move(g,'play',move=[[112+i,c] for i,c in enumerate(w)])
    assert s['strict'] and s['edition']=='BL1'
    result=as_player(g,2,'challenge',words=[0])
    assert not result['ruling'] and bool(g['board'][112])==valid
print('House dictionary, ranked isolation and automatic online rulings passed')

g=match(size=3)
move(g,'play',move=[[112,'A'],[113,'T']])
as_player(g,2,'resign')
assert g['over'] and g['forfeit']==2 and g['endReason']=='resigned' and not g['ranked'] and not any(g['board'])
print('Multiplayer resignation rollback passed')
