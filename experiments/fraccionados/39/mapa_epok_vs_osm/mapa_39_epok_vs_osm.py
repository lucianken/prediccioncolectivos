import json, math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
R='C:/Users/LK/Documents/Dondeestaelbondi/'
ls={r['shapeId']:r for r in json.load(open(R+'proyectoconsola-39def/data/line_shapes/39.json',encoding='utf8'))['ramales']}
g=json.load(open(R+'arreglar OSM/fuentes_oficiales/39/GCBA_shape_epok_geojson_2026-11-26.json',encoding='utf8'))
ep={f['properties']['l_r_s']:np.array([[la,lo] for lo,la in f['geometry']['coordinates']]) for f in g['features']}
LAT0=-34.6222; K=math.cos(math.radians(LAT0)); M=111320.0
def xy(p): p=np.asarray(p); return np.c_[(p[:,1]*K*M),(p[:,0]*M)]
def proj(pt,line):
    best=(1e18,None)
    for a,b in zip(line[:-1],line[1:]):
        d=b-a; L2=d@d; t=0 if L2==0 else max(0,min(1,((pt-a)@d)/L2)); q=a+t*d; e=np.hypot(*(pt-q))
        if e<best[0]: best=(e,q)
    return best
def dens(line,step=10):
    out=[]
    for a,b in zip(line[:-1],line[1:]):
        n=max(1,int(np.hypot(*(b-a))//step)+1)
        out+= [a+(b-a)*k/n for k in range(n)]
    out.append(line[-1]); return np.array(out)
def inv(xyp): return np.c_[xyp[:,1]/M, xyp[:,0]/(K*M)]
cases=[('D','382202'),('E','382208'),('F','382210')]
C_OSM='#1f5fbf'; C_EP='#d9480f'
def tramo(m):
    ids=[s['id'] for s in m['stops']]; i=ids.index('n1493476757')
    st=m['stops'][i]; zt=m['stops'][-1]
    P=np.array(m['points']); X=xy(P)
    a=min(range(len(P)),key=lambda k:np.hypot(*(X[k]-xy([[st['lat'],st['lng']]])[0])))
    z=min(range(len(P)),key=lambda k:np.hypot(*(X[k]-xy([[zt['lat'],zt['lng']]])[0])))
    return P[min(a,z):max(a,z)+1]
fig=plt.figure(figsize=(16,11),facecolor='white')
gs=fig.add_gridspec(2,3,width_ratios=[1.5,1,1],height_ratios=[1,1],hspace=0.22,wspace=0.18)
axZ=fig.add_subplot(gs[:,0]); axC=fig.add_subplot(gs[0,1:]); axE=fig.add_subplot(gs[1,1]); axF=fig.add_subplot(gs[1,2])
CLAT,CLON=-34.6222,-58.3810; H=200/M
def box(ax,lat=CLAT,lon=CLON,h=H):
    ax.set_xlim(lon-h/K,lon+h/K); ax.set_ylim(lat-h,lat+h); ax.set_aspect(1/K); ax.grid(alpha=.25)
    ax.set_xlabel('lon'); ax.set_ylabel('lat'); ax.tick_params(labelsize=7)
def draw(ax,P,E,lw,ms,small=False):
    ax.plot(P[:,1],P[:,0],color=C_OSM,lw=lw,solid_capstyle='round',label='OSM (relación madre)',zorder=2)
    ax.plot(E[:,1],E[:,0],color=C_EP,lw=lw/3,label='Trazado oficial GCBA (epok)',zorder=3)
    ax.plot(E[:,1],E[:,0],'o',color=C_EP,ms=ms,mec='white',mew=.5,zorder=4)
res={}
for L,mid in cases:
    m=ls[mid]; P=tramo(m); E=ep[f'039{L}IDA']
    X=xy(P); EX=xy(E); D=dens(X,5)
    ds=[proj(p,EX) for p in D]; k=int(np.argmax([d[0] for d in ds]))
    res[L]=(P,E,D[k],ds[k][1],ds[k][0])
# zoom grande (D)
P,E,pm,pe,dm=res['D']; box(axZ); draw(axZ,P,E,6,6)
a,b=inv(np.array([pm,pe])); axZ.plot([a[1],b[1]],[a[0],b[0]],'k:',lw=1.8,zorder=5)
axZ.annotate(f'{dm:.1f} m'.replace('.',','),((a[1]+b[1])/2,(a[0]+b[0])/2),xytext=(25,18),textcoords='offset points',fontsize=12,weight='bold',arrowprops=dict(arrowstyle='-',color='k'),bbox=dict(fc='white',ec='k'))
st=[s for s in ls['382202']['stops'] if s['id']=='n1493476757'][0]
axZ.plot(st['lng'],st['lat'],'*',color='gold',mec='k',ms=18,zorder=6,label='Parada «Plaza Constitución» (n1493476757)')
axZ.set_title('Zoom: giro Av. San Juan → Metrobús 9 de Julio (39D ida, relación 382202; ventana ~400 × 400 m)',fontsize=10)
axZ.legend(loc='lower right',fontsize=8,framealpha=.95)
# contexto
box(axC); draw(axC,P,E,2.4,2.5)
la0,la1=P[:,0].min(),P[:,0].max(); lo0,lo1=P[:,1].min(),P[:,1].max()
axC.set_xlim(lo0-.002,lo1+.002); axC.set_ylim(la0-.002,la1+.002); axC.set_aspect(1/K)
axC.add_patch(Rectangle((CLON-H/K,CLAT-H),2*H/K,2*H,fill=False,ec='k',lw=1.6))
axC.annotate('zoom',(CLON+H/K,CLAT+H),xytext=(14,10),textcoords='offset points',fontsize=10,weight='bold')
axC.plot(st['lng'],st['lat'],'*',color='gold',mec='k',ms=12,zorder=6)
axC.set_title('Tramo usado de la ida 39D: Plaza Constitución → Lacroze',fontsize=10)
for ax,L in ((axE,'E'),(axF,'F')):
    P2,E2,pm2,pe2,dm2=res[L]; box(ax); draw(ax,P2,E2,4,4)
    a,b=inv(np.array([pm2,pe2])); ax.plot([a[1],b[1]],[a[0],b[0]],'k:',lw=1.5,zorder=5)
    ax.annotate(f'{dm2:.1f} m'.replace('.',','),((a[1]+b[1])/2,(a[0]+b[0])/2),xytext=(20,14),textcoords='offset points',fontsize=10,weight='bold',bbox=dict(fc='white',ec='k'))
    ax.set_title(f'39{L} ida (madre {dict(cases)[L]}), mismo zoom',fontsize=10)
h,l=axZ.get_legend_handles_labels()
fig.legend(h[:2],l[:2],loc='lower center',ncol=2,fontsize=11,frameon=True)
fig.suptitle('Línea 39, idas D/E/F: OSM contra trazado oficial en el giro San Juan → 9 de Julio',fontsize=15,weight='bold')
fig.subplots_adjust(top=.92,bottom=.08,left=.05,right=.98)
fig.savefig('mapa_39_epok_vs_osm.png',dpi=200,facecolor='white')
print({k:round(v[4],1) for k,v in res.items()})
