import sys, time
sys.path.insert(0, '/home/user/xolefray/phone-battery')
import overlay as O
from PIL import Image
base = Image.new('RGB', (1080, 1920), (90, 150, 240))
cases = {
 'lowbatt': lambda t: {'kind':'lowbatt','xy':(520,310),'t':t,'pct':20},
 'pill': lambda t: {'kind':'pill','xy':(520,300),'t':t,'text':'LOW POWER MODE','icon':'battery'},
 'slider(anim)': lambda t: {'kind':'slider','xy':(520,330),'t':t,'value':min(1,t/2),'shake':0.5},
 'slider(static)': lambda t: {'kind':'slider','xy':(520,330),'t':t+1,'value':0.05},
 'scope': lambda t: {'kind':'scope','xy':(540,900),'r':430,'t':t},
 'bezel(anim)': lambda t: {'kind':'bezel','t':t,'k':min(1,t/0.6)},
 'bezel(k=1)': lambda t: {'kind':'bezel','t':t,'k':1.0},
 'tint': lambda t: {'kind':'tint','color':(255,40,50),'alpha':0.25},
 'dim': lambda t: {'kind':'dim','k':O.dim_flicker(t,0.6)},
 'spinner': lambda t: {'kind':'spinner','xy':(520,1100),'t':t},
 'timelapse': lambda t: {'kind':'timelapse','xy':(720,330),'t':t,'hours':6,'k':min(1,t)},
 'comment': lambda t: {'kind':'comment','xy':(520,1470),'t':t,'text':'my battery: __%'},
 'bigpct': lambda t: {'kind':'bigpct','xy':(520,1150),'t':t,'pct':1},
 'eyes(6 pairs)': lambda t: {'kind':'eyes','t':t,'pairs':[(150+140*i,1000+20*i,64,i) for i in range(6)]},
 'arrow': lambda t: {'kind':'arrow','xy':(905,205),'t':t,'angle':315,'size':260},
 'endcard': lambda t: {'kind':'endcard','t':t,'lines':['COMMENT YOUR','*BATTERY %*'],'icons':'battery'},
}
for name, f in cases.items():
    img = base.copy(); t0 = time.perf_counter(); O.draw_overlays(img, [f(0.0)]); first = time.perf_counter() - t0
    ts = []
    for i in range(1, 61):
        img = base.copy(); t0 = time.perf_counter(); O.draw_overlays(img, [f(i / 30.0)]); ts.append(time.perf_counter() - t0)
    ts2 = ts[15:]
    print('%-16s first %.3f  frames1-60 mean %.4f max %.4f | after 0.5s mean %.4f max %.4f' % (name, first, sum(ts)/len(ts), max(ts), sum(ts2)/len(ts2), max(ts2)))
