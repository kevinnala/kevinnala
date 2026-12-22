import json,subprocess,sys,os
S=os.path.dirname(os.path.abspath(__file__))
cal=dict(floor=97.2/150,ceil=24/150,cx=100/199,hc=1.4,D=5.7)
T=2.66
def run(name,**k):
    a=dict(cal=cal,out=f'{S}/uscita/{name}.png',res=[1000,753],spp=24); a.update(k)
    return subprocess.Popen([sys.executable,S+'/tenda.py',json.dumps(a)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
X=2.25
rail=[dict(kind='box',b=[-X-.03,X+.03,-.29,-.03,T,2.70],col=[.02,.02,.02])]
ps=[run('sheer',curtains=[dict(x0=-X,x1=0,waves=14,head='onda',y=-.09,top=T,bot=.015,amp=.068,bulge=.07,irr=.2,sheer=True,seed=3),dict(x0=0,x1=X,waves=14,head='onda',y=-.09,top=T,bot=.015,amp=.068,bulge=.07,irr=.2,sheer=True,seed=5)]),
 run('drape',curtains=[dict(x0=-X,x1=-X+1.05,waves=9.5,head='onda',y=-.22,top=T,bot=.015,amp=.078,bulge=.10,irr=.3,seed=7),dict(x0=X-1.05,x1=X,waves=9.5,head='onda',y=-.22,top=T,bot=.015,amp=.078,bulge=.10,irr=.3,seed=9)],rails=rail)]
for p in ps: print(p.communicate()[0][-400:])
