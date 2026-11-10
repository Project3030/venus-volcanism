import numpy as np, math, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
d=np.load("/Users/kt/venus-volcanism/data/arecibo/scout_chips.npz"); R=6051.0
def rc(lat,lon,r0):
    dl=((lon-335+180)%360)-180
    return (9359753.174-R*1000*math.radians(lat))/1000-r0,(R*1000*math.radians(dl)*math.cos(math.radians(lat))+1e7)/1000-10800
yrs=[1988,2012,2015,2017,2020]
fig,ax=plt.subplots(2,5,figsize=(20,8.6))
for j,(band,name,lat,lon,mark) in enumerate([("sif","Sif Mons",21.75,351.55,(21.721,351.264)),("toci","Toci Tholus",29.5,355.3,None)]):
    r,c=map(int,rc(lat,lon,int(d[band+"_row0"])))
    for i,y in enumerate(yrs):
        a=d[f"{band}_{y}_ocp"]; ch=a[max(r-110,0):r+110,c-110:c+110]
        v=ch[ch>0]; db=10*np.log10(np.where(ch>0,ch,np.nan))
        print(band,y,"valid %.0f%%"%(100*(ch>0).mean()),"median SNR %.1f dB"%(np.nanmedian(db) if v.size else float('nan')),"whole-window valid %.0f%%"%(100*(a>0).mean()))
        if v.size: ax[j,i].imshow(db,cmap="gray",vmin=np.nanpercentile(db,2),vmax=np.nanpercentile(db,98),extent=[-110,110,-110,110])
        ax[j,i].set_title(f"{name}, Arecibo {y}",fontsize=12); ax[j,i].set_xlabel("km east of centre"); 
        if i==0: ax[j,i].set_ylabel("km north of centre")
        if mark:
            mr,mc=rc(mark[0],mark[1],int(d[band+"_row0"])); ax[j,i].add_patch(plt.Circle((mc-c,r-mr),12,fill=False,color="#d95f02",lw=1.5))
fig.suptitle("Arecibo Earth-based radar (OCP, 1 km pixels), 220 km boxes. Orange circle: published Sif change area (Sulcanese et al. 2024)",fontsize=13)
fig.tight_layout(); fig.savefig("/Users/kt/venus-volcanism/output/arecibo_scout.png",dpi=110)
