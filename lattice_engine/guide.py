# SPDX-License-Identifier: GPL-3.0-or-later
"""Guide-based stretching in an arbitrary metric space, independent of Blender."""
import numpy as np
from .geometry import ToolError


def ordered_chain(vertices, edges):
    p=np.asarray(vertices,dtype=float)
    if p.ndim!=2 or p.shape[1]!=3 or not np.isfinite(p).all():
        raise ToolError('Invalid guide vertices.')
    graph=[set() for _ in p]
    for a,b in edges:
        if a==b or not (0<=a<len(p) and 0<=b<len(p)):
            raise ToolError('Invalid guide edge.')
        graph[a].add(b); graph[b].add(a)
    ends=[i for i,g in enumerate(graph) if len(g)==1]
    if len(ends)!=2 or any(len(g) not in (1,2) for g in graph):
        raise ToolError('Guide must be one open, unbranched edge chain without isolated vertices.')
    order=[min(ends)]; seen=set(order)
    while True:
        nxt=graph[order[-1]]-seen
        if not nxt: break
        i=nxt.pop(); order.append(i); seen.add(i)
    if len(order)!=len(p): raise ToolError('Guide contains disconnected components.')
    return p[order]


def stretch(points, guide, method='EVEN', reverse=False):
    p=np.asarray(points,dtype=float); g=np.asarray(guide,dtype=float)
    if len(p)<2 or g.ndim!=2 or g.shape[1]!=3 or len(g)<2 or not np.isfinite(g).all():
        raise ToolError('Gstretch needs an open row and a finite guide with at least two points.')
    lengths=np.linalg.norm(np.diff(g,axis=0),axis=1)
    g=g[np.r_[True,lengths>1e-14]]
    if len(g)<2: raise ToolError('Guide has zero length.')
    if (np.linalg.norm(p[0]-g[-1])+np.linalg.norm(p[-1]-g[0]) <
            np.linalg.norm(p[0]-g[0])+np.linalg.norm(p[-1]-g[-1])) != bool(reverse):
        g=g[::-1]
    d=np.diff(g,axis=0); l=np.linalg.norm(d,axis=1); s=np.r_[0,np.cumsum(l)]
    if method=='PROJECT':
        # Closest point on the polyline. Enforce monotone arclength to avoid
        # reversing the topological order (may coincide at sharp folds).
        positions=[]
        for v in p:
            t=np.clip(np.einsum('ij,ij->i',v-g[:-1],d)/(l*l),0,1)
            q=g[:-1]+t[:,None]*d; i=np.argmin(np.sum((q-v)**2,axis=1))
            positions.append(s[i]+t[i]*l[i])
        t=np.maximum.accumulate(positions)
    elif method=='SPREAD':
        dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        if dist[-1]<=1e-14: raise ToolError('Selected row has zero length; use Spread evenly.')
        t=dist/dist[-1]*s[-1]
    elif method=='EVEN': t=np.linspace(0,s[-1],len(p))
    else: raise ToolError('Unknown Gstretch method.')
    return np.column_stack([np.interp(t,s,g[:,k]) for k in range(3)])
