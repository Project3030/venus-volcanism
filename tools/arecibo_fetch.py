import subprocess, numpy as np, urllib.request, math, sys
R=6051.0; B="https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/data/"
SRP={1988:(1.36,334.24),2012:(-2.74,330.28),2015:(8.16,329.75),2017:(-9.45,343.26),2020:(-2.69,335.32)}
sites={"sif":(21.7788,351.8484),"ctrl_sif":(21.7788,347.75),"toci":(29.5043,355.3007),"ctrl_toci":(29.5043,351.0),"niobe":(21.25,91.49),"kunapipi":(-34.18,86.38),"sif_published":(21.721,351.264)}
def inc(lat,lon,s):
    a,b=map(math.radians,(lat,s[0])); d=math.radians(lon-s[1])
    return math.degrees(math.acos(math.sin(a)*math.sin(b)+math.cos(a)*math.cos(b)*math.cos(d)))
print("incidence angle (deg) by year; map keeps 15-76")
for n,(la,lo) in sites.items(): print(f"{n:14s}", " ".join(f"{y}:{inc(la,lo,SRP[y]):5.1f}" for y in SRP))
def rc(lat,lon):
    dl=((lon-335+180)%360)-180
    return (9359753.174-R*1000*math.radians(lat))/1000, (R*1000*math.radians(dl)*math.cos(math.radians(lat))+1e7)/1000
out={}
for band,(lat0,lat1) in {"sif":(23.2,20.3),"toci":(31.0,28.0)}.items():
    r0=int(rc(lat0,335)[0]); r1=int(rc(lat1,335)[0])
    for y in SRP:
        for pol in ("ocp","scp"):
            if pol=="scp" and band!="sif": continue
            raw=subprocess.run(["curl","-s","-f","-A","venus-citizen-science-script","-r",f"{r0*80000}-{r1*80000-1}",B+f"venus_{y}_north_{pol}.img"],capture_output=True,check=True).stdout
            a=np.frombuffer(raw,"<f4").reshape(r1-r0,20000)
            out[f"{band}_{y}_{pol}"]=a[:,10800:13400].copy(); print(band,y,pol,a.shape,flush=True)
    out[f"{band}_row0"]=r0
out["col0"]=10800
np.savez_compressed("/Users/kt/venus-volcanism/data/arecibo/scout_chips.npz",**out)
