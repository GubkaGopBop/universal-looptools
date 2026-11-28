# SPDX-License-Identifier: GPL-3.0-or-later
"""Scale-aware numerical adapter. All inputs and outputs are local coordinates.
The matrix is the full evaluated object-to-world linear transform, not obj.scale.
"""
import numpy as np
from . import geometry as geo
from . import safety as safe
from . import guide as guides
from . import intersections as deep

SPACES = ('SCALED','LOCAL','WORLD')


def basis(matrix, space, normal=None):
    if space == 'LOCAL': return np.eye(3)
    if space not in SPACES: raise geo.ToolError('Unknown coordinate space.')
    m=np.asarray(matrix,dtype=float)
    if m.shape!=(3,3) or not np.isfinite(m).all():
        raise geo.ToolError('Invalid object transform. Check the Lattice and its parents.')
    size=np.max(np.abs(m))
    if size==0: raise geo.ToolError('Zero object scale. Restore nonzero scale or use Local space.')
    a=m/size
    u,s,vt=np.linalg.svd(a)
    if s[-1]<=s[0]*1e-8:
        raise geo.ToolError('Zero or nearly singular object/parent scale. Restore a usable scale or choose Local space.')
    if space=='WORLD': return m
    q=u@vt # Orthogonal polar factor; includes mirror handedness.
    if normal in ('X','Y','Z'):
        # Under inherited shear, use the actual plane of the two remaining
        # object axes rather than the polar rotation's perpendicular plane.
        k='XYZ'.index(normal); i=(k+1)%3; j=(k+2)%3
        x=a[:,i]/np.linalg.norm(a[:,i]); n=np.cross(a[:,i],a[:,j]); n/=np.linalg.norm(n)
        if n@a[:,k]<0: n=-n
        y=np.cross(n,x)
        if y@a[:,j]<0: y=-y
        q=np.empty((3,3)); q[:,k]=n; q[:,i]=x; q[:,j]=y
    return q.T@m


