"""Composants de configuration de l'IA et de santé."""
from __future__ import annotations
import math
from engine.math import Vector3
from engine.scene.component import Component

def _n(v, label, low, high):
    if isinstance(v, bool): raise ValueError(f"{label} doit être fini.")
    v=float(v)
    if not math.isfinite(v) or not low <= v <= high: raise ValueError(f"{label} doit être entre {low} et {high}.")
    return v

class HealthComponent(Component):
    """Points de vie génériques."""
    def __init__(self, maximum=100.0, current=None):
        super().__init__()
        self.maximum=_n(maximum,"Vie maximale",1,100000)
        self.current=self.maximum if current is None else _n(current,"Vie",0,self.maximum)
    @property
    def is_alive(self): return self.current > 0
    def damage(self, amount):
        amount=_n(amount,"Dégâts",0,100000); before=self.current
        self.current=max(0.0,self.current-amount); return before-self.current
    def heal(self, amount):
        amount=_n(amount,"Soins",0,100000); before=self.current
        self.current=min(self.maximum,self.current+amount); return self.current-before

class MonsterAIComponent(Component):
    """Configuration persistante d'un monstre ; l'état courant est runtime."""
    STATES=("patrol","suspicion","search","chase","attack")
    def __init__(self, walk_speed=2.0, chase_speed=4.0, sight_range=14.0,
                 field_of_view=105.0, hearing_range=10.0, attack_range=1.6,
                 attack_damage=15.0, attack_cooldown=1.2, search_duration=5.0,
                 patrol_points=(), hearing_occlusion=0.22):
        super().__init__()
        self.walk_speed=_n(walk_speed,"Vitesse patrouille",.1,20)
        self.chase_speed=_n(chase_speed,"Vitesse poursuite",.1,30)
        self.sight_range=_n(sight_range,"Portée de vue",.5,100)
        self.field_of_view=_n(field_of_view,"Champ de vision",1,360)
        self.hearing_range=_n(hearing_range,"Portée auditive",0,100)
        self.hearing_occlusion=_n(hearing_occlusion,"Atténuation auditive par obstacle",0,1)
        self.attack_range=_n(attack_range,"Portée attaque",.2,10)
        self.attack_damage=_n(attack_damage,"Dégâts",0,1000)
        self.attack_cooldown=_n(attack_cooldown,"Délai attaque",.1,30)
        self.search_duration=_n(search_duration,"Durée recherche",.1,120)
        self.set_patrol_points(patrol_points)
        self.state="patrol"; self.last_known_position=None
        self.state_timer=0.0; self.attack_timer=0.0; self.patrol_index=0; self.last_damage=0.0
    def set_patrol_points(self, points):
        values=list(points)
        if len(values)>256 or any(not isinstance(p,Vector3) or not all(math.isfinite(v) for v in p.to_tuple()) for p in values):
            raise ValueError("Les points de patrouille doivent être au plus 256 Vector3 finis.")
        self.patrol_points=values; self.patrol_index=0
    def reset_runtime(self):
        self.state="patrol"; self.last_known_position=None
        self.state_timer=0.0; self.attack_timer=0.0; self.last_damage=0.0
