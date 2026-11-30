#!/usr/bin/env python3
"""Two-player room server for the included game. Python 3 standard library only."""
import argparse, json, secrets, string, time, threading, socket, os, gzip, math, sqlite3, hashlib, re
from urllib.parse import urlsplit
from urllib.request import urlopen, Request
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
ROOT=Path(__file__).resolve().parent
GAME=(ROOT/'FIFA_27.html').read_bytes()
GAME_GZIP=gzip.compress(GAME,compresslevel=5)
PUBLIC=bool(os.environ.get('RENDER') or os.environ.get('PUBLIC_HOST'))
rooms={}; lock=threading.RLock(); alphabet='ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
# Roster: 3 reserved entries followed by 716 selectable teams.
def team_id(n):
    if type(n) is not int or not 3<=n<=718: raise ValueError('Invalid team')
    return n
def public(r):
    return {'started':r['started'],'mode':r.get('mode','clubs'), **{k: {x:r[k][x] for x in ('team','ready','squad','formation') if x in r[k]} if r.get(k) else None for k in ('host','guest')}}
def squad_data(d):
    src=d.get('squad'); form=d.get('formation','4-3-3')
    if not isinstance(src,list) or len(src)!=11 or not isinstance(form,str) or len(form)>16: raise ValueError('An Ultimate squad requires 11 players')
    out=[];ids=set()
    for c in src:
        if not isinstance(c,dict): raise ValueError('Invalid squad card')
        name=str(c.get('name',''))[:80];pos=c.get('pos');ovr=c.get('ovr');rid=c.get('rosterId',0)
        if not name or pos not in ('GK','LB','CB','RB','CDM','CM','CAM','LM','RM','LW','RW','ST','CF','LWB','RWB') or type(ovr) is not int or not 1<=ovr<=99 or type(rid) is not int: raise ValueError('Invalid player')
        if not out and pos!='GK': raise ValueError('Starting goalkeeper required')
        k=str(c.get('megaId') or rid or name)[:100]
        if k in ids:raise ValueError('Duplicate player')
        ids.add(k)
        o={'name':name,'pos':pos,'ovr':ovr,'rosterId':rid,'club':str(c.get('club',''))[:80],'moves':max(1,min(5,int(c.get('moves',2)))),'weakFoot':max(1,min(5,int(c.get('weakFoot',3)))),'age':max(16,min(50,int(c.get('age',25)))),'special':c.get('special') if c.get('special') in ('Icon','Hero','TOTW') else '', 'megaId':str(c.get('megaId',''))[:100], 'prospect':bool(c.get('prospect'))}
        stats=c.get('megaStats')
        if isinstance(stats,list) and len(stats)==6 and all(type(v) is int and 1<=v<=99 for v in stats):o['megaStats']=stats
        out.append(o)
    return out,form
def put_squad(p,d):
    p['squad'],p['formation']=squad_data(d);p['team']=team_id(d.get('team'));p['ready']=False
def player(team): return {'token':secrets.token_urlsafe(24),'team':team_id(team),'ready':False,'seen':time.monotonic()}
def sweep():
    now=time.monotonic()
    for code,r in list(rooms.items()):
        if now-r['host']['seen']>40: del rooms[code];continue
        if r['guest'] and now-r['guest']['seen']>20:r['guest']=None;r['keys']=[];r['events']=[]
CREST_FEEDS={'aus.1', 'conmebol.sudamericana', 'ger.3', 'usa.1', 'por.1', 'chn.1', 'conmebol.libertadores', 'bel.1', 'arg.1', 'fra.2', 'swe.1', 'eng.4', 'den.1', 'rou.1', 'ger.1', 'tur.1', 'aut.1', 'ita.1', 'ita.2', 'sco.1', 'ksa.1', 'ned.1', 'pol.1', 'nor.1', 'esp.2', 'fra.1', 'gre.1', 'kor.1', 'eng.1', 'ger.2', 'irl.1', 'eng.2', 'ind.1', 'fifa.world', 'esp.1', 'eng.3', 'sui.1'}
crest_cache={}
crest_lock=threading.Lock()
def league_crests(code):
    if code not in CREST_FEEDS: raise ValueError('Unknown league')
    with crest_lock:
        hit=crest_cache.get(code)
    if hit and time.monotonic()-hit[0]<86400: return hit[1]
    url='https://site.web.api.espn.com/apis/site/v2/sports/soccer/'+code+'/teams?limit=150'
    with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0','Accept':'application/json'}),timeout=7) as resp:
        data=json.loads(resp.read(2500000))
    teams=data.get('sports',[{}])[0].get('leagues',[{}])[0].get('teams',[])
    result={'teams':[{k:t['team'].get(k) for k in ('displayName','shortDisplayName','name','location','abbreviation','logos')} for t in teams if isinstance(t,dict) and isinstance(t.get('team'),dict)]}
    with crest_lock: crest_cache[code]=(time.monotonic(),result)
    return result