def calculate(dims, coords, selected, outside, tool, matrix, space='SCALED', influence=100., locks=(False,False,False), protection='WARN', strict_groups=False, **opts):
    local=geo.Grid(dims,coords,selected,outside)
    if not local.sel: raise geo.ToolError('Select lattice control points first.')
    normal=None
    if tool in ('CIRCLE','FLATTEN'):
        normal=opts.get('plane','AUTO' if tool=='CIRCLE' else 'BEST')
        if normal=='AUTO' and tool=='CIRCLE':
            mode=geo.section_mode(local,opts.get('group','AUTO'),normal)
            if mode in geo.AXES: normal='XYZ'[geo.AXES[mode]]
    m=basis(matrix,space,normal)
    factor=float(influence)/100.
    if not np.isfinite(factor) or not 0<=factor<=1: raise geo.ToolError('Invalid influence.')
    locks=np.asarray(locks,dtype=bool)
    if locks.shape!=(3,): raise geo.ToolError('Expected three axis locks.')
    if factor==0 or locks.all(): return {},[]
    radius=opts.get('radius',0.) if tool=='CIRCLE' else 0.
    if not np.isfinite(radius) or radius<0: raise geo.ToolError('Invalid radius.')
    # Fit independent sections around their own origins. A huge separation
    # between sections must not erase a small radius or a small displacement.
    import copy
    jobs=[]
    if tool in ('CIRCLE','FLATTEN'):
        mode=opts.get('group','AUTO')
        if tool=='CIRCLE': mode=geo.section_mode(local,mode,opts.get('plane','AUTO'))
        for ids in local.groups(mode):
            args=dict(opts,group='ALL')
            if tool=='CIRCLE' and args.get('plane','AUTO')=='AUTO':
                args['plane']='XYZ'[geo.AXES[mode]] if mode in geo.AXES else 'BEST'
            jobs.append((ids,args,ids))
    elif tool in ('BRIDGE','LOFT') or (tool=='CURVE' and opts.get('anchors',False)):
        axis=opts.get('axis','AUTO')
        def gap_rows(a):
            step=local.steps[geo.AXES[a]]
            return [row for row in local.rows(a,local.sel)
                    if (not (tool=='BRIDGE' and opts.get('bridge_pairs','ALL')=='TWO') or len(row)==2)
                    and any(r-l>step and all(i in local.visible for i in range(l+step,r,step)) for l,r in zip(row,row[1:]))]
        if axis=='AUTO':
            valid=[(a,r) for a in geo.AXES if (r:=gap_rows(a))]
            if len(valid)>1: raise geo.ToolError('Several gap directions found. Choose U, V or W to avoid modifying the wrong rows.')
            if not valid: raise geo.ToolError('Select separated anchor points on the same row, leaving unselected points between them.')
            axis,rows=valid[0]
        else: rows=gap_rows(axis)
        for row in rows:
            jobs.append((row,dict(opts,axis=axis),list(range(row[0],row[-1]+1,local.steps[geo.AXES[axis]]))))
    elif tool in ('SPACE','STRAIGHTEN','RELAX','CURVE') and opts.get('axis','AUTO')!='ALL' and not (
            tool=='RELAX' and opts.get('axis','AUTO')=='AUTO' and any(len(v)>2 for v in local.graph(local.sel).values())):
        for ids,closed in geo.row_paths(local,opts.get('axis','AUTO')):
            if len(ids)>=3: jobs.append((ids,dict(opts),ids))
    elif tool=='GSTRETCH':
        paths=[(ids,closed) for ids,closed in geo.row_paths(local,opts.get('axis','AUTO')) if len(ids)>=2]
        if len(paths)!=1 or paths[0][1] or set(paths[0][0])!=local.sel:
            raise geo.ToolError('Gstretch: select exactly one open, contiguous row.')
        ids=paths[0][0]; jobs.append((ids,dict(opts),ids))
    else:
        jobs.append((sorted(local.sel),dict(opts),None))
    updates={}; warnings=[]; successful=0
    # Scratch space reused between independent sections; compute only reads
    # selected coordinates for Circle/Flatten.
    scratch=np.zeros_like(local.xyz)
    for ids,args,scope in jobs:
        isolated=scope is not None
        grid=copy.copy(local)
        grid.sel=set(ids)
        origin=local.xyz[ids[0]]
        if isolated:
            xyz=(local.xyz[scope]-origin)@m.T
        else:
            xyz=(local.xyz-origin)@m.T
        measure=np.max(np.abs((local.xyz[ids]-origin)@m.T if isolated else xyz[ids]))
        if tool=='GSTRETCH':
            guide=np.asarray(args.get('guide',[]),dtype=float)
            if guide.ndim!=2 or guide.shape[1]!=3 or len(guide)<2 or not np.isfinite(guide).all(): raise geo.ToolError('Invalid guide coordinates.')
            guide=(guide-origin)@m.T
            if not np.isfinite(guide).all(): raise geo.ToolError('Invalid guide coordinate magnitude.')
            measure=max(measure,np.max(np.abs(guide)))
        if not np.isfinite(measure): raise geo.ToolError('Invalid coordinate magnitude.')
        if measure==0: measure=radius if radius>0 else 1.
        if tool=='CIRCLE': args['radius']=radius/measure
        if isolated:
            scratch[scope]=xyz/measure; grid.xyz=scratch
        else: grid.xyz=xyz/measure
        try:
            if tool=='GSTRETCH':
                targets=dict(zip(ids,guides.stretch(grid.xyz[ids],guide/measure,args.get('method','EVEN'),args.get('reverse',False)))); notes=[]
            else: targets,notes=geo.compute(grid,tool,**args)
        except geo.ToolError as e:
            if not isolated: raise
            warnings.append(str(e)); continue
        successful+=1; warnings.extend(notes)
        indices=list(targets)
        delta=(np.asarray([targets[i] for i in indices])-grid.xyz[indices])*factor
        delta[:,locks]=0
        delta[np.abs(delta)<=np.finfo(float).eps*32]=0
        displacements=np.linalg.solve(m,(delta*measure).T).T
        # At full influence the target is known directly. Recover coordinates
        # that would be lost when subtracting a huge old gap displacement.
        direct=None
        if factor==1 and not locks.any():
            direct=origin+np.linalg.solve(m,(np.asarray([targets[i] for i in indices])*measure).T).T
        for k,(i,displacement) in enumerate(zip(indices,displacements)):
            orig=local.xyz[i]; new=orig+displacement
            if direct is not None:
                recover=(np.abs(new)<np.abs(orig)*1e-8)&(np.abs(displacement)>0)
                new=np.where(recover,direct[k],new)
            if not np.all(np.isfinite(new)) or np.any(np.abs(new)>np.finfo(np.float32).max):
                raise geo.ToolError('Invalid coordinates; no changes made. Check scale and radius.')
            if np.any(np.asarray(new,dtype=np.float32)!=np.asarray(orig,dtype=np.float32)):
                updates[i]=tuple(map(float,new))
    if not successful: raise geo.ToolError(warnings[0] if warnings else 'No suitable rows or gaps. Select 3+ adjacent points for rows, or separated anchors for Bridge/Loft.')
    if strict_groups and warnings: raise geo.ToolError('No changes: '+warnings[0])
    if outside: updates.update(safe.outside_updates(dims,local.xyz,updates))
    if protection not in ('OFF','WARN','BLOCK','WARN_DEEP','BLOCK_DEEP'): raise geo.ToolError('Invalid cage protection mode.')
    if updates and protection!='OFF':
        risk=safe.risky_cells(dims,local.xyz,updates)
        if risk:
            msg=f'Potential collapse or inversion in {risk} cage cell(s). Reduce Influence or inspect the result.'
            if protection in ('BLOCK','BLOCK_DEEP'): raise geo.ToolError(msg)
            warnings.append(msg)
    if updates and protection in ('WARN_DEEP','BLOCK_DEEP'):
        count,complete=deep.new_intersections(dims,local.xyz,updates)
        if count or not complete:
            msg=f'Boundary check: {count} new non-adjacent triangle contact(s).'
            if not complete: msg+=' Candidate limit reached; check incomplete.'
            if protection=='BLOCK_DEEP': raise geo.ToolError(msg)
            warnings.append(msg)
    return updates,warnings
