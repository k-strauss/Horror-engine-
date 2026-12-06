"""Grille de navigation XZ et recherche A*."""
from __future__ import annotations
import heapq, math
from engine.math import Vector3

class NavigationGrid:
    """Grille régulière XZ. Les cellules bloquées représentent les obstacles."""
    def __init__(self, origin=Vector3.ZERO, width=64, depth=64, cell_size=1.0, blocked_cells=()):
        if not isinstance(origin,Vector3): raise TypeError("origin doit être un Vector3.")
        if isinstance(width,bool) or isinstance(depth,bool) or not isinstance(width,int) or not isinstance(depth,int) or not 1<=width<=512 or not 1<=depth<=512: raise ValueError("Dimensions de grille invalides (1 à 512).")
        cell_size=float(cell_size)
        if not math.isfinite(cell_size) or not .1<=cell_size<=20: raise ValueError("cell_size doit être entre 0,1 et 20.")
        self.origin,self.width,self.depth,self.cell_size=origin,width,depth,cell_size
        self.blocked=set()
        for x,z in blocked_cells: self.set_blocked(x,z)
    def set_blocked(self,x,z,blocked=True):
        if isinstance(x,bool) or isinstance(z,bool) or not isinstance(x,int) or not isinstance(z,int) or not self.contains((x,z)): raise ValueError("Cellule hors de la grille.")
        if blocked: self.blocked.add((x,z))
        else: self.blocked.discard((x,z))
    def contains(self,c): return 0<=c[0]<self.width and 0<=c[1]<self.depth
    def world_to_cell(self,p): return (math.floor((p.x-self.origin.x)/self.cell_size),math.floor((p.z-self.origin.z)/self.cell_size))
    def cell_to_world(self,c,y=0): return Vector3(self.origin.x+(c[0]+.5)*self.cell_size,y,self.origin.z+(c[1]+.5)*self.cell_size)
    def find_path(self,start,goal):
        src,dst=self.world_to_cell(start),self.world_to_cell(goal)
        if not self.contains(src) or not self.contains(dst) or dst in self.blocked: return []
        if src==dst: return []
        h=lambda a:abs(a[0]-dst[0])+abs(a[1]-dst[1])
        queue=[(h(src),0,src)]; came={}; costs={src:0}
        while queue:
            _,cost,cur=heapq.heappop(queue)
            if cost!=costs.get(cur): continue
            if cur==dst:
                cells=[]
                while cur!=src: cells.append(cur); cur=came[cur]
                return [self.cell_to_world(c,goal.y) for c in reversed(cells)]
            for dx,dz in ((1,0),(-1,0),(0,1),(0,-1)):
                nxt=(cur[0]+dx,cur[1]+dz)
                if not self.contains(nxt) or nxt in self.blocked: continue
                new=cost+1
                if new<costs.get(nxt,math.inf):
                    costs[nxt]=new; came[nxt]=cur; heapq.heappush(queue,(new+h(nxt),new,nxt))
        return []