CREST_FEEDS.add('mex.1')
CATALOG_URLS={
 'svg':'https://api.github.com/repos/JoseArroyave/football-logos/git/trees/main?recursive=1',
 'teams':'https://raw.githubusercontent.com/palprateek/ea-fc-26-team-picker/main/data/teams.json'}
catalog_cache={}; catalog_locks={k:threading.Lock() for k in CATALOG_URLS}
def crest_catalog(kind):
    if kind not in CATALOG_URLS: raise ValueError('Unknown crest catalog')
    with catalog_locks[kind]:
        hit=catalog_cache.get(kind)
        if hit and time.monotonic()-hit[0]<86400:return hit[1]
        try:
            with urlopen(Request(CATALOG_URLS[kind],headers={'User-Agent':'FootballRoomCrestCatalog/1.0','Accept':'application/json'}),timeout=9) as r:
                data=json.loads(r.read(5000000))
            if kind=='svg':
                if not isinstance(data,dict) or not isinstance(data.get('tree'),list) or data.get('truncated'):raise ValueError('Incomplete catalog')
                data={'tree':[{'type':'blob','path':x['path']} for x in data['tree'] if x.get('type')=='blob' and isinstance(x.get('path'),str) and x['path'].startswith('logos/') and x['path'].lower().endswith('.svg')]}
            elif not isinstance(data,list):raise ValueError('Invalid catalog')
            catalog_cache[kind]=(time.monotonic(),data);return data
        except Exception:
            if hit:return hit[1]
            raise

# Manual profile backups: high-entropy bearer recovery key, hashed at rest.
# Use CLOUD_SAVE_DB on a persistent disk for durable backups.
CLOUD_DB=os.environ.get('CLOUD_SAVE_DB','/tmp/football27-cloud.sqlite3')
CLOUD_LIMIT=3_000_000
CLOUD_ALLOWED={'','.backup','.updated'}|{'.career.'+role+suffix for role in ('M','P') for suffix in ('.laliga','.premier','.national','.mx')}
cloud_lock=threading.Lock()
def cloud_api(action,d):
    token=d.get('token','')
    if action!='cloud-create' and (not isinstance(token,str) or not re.fullmatch(r'[0-9a-f]{64}',token)):
        raise ValueError('Invalid recovery key')
    payload=None
    if action in ('cloud-create','cloud-upload'):
        data=d.get('data')
        if not isinstance(data,dict) or not data or any((k not in CLOUD_ALLOWED and not re.fullmatch(r"\.career\.[MP]\.league[0-9]{1,2}",k)) or not isinstance(v,str) for k,v in data.items()):raise ValueError('Invalid profile backup')
        for k,v in data.items():
            if k=='.updated':
                if len(v)>100:raise ValueError('Invalid update date')
                continue
            value=json.loads(v)
            if not isinstance(value,dict) or not isinstance(value.get('team'),list) or len(value['team'])<11:raise ValueError('Invalid saved club')
        payload=json.dumps(data,separators=(',',':'),ensure_ascii=False).encode()
        if len(payload)>CLOUD_LIMIT:raise ValueError('Profile exceeds the 3 MB cloud backup limit')
    with cloud_lock, sqlite3.connect(CLOUD_DB,timeout=3) as db:
        db.execute('CREATE TABLE IF NOT EXISTS backups (digest TEXT PRIMARY KEY, data BLOB NOT NULL, updated INTEGER NOT NULL)')
        now=int(time.time())
        db.execute('DELETE FROM backups WHERE updated<?',(now-30*86400,))
        if action=='cloud-create':
            count,size=db.execute('SELECT count(*),coalesce(sum(length(data)),0) FROM backups').fetchone()
            if count>=200 or size+len(payload)>50_000_000:raise ValueError('Cloud storage is full')
            token=secrets.token_hex(32);digest=hashlib.sha256(token.encode()).hexdigest()
            db.execute('INSERT INTO backups VALUES (?,?,?)',(digest,payload,now));return {'ok':True,'token':token,'updated':now}
        digest=hashlib.sha256(token.encode()).hexdigest()
        row=db.execute('SELECT data,updated FROM backups WHERE digest=?',(digest,)).fetchone()
        if not row:raise ValueError('Backup not found or expired')
        if action=='cloud-restore':return {'ok':True,'data':json.loads(row[0]),'updated':row[1]}
        if action=='cloud-upload':
            size=db.execute('SELECT coalesce(sum(length(data)),0) FROM backups').fetchone()[0]
            if size-len(row[0])+len(payload)>50_000_000:raise ValueError('Cloud storage is full')
            db.execute('UPDATE backups SET data=?,updated=? WHERE digest=?',(payload,now,digest));return {'ok':True,'updated':now}
        raise ValueError('Unknown backup action')

