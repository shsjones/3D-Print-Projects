"""Feasibility picture for probe B: colour border before and after the border cut (front view)."""
import sys
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
a=np.load(sys.argv[1]); b=np.load(sys.argv[2])
PAL=np.array([[0.90,0.10,0.29],[0.10,0.62,0.95],[0.98,0.80,0.10],[0.20,0.75,0.35]])
def view(V,F,c,ax,lim,title):
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    keep=n[:,1]<0
    F=F[keep]; c=c[keep]; n=n[keep]
    depth=V[F][:,:,1].mean(1); o=np.argsort(-depth)
    F=F[o]; c=c[o]; n=n[o]
    shade=0.55+0.45*np.abs(n[:,1])/np.linalg.norm(n,axis=1)
    P=V[F][:,:,[0,2]]
    ax.add_collection(PolyCollection(P,facecolors=PAL[c]*shade[:,None],edgecolors='face',linewidths=0.05))
    ax.set_xlim(lim[0],lim[1]); ax.set_ylim(lim[2],lim[3]); ax.set_aspect('equal'); ax.set_title(title,fontsize=10)
    ax.set_xlabel('mm')
Va=a['verts']*100.0
fig,axs=plt.subplots(2,2,figsize=(13,13),dpi=170)
full=(-34,34,0,100)
zoom=tuple(float(x) for x in sys.argv[4:8]) if len(sys.argv)>7 else (-14,6,52,72)
view(Va,a['tris'],a['label'],axs[0,0],full,'BEFORE: one colour per generator triangle (51,687 faces)')
view(b['verts'],b['tris'],b['cls'],axs[0,1],full,'AFTER: border cut into the mesh (67,531 faces, surface unchanged)')
view(Va,a['tris'],a['label'],axs[1,0],zoom,'BEFORE, 20 mm window')
view(b['verts'],b['tris'],b['cls'],axs[1,1],zoom,'AFTER, same 20 mm window')
fig.suptitle('Probe B on the Tripo tiger at 100 mm print height. Placeholder colours, not final colours.',fontsize=11)
fig.tight_layout()
fig.savefig(sys.argv[3])
