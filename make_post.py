"""Makes one Instagram post from a post.json file.
Usage: python3 make_post.py posts/2026-12-31-0800            (carousel: 1.jpg, 2.jpg ...)
       python3 make_post.py posts/2027-01-01-0800 VOICEDIR   (video: reel.mp4; VOICEDIR has 000.wav, 001.wav ...)
Words between *stars* are orange. Needs Pillow (with raqm); video also needs numpy, soundfile and ffmpeg."""
import sys,os,json,re,subprocess
from PIL import Image,ImageDraw,ImageFont
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets')
NAVY,ORANGE,WHITE,PALE,PANEL=(20,40,90),(255,159,28),(255,255,255),(201,211,238),(34,58,117)
_f={}
def font(size,bold=False):
    k=(size,bold)
    if k not in _f: _f[k]=ImageFont.truetype(f"{A}/Mukta_{'800ExtraBold' if bold else '600SemiBold'}.ttf",size,layout_engine=ImageFont.Layout.RAQM)
    return _f[k]
def lines(text,f,width):
    out=[]
    for para in text.split('\n'):
        cur=[];w=0;hot=False;sp=f.getlength(' ')
        for word in para.split():
            on=hot or word.startswith('*')
            hot=on and not re.search(r'\*[^\w]*$',word[1:] if word.startswith('*') else word)
            t=word.replace('*','');n=f.getlength(t)
            if cur and w+sp+n>width: out.append(cur);cur=[];w=0
            w+=n+(sp if cur else 0);cur.append((t,on))
        out.append(cur)
    return out
def height(text,size,width,bold=False,lead=1.36): return round(len(lines(text,font(size,bold),width))*size*lead)
def write(d,text,x,y,size,width,bold=False,color=WHITE,lead=1.36,center=False):
    f=font(size,bold)
    for ln in lines(text,f,width):
        s=' '.join(t for t,_ in ln);cx=x+(width-f.getlength(s))/2 if center else x
        for i,(t,on) in enumerate(ln):
            d.text((cx,y),t,font=f,fill=ORANGE if on else color);cx+=f.getlength(t)+f.getlength(' ')
        y+=round(size*lead)
    return y
def fit(text,sizes,width,maxh,bold):
    for s in sizes:
        if height(text,s,width,bold)<=maxh and all(font(s,bold).getlength(w.replace('*',''))<=width for w in text.split()): return s
    raise SystemExit(f'Text too long for the slide: {text}')
def base(w,h,logo_y):
    im=Image.new('RGB',(w,h),NAVY)
    sym=Image.open(f'{A}/tathyasar-symbol-round.png').convert('RGBA');s=round(h*.62);sym=sym.resize((s,s))
    r,g,b,a=sym.split();mask=r.point(lambda v:round(max(0,v-120)/135*14));mask.paste(0,mask=a.point(lambda v:255 if v<250 else 0))
    im.paste(WHITE,(w-round(s*.66),h-round(s*.93)),mask)
    lg=Image.open(f'{A}/tathyasar-logo-for-dark-background.png').convert('RGBA');lg=lg.resize((round(lg.width*104/lg.height),104))
    im.paste(lg,(76,logo_y),lg);return im
def pill(d,text,x,y,size=40):
    f=font(size,True);w=f.getlength(text);d.rounded_rectangle((x,y,x+w+52,y+size*1.55),16,fill=ORANGE);d.text((x+26,y+size*.02),text,font=f,fill=NAVY)
def hook(im,p,top,H,W):
    d=ImageDraw.Draw(im);pill(d,p['tag'],80,top)
    s=fit(p['hook'],(128,116,104,92,80),W,H-200,True);y=write(d,p['hook'],80,top+100,s,W,True,lead=1.27)
    if p.get('sub'): write(d,p['sub'],80,y+34,50,W,color=PALE)
def fact(im,p,i,top,H,W):
    s=p['facts'][i];d=ImageDraw.Draw(im);n=len(p['facts'])
    d.ellipse((80,top,180,top+100),fill=ORANGE);t=str(i+1);f=font(62,True);d.text((130,top+48),t,font=f,fill=NAVY,anchor='mm')
    d.text((204,top+52),s.get('topic',p['tag']),font=font(44),fill=PALE,anchor='lm')
    b=fit('*'+s['big']+'*',(170,150,130,112,96,84,74),W,300,True);y=write(d,'*'+s['big']+'*',80,top+128,b,W,True,lead=1.2)
    t=fit(s['text'],(78,72,66,60,54),W,H-(y-top)-60,False);write(d,s['text'],80,y+34,t,W)
def end(im,p,top,H,W):
    d=ImageDraw.Draw(im);pill(d,'अब आपकी बारी',80,top);q=p['end']
    s=fit(q['question'],(92,84,76,68),W,430,True);y=write(d,q['question'],80,top+100,s,W,True,lead=1.27)
    y=write(d,'जवाब कमेंट में लिखिए',80,y+36,54,W,color=PALE)
    d.rounded_rectangle((80,y+50,80+W,y+240),24,fill=PANEL);write(d,q.get('follow','ऐसे ही जांचे हुए तथ्यों के लिए\n*@tathyasar* को फॉलो कीजिए'),116,y+68,50,W-72)
