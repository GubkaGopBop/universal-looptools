# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent numerical implementation; no Blender state is modified here."""
from collections import defaultdict
import numpy as np

AXES = {'U': 0, 'V': 1, 'W': 2}

class ToolError(ValueError):
    pass

class Grid:
    def __init__(self, dims, coords, selected, outside=False):
        self.dims = tuple(dims)
        self.xyz = np.asarray(coords, dtype=float)
        self.n = len(self.xyz)
        if len(self.dims)!=3 or min(self.dims)<1 or self.xyz.shape!=(int(np.prod(self.dims)),3):
            raise ToolError('Invalid lattice resolution or point count.')
        if not np.all(np.isfinite(self.xyz)):
            raise ToolError('Lattice contains invalid coordinates.')
        u, v, w = self.dims
        self.uvw = np.array([(i % u, (i // u) % v, i // (u*v)) for i in range(self.n)])
        self.steps = (1, u, u*v)
        self.visible = set(range(self.n))
        if outside:
            self.visible = {i for i, p in enumerate(self.uvw) if any(p[a] in (0, self.dims[a]-1) for a in range(3))}
        self.sel = set(selected) & self.visible

    def graph(self, ids):
        ids = set(ids)
        graph = {}
        for i in sorted(ids):
            p = self.uvw[i]
            graph[i] = [i+d*s for a,s in enumerate(self.steps) for d in (-1,1)
                        if 0 <= p[a]+d < self.dims[a] and i+d*s in ids]
        return graph

    def components(self):
        g = self.graph(self.sel)
        left = set(g)
        result = []
        for start in sorted(g):
            if start not in left:
                continue
            left.remove(start); stack = [start]; group = []
            while stack:
                i = stack.pop(); group.append(i)
                for j in g[i]:
                    if j in left:
                        left.remove(j); stack.append(j)
            result.append(sorted(group))
        return result

    def rows(self, axis, ids):
        a = AXES[axis]
        groups = defaultdict(list)
        for i in sorted(ids):
            p = self.uvw[i]
            groups[tuple(p[k] for k in range(3) if k != a)].append(i)
        return [sorted(row, key=lambda i: self.uvw[i,a]) for row in groups.values()]

    def paths(self, axis='AUTO'):
        if axis in AXES:
            result = []
            for row in self.rows(axis, self.sel):
                run = []
                for i in row:
                    if run and i-run[-1] != self.steps[AXES[axis]]:
                        result.append((run, False)); run = []
                    run.append(i)
                if run: result.append((run, False))
            return result
        g = self.graph(self.sel)
        result = []
        for group in self.components():
            if any(len(g[i]) > 2 for i in group):
                raise ToolError('Branched selection: choose U, V or W direction (F9).')
            ends = [i for i in group if len(g[i]) < 2]
            closed = not ends
            start = min(ends or group); path = [start]; seen = {start}
            while True:
                next_ids = [j for j in g[path[-1]] if j not in seen]
                if not next_ids: break
                j = min(next_ids); path.append(j); seen.add(j)
            result.append((path, closed))
        return result

    def groups(self, mode):
        if mode == 'ALL': return [sorted(self.sel)]
        if mode == 'AUTO': return self.components()
        a = AXES[mode]; groups = defaultdict(list)
        for i in sorted(self.sel): groups[int(self.uvw[i,a])].append(i)
        return list(groups.values())


def plane(points):
    center = points.mean(axis=0)
    q = points-center
    # Covariance eigensystem avoids a large dense SVD for large lattice selections.
    val, vec = np.linalg.eigh(q.T @ q)
    if val[-1] <= 0 or val[1] <= val[-1]*1e-12:
        raise ToolError('Need at least three non-collinear points.')
    return center, vec[:,0], vec[:,2], vec[:,1]


def circle(points, regular=True, radius=0., angle=0., fit='BEST', flatten=True, normal='BEST', order=None):
    if len(points)<3:
        raise ToolError('Circle needs at least 3 points in each section.')
    if normal=='BEST':
        try: c,n,x,y = plane(points)
        except ToolError:
            if not regular: raise ToolError('Collinear points: enable Regular or choose a wider contour.')
            c=points.mean(axis=0); q=points-c
            _,_,vh=np.linalg.svd(q,full_matrices=False)
            x=vh[0]; helper=np.eye(3)[np.argmin(np.abs(x))]; n=np.cross(x,helper); n/=np.linalg.norm(n)

    else:
        c=points.mean(axis=0)
        a='XYZ'.index(normal)
        n=np.eye(3)[a]; x=np.eye(3)[(a+1)%3]
    # Right-handed basis.
    y = np.cross(n,x)
    q = points-c; xy = np.column_stack((q@x,q@y))
    scale = np.max(np.linalg.norm(xy, axis=1))
    if scale <= 1e-14:
        if radius>0 and regular:
            theta=angle+np.arange(len(points))*2*np.pi/len(points)
            if order is not None:
                t=theta.copy(); theta[np.asarray(order)]=t
            result=c+radius*(np.cos(theta)[:,None]*x+np.sin(theta)[:,None]*y)
            if not flatten: result+=(q@n)[:,None]*n
            return result
        raise ToolError('Points coincide in the circle plane. Choose another axis or enable Custom Radius + Regular.')
    z = xy/scale
    # An explicit plane removes the ambiguity of a line's normal. A regular
    # circle can then be constructed using half the projected line's span.
    if np.linalg.matrix_rank(z, tol=1e-10)<2:
        if not regular:
            raise ToolError('Collinear points: choose a Circle axis and enable Regular, or select a perimeter.')
        _,_,vh=np.linalg.svd(z,full_matrices=False)
        direction=vh[0]; t=z@direction
        order=np.argsort(t,kind='stable')
        center=(t.min()+t.max())*.5*direction
        r=radius/scale if radius>0 else (t.max()-t.min())*.5
        phase=np.arctan2(-direction[1],-direction[0])+angle
        theta=np.empty(len(z)); theta[order]=phase+np.arange(len(z))*2*np.pi/len(z)
        target=(center+r*np.column_stack((np.cos(theta),np.sin(theta))))*scale
        result=c+target[:,0,None]*x+target[:,1,None]*y
        if not flatten: result+=(q@n)[:,None]*n
        return result
    if fit in ('INSIDE','OUTSIDE','MEAN'):
        # Centroid-based inscribed radius, no radial expansion in non-regular mode.
        center = np.zeros(2)
        radii=np.linalg.norm(z,axis=1); r={'INSIDE':np.min,'OUTSIDE':np.max,'MEAN':np.mean}[fit](radii)
    else:
        A = np.column_stack((2*z, np.ones(len(z))))
        sol, *_ = np.linalg.lstsq(A, (z*z).sum(axis=1), rcond=None)
        center = sol[:2]
        r = np.sqrt(max(0., sol[2]+center@center))
        # Refine algebraic fit using geometric radial residuals (Gauss-Newton).
        for _ in range(12):
            d = z-center; lens = np.linalg.norm(d,axis=1)
            safe = np.maximum(lens,1e-12)
            J = np.column_stack((-d/safe[:,None], -np.ones(len(z))))
            step, *_ = np.linalg.lstsq(J, -(lens-r), rcond=None)
            if not np.all(np.isfinite(step)) or np.linalg.norm(step)>10: break
            candidate = center+step[:2]; rr = r+step[2]
            if rr <= 0 or np.linalg.norm(np.linalg.norm(z-candidate,axis=1)-rr) > np.linalg.norm(lens-r)+1e-12: break
            center,r = candidate,rr
            if np.linalg.norm(step)<1e-10: break
    r = radius/scale if radius>0 else r
    if r <= 1e-10: raise ToolError('Circle radius is zero; choose a custom radius.')
    if np.linalg.norm(center)>20 or (radius<=0 and r>20):
        # A tiny arc / nearly straight contour has no stable unconstrained fit.
        center=np.zeros(2); r=radius/scale if radius>0 else np.mean(np.linalg.norm(z,axis=1))
    d = z-center
    center_points=np.linalg.norm(d,axis=1)<1e-10
    if np.any(center_points) and not (regular and order is not None):
        raise ToolError('Point at circle center: select a perimeter or enable Regular on a rectangular section.')
    theta = np.arctan2(d[:,1],d[:,0])
    if regular:
        if order is None: order = np.argsort(theta, kind='stable')
        else:
            order=np.asarray(order,dtype=int)
            contour=d[order]; nxt=np.roll(contour,-1,axis=0)
            if np.sum(contour[:,0]*nxt[:,1]-contour[:,1]*nxt[:,0])<0: order=order[::-1]
        offsets = np.arange(len(z))*2*np.pi/len(z)
        delta = theta[order]-offsets
        phase = np.angle(np.exp(1j*delta).sum()) if abs(np.exp(1j*delta).sum())>1e-10 else theta[order[0]]
        theta[order] = phase+offsets
    theta += angle
    target = (center + r*np.column_stack((np.cos(theta),np.sin(theta))))*scale
    result = c+target[:,0,None]*x+target[:,1,None]*y
    if not flatten: result += (q@n)[:,None]*n
    return result


def spline(t, p, q, cubic=True):
    """Natural cubic spline, tridiagonal solve; t strictly increasing."""
    t=np.asarray(t,float); p=np.asarray(p,float); q=np.asarray(q,float)
    h=np.diff(t); n=len(t)
    if n < 2 or np.any(h<=0): raise ToolError('Interpolation needs distinct anchors.')
    m=np.zeros_like(p)
    if cubic and n>2:
        diag=2*(h[:-1]+h[1:]); off=h[1:-1].copy()
        rhs=6*(np.diff(p,axis=0)[1:]/h[1:,None]-np.diff(p,axis=0)[:-1]/h[:-1,None])
        for k in range(1,len(diag)):
            f=off[k-1]/diag[k-1]; diag[k]-=f*off[k-1]; rhs[k]-=f*rhs[k-1]
        m[-2]=rhs[-1]/diag[-1]
        for k in range(len(diag)-2,-1,-1): m[k+1]=(rhs[k]-off[k]*m[k+2])/diag[k]
    k=np.clip(np.searchsorted(t,q,side='right')-1,0,n-2)
    hh=h[k]; a=(t[k+1]-q)/hh; b=(q-t[k])/hh
    return a[:,None]*p[k]+b[:,None]*p[k+1]+((a**3-a)[:,None]*m[k]+(b**3-b)[:,None]*m[k+1])*hh[:,None]**2/6


def space(points, closed):
    p = np.vstack((points,points[0])) if closed else points
    d=np.linalg.norm(np.diff(p,axis=0),axis=1)
    t=np.r_[0.,np.cumsum(d)]
    if t[-1]<=0: raise ToolError('All points coincide.')
    keep=np.r_[True,np.diff(t)>0]
    q=np.linspace(0,t[-1],len(points),endpoint=not closed)
    return np.column_stack([np.interp(q,t[keep],p[keep,k]) for k in range(3)])


def section_mode(g, mode, normal):
    if mode!='AUTO': return mode
    if normal in ('X','Y','Z'): return 'UVW'['XYZ'.index(normal)]
    # Detect a planar section from topology. A full volume defaults to W/Z.
    spread=np.ptp(g.uvw[sorted(g.sel)],axis=0)
    flat=np.flatnonzero(spread==0)
    if len(flat)==1: return 'UVW'[flat[0]]
    if len(flat)==0:
        # Compare populated slices: favor axes with perimeter-like selections.
        # A tie is intentionally resolved in W, V, U order.
        def score(a):
            groups=g.groups(a); good=0; total=0
            for ids in groups:
                if len(ids)<3: continue
                if np.count_nonzero(np.ptp(g.uvw[ids],axis=0))==2:
                    good+=len(ids); total+=1
            return good, total if good==0 else 0, 'UVW'.index(a)
        return max('UVW',key=score)
    return 'AUTO'


def rectangle(g, ids):
    uv=g.uvw[ids]; lo=uv.min(axis=0); hi=uv.max(axis=0)
    axes=np.flatnonzero(hi>lo)
    if len(axes)!=2: return None
    a,b=axes; m,n=(hi-lo)[axes]+1
    lookup={(int(g.uvw[i,a]-lo[a]),int(g.uvw[i,b]-lo[b])):i for i in ids}
    edge=[(x,0) for x in range(m)]+[(m-1,y) for y in range(1,n)]+[(x,n-1) for x in range(m-2,-1,-1)]+[(0,y) for y in range(n-2,0,-1)]
    if not all(k in lookup for k in edge): return None
    return lookup,edge,m,n


def fill_rectangle(g, rect, targets, flatten=False, normal=None):
    # Transfinite interpolation of boundary displacement. Selected interior
    # points follow the surrounding cage; unselected points are never written.
    lookup,edge,m,n=rect
    def d(x,y):
        i=lookup[x,y]; return targets[i]-g.xyz[i]
    c00,c10,c01,c11=d(0,0),d(m-1,0),d(0,n-1),d(m-1,n-1)
    edge_set=set(edge)
    for (x,y),i in lookup.items():
        if (x,y) in edge_set: continue
        u=x/(m-1); v=y/(n-1)
        corners=(1-u)*(1-v)*c00+u*(1-v)*c10+(1-u)*v*c01+u*v*c11
        delta=(1-v)*d(x,0)+v*d(x,n-1)+(1-u)*d(0,y)+u*d(m-1,y)-corners
        targets[i]=g.xyz[i]+delta
        if flatten and normal is not None:
            origin,norm=normal; targets[i]-=((targets[i]-origin)@norm)*norm


def row_paths(g, axis):
    if axis!='AUTO': return g.paths(axis)
    try: return g.paths('AUTO')
    except ToolError:
        candidates=[]
        for a in AXES:
            paths=[(ids,c) for ids,c in g.paths(a) if len(ids)>=3]
            candidates.append((sum(len(ids) for ids,c in paths),a,paths))
        candidates.sort(reverse=True,key=lambda x:x[0])
        if not candidates[0][0]: raise ToolError('No rows with 3 points. Select a longer row or use a section tool.')
        if candidates[0][0]==candidates[1][0]: raise ToolError('Several equally valid row directions. Choose U, V, W or All axes.')
        return candidates[0][2]


def periodic_curve(p,stride,cubic):
    n=len(p); knots=list(range(0,n,stride))
    if len(knots)<3:
        knots=list(range(0,n,max(1,n//3)))
        if len(knots)==n and n>3: knots=[0,n//3,2*n//3]
    if len(knots)==n: return p.copy()
    t=np.array(knots+[n],float); v=p[knots]; v=np.vstack((v,v[0]))
    if not cubic: return spline(t,v,np.arange(n),False)
    # Periodic cubic Hermite with tangents based on adjacent anchor intervals.
    out=p.copy(); k=len(knots)
    for j in range(k):
        before=(j-1)%k; after=(j+1)%k; after2=(j+2)%k
        prev=(knots[j]-knots[before])%n; h=(knots[after]-knots[j])%n; nxt=(knots[after2]-knots[after])%n
        m0=(v[after]-v[before])/(prev+h); m1=(v[after2]-v[j])/(h+nxt)
        for step in range(h):
            u=step/h; out[(knots[j]+step)%n]=(2*u**3-3*u*u+1)*v[j]+(u**3-2*u*u+u)*h*m0+(-2*u**3+3*u*u)*v[after]+(u**3-u*u)*h*m1
    return out


def compute(grid, tool, **opt):
    g=grid; xyz=g.xyz; result={}; warnings=[]
    if not g.sel: raise ToolError('Select lattice control points first.')
    axis=opt.get('axis','AUTO'); cubic=opt.get('interpolation','CUBIC')=='CUBIC'
    if tool in ('FLATTEN','CIRCLE'):
        normal=opt.get('plane','AUTO' if tool=='CIRCLE' else 'BEST')
        mode=opt.get('group','AUTO')
        if tool=='CIRCLE': mode=section_mode(g,mode,normal)
        for ids in g.groups(mode):
            try:
                if tool=='FLATTEN':
                    if len(ids)<2: raise ToolError('Flatten needs at least 2 points for an explicit axis.')
                    p=xyz[ids]; c=p.mean(axis=0)
                    if normal=='BEST':
                        try: c,n,_,_=plane(p)
                        except ToolError: n=None
                    else: n=np.eye(3)['XYZ'.index(normal)]
                    target=p.copy() if n is None else p-((p-c)@n)[:,None]*n
                    result.update(zip(ids,target)); continue
                rect=rectangle(g,ids) if opt.get('perimeter_only',True) else None
                if rect:
                    lookup,edge,_,_=rect; ring=[lookup[k] for k in edge]
                else:
                    if opt.get('perimeter_only',True) and opt.get('strict_perimeter',True):
                        # A branched planar patch without a complete rectangular
                        # rim is not an unambiguous contour. Do not silently
                        # pull the selected interior onto the circle.
                        if np.count_nonzero(np.ptp(g.uvw[ids],axis=0))==2 and any(len(v)>2 for v in g.graph(ids).values()):
                            raise ToolError('Incomplete or branched perimeter: select a complete border, or disable Strict perimeter to fit all selected points.')
                    ring=ids
                if len(ring)<3: raise ToolError('Circle needs 3+ points per section. Increase lattice resolution or select a wider section.')
                p=xyz[ring]
                axis_normal=normal
                if normal=='AUTO': axis_normal='XYZ'['UVW'.index(mode)] if mode in AXES else 'BEST'
                # Explicit Best Fit still groups sections but fits each plane independently.
                target=circle(p,opt.get('regular',True),opt.get('radius',0.),opt.get('angle',0.),opt.get('fit','BEST'),opt.get('flatten',True),axis_normal,np.arange(len(ring)) if rect else None)
                local=dict(zip(ring,target))
                if rect and opt.get('interior','FOLLOW')=='FOLLOW':
                    norm=None
                    if opt.get('flatten',True):
                        if axis_normal in ('X','Y','Z'): norm=(target.mean(axis=0),np.eye(3)['XYZ'.index(axis_normal)])
                        else:
                            try: c,n,_,_=plane(target); norm=(c,n)
                            except ToolError: pass
                    fill_rectangle(g,rect,local,opt.get('flatten',True),norm)
                result.update(local)
            except ToolError as e: warnings.append(str(e))
    elif tool in ('BRIDGE','LOFT') or (tool=='CURVE' and opt.get('anchors',False)):
        def candidate(a):
            rows=[]; step=g.steps[AXES[a]]
            for row in g.rows(a,g.sel):
                if len(row)<2: continue
                # Bridge can interpolate every consecutive pair, even with 3+ anchors.
                if tool=='BRIDGE' and opt.get('bridge_pairs','ALL')=='TWO' and len(row)!=2: continue
                for left,right in zip(row,row[1:]):
                    if right-left<=step: continue
                    missing=list(range(left+step,right,step))
                    if any(i not in g.visible for i in missing): continue
                    # Cubic anchors must not span hidden intervals. Split visible runs.
                    if tool=='BRIDGE' or not cubic: anchors=[left,right]
                    else:
                        j=row.index(left); k=j+1
                        while j>0 and all(i in g.visible for i in range(row[j-1],row[j]+1,step)): j-=1
                        while k<len(row)-1 and all(i in g.visible for i in range(row[k],row[k+1]+1,step)): k+=1
                        anchors=row[j:k+1]
                    rows.append((anchors,missing))
            return rows
        if axis=='AUTO':
            valid=[(a,r) for a in AXES if (r:=candidate(a))]
            if not valid: raise ToolError('Select separated anchor points on the same row, leaving unselected points between them.')
            if len(valid)>1: raise ToolError('Several gap directions found. Choose U, V or W to avoid modifying the wrong rows.')
            axis,rows=valid[0]
        else: rows=candidate(axis)
        a=AXES[axis]
        for anchors,missing in rows:
            result.update(zip(missing,spline(g.uvw[anchors,a],xyz[anchors],g.uvw[missing,a],cubic and tool!='BRIDGE')))
    elif tool=='RELAX' and (axis=='ALL' or (axis=='AUTO' and any(len(v)>2 for v in g.graph(g.sel).values()))):
        neighbors={}
        for i in sorted(g.sel):
            p=g.uvw[i]; pairs=[]
            for a,s in enumerate(g.steps):
                if p[a]>0 and p[a]<g.dims[a]-1 and i-s in g.sel and i+s in g.sel: pairs.extend((i-s,i+s))
            if pairs: neighbors[i]=pairs
        cur=xyz.copy(); strength=opt.get('strength',0.5)
        for _ in range(opt.get('iterations',3)):
            nxt=cur.copy()
            for i,near in neighbors.items(): nxt[i]=(1-strength)*cur[i]+strength*cur[near].mean(axis=0)
            cur=nxt
        result={i:cur[i] for i in neighbors}
    else:
        paths=[(ids,c) for a in AXES for ids,c in g.paths(a)] if axis=='ALL' else row_paths(g,axis)
        contributions=defaultdict(list)
        for ids,closed in paths:
            if len(ids)<3: continue
            p=xyz[ids]; n=len(ids)
            try:
                if tool=='SPACE': target=space(p,closed)
                elif tool=='STRAIGHTEN':
                    if closed: raise ToolError('Straighten needs an open row. Choose U/V/W for a closed perimeter.')
                    delta=p[-1]-p[0]; dd=delta@delta
                    if dd<=1e-28: raise ToolError('Coincident endpoints: move an endpoint or use Relax.')
                    t=np.linspace(0,1,n) if opt.get('regular',True) else np.maximum.accumulate(np.clip((p-p[0])@delta/dd,0,1))
                    target=p[0]+t[:,None]*delta
                elif tool=='RELAX':
                    target=p.copy(); strength=opt.get('strength',0.5)
                    for _ in range(opt.get('iterations',3)):
                        if closed: target=(1-strength)*target+strength*(np.roll(target,1,axis=0)+np.roll(target,-1,axis=0))/2
                        else:
                            nxt=target.copy(); nxt[1:-1]=(1-strength)*target[1:-1]+strength*(target[:-2]+target[2:])/2
                            target=nxt
                elif tool=='CURVE':
                    stride=opt.get('stride',2)
                    if closed: target=periodic_curve(p,stride,cubic)
                    else:
                        knots=list(range(0,n,stride))
                        if knots[-1]!=n-1: knots.append(n-1)
                        target=spline(knots,p[knots],np.arange(n),cubic)
                else: raise ToolError('Unknown tool.')
                for i,t in zip(ids,target):
                    if axis!='ALL' or not np.array_equal(t,xyz[i]): contributions[i].append(t)
            except ToolError as e: warnings.append(str(e))
        result={i:np.mean(v,axis=0) for i,v in contributions.items()}
    if not result:
        raise ToolError(warnings[0] if warnings else 'No suitable rows or gaps. Select 3+ adjacent points for rows, or separated anchors for Bridge/Loft.')
    return result,warnings
