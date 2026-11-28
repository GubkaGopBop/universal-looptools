# SPDX-License-Identifier: GPL-3.0-or-later
"""Conservative cage diagnostics and native-style Outside interior update."""
import itertools
import numpy as np


def outside_updates(dims, coords, updates):
    """Only Outside: each internal point averages three boundary interpolants.
    No selection or hidden flags are modified; no RNA setting is toggled.
    """
    if not updates or min(dims)<3: return {}
    u,v,w=dims
    q=np.asarray(coords,dtype=np.float64).copy()
    for i,p in updates.items(): q[i]=np.asarray(p,dtype=np.float32)
    q=q.reshape(w,v,u,3)
    x=np.arange(1,u-1)[None,None,:,None]/(u-1)
    y=np.arange(1,v-1)[None,:,None,None]/(v-1)
    z=np.arange(1,w-1)[:,None,None,None]/(w-1)
    interior=((1-x)*q[1:-1,1:-1,:1]+x*q[1:-1,1:-1,-1:] +
              (1-y)*q[1:-1,:1,1:-1]+y*q[1:-1,-1:,1:-1] +
              (1-z)*q[:1,1:-1,1:-1]+z*q[-1:,1:-1,1:-1])/3
    result={}
    for iz,iy,ix in np.argwhere(np.any(interior.astype(np.float32)!=q[1:-1,1:-1,1:-1].astype(np.float32),axis=-1)):
        i=((int(iz)+1)*v+int(iy)+1)*u+int(ix)+1
        result[i]=tuple(map(float,interior[iz,iy,ix]))
    return result


def risky_cells(dims, coords, updates):
    """Count newly collapsed / orientation-reversed cells using corner tests.
    Not a global intersection test or a guarantee about spline deformation.
    2D only tests collapse (a normal reversal could be legitimate rotation).
    """
    if not updates: return 0
    before=np.asarray(coords,dtype=float)
    after=before.copy()
    for i,p in updates.items(): after[i]=np.asarray(p,dtype=np.float32)
    axes=[a for a,n in enumerate(dims) if n>1]
    if not axes: return 0
    u,v,w=dims; shape=(w,v,u); steps=(1,u,u*v)
    cell_shape=tuple(max(n-1,1) for n in shape)
    zz,yy,xx=np.indices(cell_shape)
    base=(zz*v*u+yy*u+xx).ravel()
    flags=np.zeros(len(base),dtype=bool)
    for bits in itertools.product((0,1),repeat=len(axes)):
        corner=base+sum(b*steps[a] for a,b in zip(axes,bits))
        def edges(q):
            return [ (q[corner+(1-2*b)*steps[a]]-q[corner])*(1-2*b) for a,b in zip(axes,bits)]
        old=edges(before); new=edges(after)
        # Shared old scale for both states, per edge; robust for anisotropic cages.
        scales=[np.linalg.norm(e,axis=1) for e in old]
        valid=np.logical_and.reduce([s>0 for s in scales])
        old=[e/np.where(s>0,s,1)[:,None] for e,s in zip(old,scales)]
        new=[e/np.where(s>0,s,1)[:,None] for e,s in zip(new,scales)]
        if len(axes)==3:
            a=np.einsum('ij,ij->i',np.cross(old[0],old[1]),old[2])
            b=np.einsum('ij,ij->i',np.cross(new[0],new[1]),new[2])
            flags |= valid & (np.abs(a)>1e-8) & ((np.sign(a)*b)<=np.abs(a)*1e-6)
        else:
            a=np.linalg.norm(np.cross(*old),axis=1) if len(axes)==2 else np.linalg.norm(old[0],axis=1)
            b=np.linalg.norm(np.cross(*new),axis=1) if len(axes)==2 else np.linalg.norm(new[0],axis=1)
            flags |= valid & (a>1e-8) & (b<=a*1e-6)
    return int(flags.sum())