def carousel(folder,p):
    if len(p['facts'])>8: raise SystemExit('At most 8 facts: Instagram allows 10 pictures')
    W,H=1080,1350;n=len(p['facts'])+2
    for f in os.listdir(folder):
        if re.fullmatch(r'\d+\.jpg',f): os.remove(f'{folder}/{f}')
    for k in range(n):
        im=base(W,H,72);d=ImageDraw.Draw(im)
        if k==0: hook(im,p,270,860,920)
        elif k==n-1: end(im,p,270,860,920)
        else: fact(im,p,k-1,300,880,920)
        foot='आगे देखिए  →' if k==0 else ('सेव कर लीजिए, रिवीजन में काम आएगा' if k==n-1 else 'स्रोत: '+p['facts'][k-1]['source'])
        foot=foot.replace('→','');d.text((80,1262),foot,font=font(36),fill=PALE,anchor='lm')
        for j in range(n): x=1000-(n-1-j)*24;d.ellipse((x-6,1256,x+6,1268),fill=ORANGE if j==k else (70,92,150))
        im.save(f'{folder}/{k+1}.jpg',quality=93)
    print('made',n,'pictures')
def video(folder,p,vd):
    import numpy as np,soundfile as sf
    W,H,FPS=1080,1920,30;n=len(p['facts'])+2;bg=base(W,H,190);B=np.asarray(bg).astype('int16');seg=[];aud=[];R=24000
    for k in range(n):
        im=bg.copy()
        if k==0: hook(im,p,440,900,880)
        elif k==n-1: end(im,p,440,900,880)
        else:
            fact(im,p,k-1,440,900,880);ImageDraw.Draw(im).text((80,1390),'स्रोत: '+p['facts'][k-1]['source'],font=font(34),fill=PALE)
        a,r=sf.read(f'{vd}/{k:03}.wav',dtype='float32');assert r==R
        a=np.concatenate([np.zeros(int(.12*R),'float32'),a,np.zeros(int((.28 if k<n-1 else 1.0)*R),'float32')])
        fr=round(len(a)/R*FPS);a=np.resize(np.concatenate([a,np.zeros(R,'float32')]),fr*R//FPS);aud.append(a);seg.append((np.asarray(im),fr))
    T=sum(f for _,f in seg);wav=f'{vd}/all.wav';sf.write(wav,np.concatenate(aud),R)
    if T/FPS>75: print('WARNING: longer than 75 seconds')
    ff=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',wav,'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-af','loudnorm=I=-15:TP=-1.5','-ar','48000','-c:v','libx264','-preset','veryfast','-crf','19','-g','60','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','128k','-movflags','+faststart',f'{folder}/reel.mp4'],stdin=subprocess.PIPE)
    done=0
    for k,(im,fr) in enumerate(seg):
        for i in range(fr):
            e=1-(1-min(1,(i+1)/11))**3
            if k==0: e=1                                   # first frame is the cover, keep it full
            if e<1:
                dy=round((1-e)*70);sh=np.vstack([im[dy:0:-1][:0],im]);fg=np.roll(sh,dy,0).astype('int16')
                fg[:420+dy]=B[:420+dy];x=(B+(fg-B)*e).astype('uint8');x[:420]=im[:420]
            else: x=im.copy()
            x[H-14:]=(34,58,117);x[H-14:,:round(W*(done+1)/T)]=ORANGE
            ff.stdin.write(x.tobytes());done+=1
    ff.stdin.close();assert ff.wait()==0;print('made reel.mp4,',round(T/FPS,1),'seconds')
def caption(p):
    src=sorted({f['source'] for f in p['facts']})
    c=[p['caption'].strip(),'\n'.join(f"{i}. {f.get('line') or (f['big']+': ' if p['kind']=='video' else '')+f['text']}".replace('*','') for i,f in enumerate(p['facts'],1)),'सवाल: '+p['end']['question'].replace('*','')+' जवाब कमेंट में लिखिए।','स्रोत: '+'; '.join(src)]
    if p['kind']=='video': c.append('इस वीडियो की आवाज AI से बनी है।')
    c.append(p.get('hashtags','#MPPSC #MPPSC2027 #CurrentAffairs #CurrentAffairsHindi #MPPSCPrelims'))
    s='\n\n'.join(c);assert len(s)<=2200,'Caption is over 2,200 characters';return s
if __name__=='__main__':
    folder=sys.argv[1].rstrip('/');p=json.load(open(f'{folder}/post.json',encoding='utf8'))
    for f in p['facts']:
        assert f.get('url','').startswith('https://') and f.get('source'),'Every fact needs a source and a link'
    carousel(folder,p) if p['kind']=='carousel' else video(folder,p,sys.argv[2])
    open(f'{folder}/caption.txt','w',encoding='utf8').write(caption(p)+'\n')