class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*args): pass
    def setup(self):
        super().setup();self.connection.settimeout(20)
    def send_bytes(self,code,body,typ,encoding=None):
        self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY')
        if encoding:self.send_header('Content-Encoding',encoding);self.send_header('Vary','Accept-Encoding')
        self.end_headers()
        try:self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def reply(self,code,obj): self.send_bytes(code,json.dumps(obj,separators=(',',':'),ensure_ascii=False).encode(),'application/json; charset=utf-8')
    def do_GET(self):
        path=self.path.split('?')[0]
        if path in ('/','/FIFA_27.html','/index.html'):
            compressed='gzip' in self.headers.get('Accept-Encoding','')
            self.send_bytes(200,GAME_GZIP if compressed else GAME,'text/html; charset=utf-8','gzip' if compressed else None)
        elif path.startswith('/crest-catalog/'):
            try:self.reply(200,crest_catalog(path.split('/')[-1]))
            except Exception:self.reply(503,{'error':'Crest catalog unavailable'})
        elif path.startswith('/crests/'):
            try:self.reply(200,league_crests(path.split('/')[-1]))
            except Exception:self.reply(503,{'error':'Crest provider unavailable'})
        elif path=='/healthz':self.reply(200,{'ok':True,'service':'football-rooms','version':1})
        else:self.reply(404,{'error':'Not found'})
    def do_POST(self):
        try:
            if not self.path.startswith('/api/'):return self.reply(404,{'error':'Not found'})
            origin=self.headers.get('Origin')
            if origin and (urlsplit(origin).netloc.lower()!=self.headers.get('Host','').lower()):
                return self.reply(403,{'error':'Open the game on its own website'})
            n=int(self.headers.get('Content-Length','0'))
            is_cloud=self.path in ('/api/cloud-create','/api/cloud-upload','/api/cloud-restore')
            if n<1 or n>(3_200_000 if is_cloud else 300000): return self.reply(413,{'error':'Invalid request size'})
            d=json.loads(self.rfile.read(n));action=self.path.split('?')[0].removeprefix('/api/')
            if not isinstance(d,dict):raise ValueError('Invalid request')
            if is_cloud:
                try:return self.reply(200,cloud_api(action,d))
                except sqlite3.Error:return self.reply(503,{'error':'Cloud storage unavailable'})
            with lock:
                sweep();code=str(d.get('code','')).upper()
                if action=='matchmake':
                    team=team_id(d.get('team'))
                    candidate=next(((k,v) for k,v in rooms.items() if v.get('public_match') and not v['started'] and not v['guest']),None)
                    if candidate:
                        code,r=candidate;p=player(team);r['guest']=p
                        out={'code':code,'token':p['token'],'role':'guest','room':public(r)}
                    else:
                        if len(rooms)>=50:raise ValueError('Server room limit reached')
                        code=''.join(secrets.choice(alphabet) for _ in range(6))
                        while code in rooms:code=''.join(secrets.choice(alphabet) for _ in range(6))
                        p=player(team);r=rooms[code]={'mode':'clubs','public_match':True,'host':p,'guest':None,'started':False,'keys':[],'events':[],'state':None,'last_event':0}
                        out={'code':code,'token':p['token'],'role':'host','room':public(r)}
                elif action=='create':
                    if len(rooms)>=50: raise ValueError('Server room limit reached')
                    code=''.join(secrets.choice(alphabet) for _ in range(6))
                    while code in rooms:code=''.join(secrets.choice(alphabet) for _ in range(6))
                    p=player(d.get('team'));mode='ultimate' if d.get('mode')=='ultimate' else 'clubs'
                    if mode=='ultimate':put_squad(p,d)
                    r=rooms[code]={'mode':mode,'host':p,'guest':None,'started':False,'keys':[],'events':[],'state':None,'last_event':0};out={'code':code,'token':p['token'],'role':'host','room':public(r)}
                else:
                    r=rooms.get(code)
                    if not r:raise ValueError('Room not found or host disconnected')
                    if action=='join':
                        if r['guest'] or r['started']:raise ValueError('Room is full or match already started')
                        p=player(d.get('team'))
                        if r.get('mode')=='ultimate' and d.get('squad'):put_squad(p,d)
                        r['guest']=p
                        out={'code':code,'token':p['token'],'role':'guest','room':public(r)}
                    else:
                        role=d.get('role');p=r.get(role) if role in ('host','guest') else None
                        if not p or not secrets.compare_digest(p['token'],str(d.get('token',''))):return self.reply(403,{'error':'Room session expired'})
                        p['seen']=time.monotonic()
                        if action=='team':
                            if r['started']:raise ValueError('Match already started')
                            p['team']=team_id(d.get('team'));p['ready']=False
                        elif action=='squad':
                            if r['started'] or r.get('mode')!='ultimate':raise ValueError('Squad changes unavailable')
                            put_squad(p,d)
                        elif action=='ready':
                            if r.get('mode')=='ultimate' and d.get('ready') and not p.get('squad'):raise ValueError('Select an Ultimate squad')
                            if r['started']:raise ValueError('Match already started')
                            p['ready']=bool(d.get('ready'))
                        elif action=='start':
                            if role!='host':raise ValueError('Only the host can start')
                            if not r['guest'] or not r['host']['ready'] or not r['guest']['ready']:raise ValueError('Both players must be ready')
                            if r.get('mode')=='ultimate':
                                if not r['host'].get('squad') or not r['guest'].get('squad'):raise ValueError('Both Ultimate squads required')
                            elif r['host']['team']==r['guest']['team']:raise ValueError('Choose two different teams')
                            r['started']=True
                        elif action=='rematch':
                            if not r['started'] or not (r.get('state') or {}).get('done'):raise ValueError('Match must finish first')
                            r['started']=False;r['state']=None;r['keys']=[];r['events']=[];r['last_event']=0
                            r['host']['ready']=False
                            if r['guest']:r['guest']['ready']=False
                        elif action=='leave':
                            if role=='host':del rooms[code]
                            else:r['guest']=None;r['keys']=[];r['events']=[]
                            return self.reply(200,{'ok':True})
                        elif action=='poll':
                            if role=='host':
                                if isinstance(d.get('state'),dict) and r['started']:r['state']=d['state']
                            else:
                                valid_keys={'KeyW','KeyA','KeyS','KeyD','ShiftLeft','ShiftRight','KeyZ'}
                                r['keys']=[k for k in d.get('keys',[]) if isinstance(k,str) and k in valid_keys][:7]
                                for e in d.get('events',[])[:100]:
                                    if not isinstance(e,dict) or type(e.get('id')) is not int or e['id']<=r['last_event'] or e.get('a') not in ('pass','shot','switch','through','lob','curl','slide','tackle','skill','chip','driven','power'):continue
                                    r['last_event']=e['id'];r['events'].append({'id':e['id'],'a':e['a'],'down':bool(e.get('down')),'power':max(.08,min(1,float(e.get('power',.65))))})
                                r['events']=r['events'][-100:]
                        else:raise ValueError('Unknown room action')
                        out={'room':public(r)}
                        if action=='poll':
                            if role=='host':
                                ack=d.get('ack')
                                if type(ack) is int:r['events']=[e for e in r['events'] if e['id']>ack]
                                out.update(keys=r['keys'] if r.get('guest') else [],events=r['events'])
                                if type(ack) is not int:r['events']=[]
                            else:out['state']=r['state']
            self.reply(200,out)
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError) as e:self.reply(400,{'error':str(e) or 'Invalid request'})
        except (ConnectionResetError,BrokenPipeError,TimeoutError):pass
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=int(os.environ.get('PORT','8765')));p.add_argument('--bind',default='0.0.0.0');a=p.parse_args()
    server=ThreadingHTTPServer((a.bind,a.port),Handler)
    server.daemon_threads=True
    print(f'FIFA room server: http://localhost:{a.port}',flush=True)
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:s.connect(('192.0.2.1',80));print(f'LAN address: http://{s.getsockname()[0]}:{a.port}',flush=True)
    except OSError:pass
    print('Keep this window open. Ctrl+C to stop.',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
