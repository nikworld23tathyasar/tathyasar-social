"""Publishes approved posts to Instagram when their time comes (official Instagram API with Unified Login).
Folders: posts/YYYY-MM-DD-HHMM or posts/YYYY-MM-DD (= 19:00), India time, with caption.txt and reel.mp4 or 1.jpg, 2.jpg ...
Only a folder that has a file named "approved" is posted. A post more than 10 hours late is skipped, never sent late.
Settings: IG_TOKEN (secret), MEDIA_REPO (GitHub owner/name) or MEDIA_BASE (public address of this folder). Test without posting: python3 post.py --check"""
import os,sys,re,json,time,subprocess,datetime as D,requests
USER=os.environ.get('IG_USER','tathyasar')
ROOT=os.path.dirname(os.path.abspath(__file__));API=os.environ.get('IG_API','https://graph.facebook.com/v27.0').rstrip('/')
IST=D.timezone(D.timedelta(hours=5,minutes=30));LATE=10;LOG=f'{ROOT}/posted.json';WAIT=float(os.environ.get('IG_WAIT','10'))
class Stop(Exception): pass
def call(method,path,**p):
    p['access_token']=os.environ['IG_TOKEN']
    try: r=requests.request(method,f'{API}/{path}',**({'params':p} if method=='GET' else {'data':p}),timeout=120)
    except requests.RequestException as e: raise Stop(f'{path}: no answer ({type(e).__name__})')   # never print the address, it holds the token
    try: d=r.json()
    except ValueError: raise Stop(f'{path}: HTTP {r.status_code}, not JSON')
    if r.status_code!=200 or 'error' in d: raise Stop(f"{path}: HTTP {r.status_code} {d.get('error',{}).get('message',d)}")
    return d
def when(n):
    m=re.fullmatch(r'(\d{4}-\d\d-\d\d)(?:-(\d{4}))?',n)
    return D.datetime.strptime(m[1]+(m[2] or '1900'),'%Y-%m-%d%H%M').replace(tzinfo=IST) if m else None
def read(n):
    f=f'{ROOT}/posts/{n}';names=os.listdir(f)
    if 'caption.txt' not in names: raise Stop(f'{n}: caption.txt is missing')
    cap=open(f'{f}/caption.txt',encoding='utf8').read().strip()
    if len(cap)>2200 or len(re.findall(r'#\w',cap))>30: raise Stop(f'{n}: caption is over 2,200 characters or 30 hashtags')
    pics=sorted((x for x in names if re.fullmatch(r'\d+\.jpg',x)),key=lambda x:int(x[:-4]));media=['reel.mp4'] if 'reel.mp4' in names else pics
    if not media or len(media)>10: raise Stop(f'{n}: needs reel.mp4 or 1 to 10 numbered .jpg pictures')
    return cap,media
def ready(cid):
    for _ in range(40):
        s=call('GET',cid,fields='status_code,status')
        if s.get('status_code')=='FINISHED': return
        if s.get('status_code') in('ERROR','EXPIRED'): raise Stop(f"Instagram refused the file: {s.get('status')}")
        time.sleep(WAIT)
    raise Stop('Instagram did not finish reading the file')
def links(n,media):
    """Public links. With MEDIA_REPO set, each post gets its own small commit (tag media/NAME): jsDelivr refuses repositories over 50 MB."""
    if not os.environ.get('MEDIA_REPO'): return [f"{os.environ['MEDIA_BASE'].rstrip('/')}/posts/{n}/{m}" for m in media]
    who={k:v for r in('AUTHOR','COMMITTER') for k,v in((f'GIT_{r}_NAME','poster'),(f'GIT_{r}_EMAIL','poster@localhost'),(f'GIT_{r}_DATE','2027-01-01T00:00:00Z'))}   # same files, same commit
    def git(*a):
        r=subprocess.run(['git','-C',ROOT,*a],capture_output=True,text=True,env={**os.environ,**who})
        if r.returncode: raise Stop(f'{n}: git {a[0]} failed: {r.stderr.strip()[-200:]}')
        return r.stdout.strip()
    sha=git('commit-tree',f'HEAD:posts/{n}','-m',f'Media of {n}');git('push','--quiet','--force','origin',f'{sha}:refs/tags/media/{n}')
    return [f"https://cdn.jsdelivr.net/gh/{os.environ['MEDIA_REPO']}@{sha}/{m}" for m in media]
def opens(u):
    for i in range(4):                                     # a new commit can take a moment to appear
        r=requests.head(u,timeout=60,allow_redirects=True)
        if r.status_code==200: return r
        if i<3: time.sleep(WAIT/2)
    raise Stop(f'file is not public, HTTP {r.status_code}: {u}')
def publish(uid,n,cap,media):
    urls=links(n,media)
    for u in urls: opens(u)
    if media[0]=='reel.mp4': c=call('POST',f'{uid}/media',media_type='REELS',video_url=urls[0],caption=cap,share_to_feed='true',thumb_offset='500',is_ai_generated='true')['id']
    elif len(urls)==1: c=call('POST',f'{uid}/media',image_url=urls[0],caption=cap)['id']
    else:
        kids=[call('POST',f'{uid}/media',image_url=u,is_carousel_item='true')['id'] for u in urls]
        for k in kids: ready(k)
        c=call('POST',f'{uid}/media',media_type='CAROUSEL',children=','.join(kids),caption=cap)['id']
    ready(c);return call('POST',f'{uid}/media_publish',creation_id=c)['id']
def main():
    check='--check' in sys.argv;now=D.datetime.now(IST);log=json.load(open(LOG,encoding='utf8')) if os.path.exists(LOG) else {};bad=0
    acc=call('GET','me/assigned_instagram_accounts',fields='id,username').get('data',[])
    uid=next((a['id'] for a in acc if a.get('username')==USER),None)
    if not uid: raise Stop(f"the key does not cover @{USER}, only: {', '.join(a.get('username','?') for a in acc) or 'no account'}")
    print('Connected to @'+USER)
    for n in sorted(os.listdir(f'{ROOT}/posts')):
        t=when(n)
        if not t or n in log: continue
        ok=os.path.exists(f'{ROOT}/posts/{n}/approved')
        if not check and (t>now or not ok): continue
        try:
            cap,media=read(n)
            if check:
                for m,u in zip(media,links(n,media)): print('  ',m,opens(u).headers.get('content-type'))
                print(n,'|',len(media),'file(s) |','approved' if ok else 'NOT approved')
                continue
            if now-t>D.timedelta(hours=LATE): print(n,'missed its time, skipped');log[n]={'skipped':'too late'};continue
            old=next((m for m in call('GET',f'{uid}/media',fields='caption,permalink',limit=20).get('data',[]) if (m.get('caption')or'').strip()==cap),None)
            if old: log[n]={'link':old.get('permalink'),'note':'was already on Instagram'};print(n,'is already on Instagram');continue
            i=publish(uid,n,cap,media);log[n]={'id':i,'time':now.isoformat(timespec='minutes')};print(n,'POSTED')
        except Stop as e: bad=1;print('PROBLEM',n,e)
        finally:
            if not check: json.dump(log,open(LOG,'w',encoding='utf8'),ensure_ascii=False,indent=1)
    return bad
if __name__=='__main__':
    try: sys.exit(main())
    except Stop as e: sys.exit(f'PROBLEM {e}')
