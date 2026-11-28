# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional bounded non-adjacent boundary-triangle intersection diagnostic.
Triangulated control cage only; not a spline or interior-volume proof.
"""
import itertools
import numpy as np


def triangles(dims):
    u,v,w=dims; step=(1,u,u*v); axes=[i for i,n in enumerate(dims) if n>1]
    if len(axes)<2: return np.empty((0,3),dtype=int)
    out=[]
    for a,b in itertools.combinations(axes,2):
        c=3-a-b
        for k in sorted({0,dims[c]-1}):
            for i in range(dims[a]-1):
                for j in range(dims[b]-1):
                    x=k*step[c]+i*step[a]+j*step[b]; y=x+step[a]; z=x+step[b]; t=y+step[b]
                    out.extend(((x,y,t),(x,t,z)))
    return np.asarray(out,dtype=int)


def overlap(a,b):
    # Separating-axis test including in-plane axes for coplanar triangles.
    a=np.asarray(a,dtype=float); b=np.asarray(b,dtype=float)
    origin=a[0].copy(); a=a-origin; b=b-origin
    scale=max(np.max(np.abs(a)),np.max(np.abs(b)))
    if scale==0: return False
    a/=scale; b/=scale
    ea=np.roll(a,-1,axis=0)-a; eb=np.roll(b,-1,axis=0)-b
    na=np.cross(ea[0],ea[1]); nb=np.cross(eb[0],eb[1]); tol=1e-9
    if np.linalg.norm(na)<1e-14 or np.linalg.norm(nb)<1e-14: return False
    axes=np.vstack((na,nb,np.cross(ea[:,None,:],eb[None,:,:]).reshape(-1,3),np.cross(na,ea),np.cross(nb,eb)))
    norms=np.linalg.norm(axes,axis=1); axes=axes[norms>1e-14]/norms[norms>1e-14,None]
    pa=a@axes.T; pb=b@axes.T
    return not bool(np.any((pa.max(axis=0)<pb.min(axis=0)-tol)|(pb.max(axis=0)<pa.min(axis=0)-tol)))


def new_intersections(dims, coords, updates, budget=150000):
    """Return (new contact count, complete). Skip triangles sharing a vertex.
    Limit candidate comparisons, including broadphase comparisons, for dense cages.
    """
    ids=triangles(dims)
    if not len(ids) or not updates: return 0,True
    before=np.asarray(coords,dtype=float); after=before.copy()
    for i,p in updates.items(): after[i]=np.asarray(p,dtype=np.float32)
    q=after[ids]; lo=q.min(axis=1); hi=q.max(axis=1)
    axis=int(np.argmax(np.ptp(after,axis=0))); order=np.argsort(lo[:,axis],kind='stable')
    changed=np.any(np.any(before[ids]!=q,axis=2),axis=1)
    count=0; checked=0
    for k,i in enumerate(order):
        for j in order[k+1:]:
            if lo[j,axis]>hi[i,axis]: break
            checked+=1
            if checked>budget: return count,False
            if not (changed[i] or changed[j]) or np.any(lo[i]>hi[j]) or np.any(lo[j]>hi[i]): continue
            if np.any(ids[i,:,None]==ids[j,None,:]): continue
            if overlap(q[i],q[j]) and not overlap(before[ids[i]],before[ids[j]]): count+=1
    return count,True
