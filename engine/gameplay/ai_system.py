"""IA des monstres : perception, bruit, patrouille, recherche, poursuite et attaque."""
from __future__ import annotations
import math
from engine.core.system import EngineSystem
from engine.math import Quaternion, Vector3
from engine.physics import PhysicsSystem, RigidBodyComponent
from engine.scene import SceneSystem
from .ai_components import HealthComponent, MonsterAIComponent
from .components import PlayerControllerComponent
from .behavior_tree import ActionNode, BehaviorTree, ConditionNode, SelectorNode, SequenceNode

class MonsterAISystem(EngineSystem):
    name="monster_ai"; priority=185
    def __init__(self,scene_system,physics_system,navigation_grid=None):
        if not isinstance(scene_system,SceneSystem) or not isinstance(physics_system,PhysicsSystem): raise TypeError("MonsterAISystem attend SceneSystem et PhysicsSystem.")
        self.scene_system,self.physics_system=scene_system,physics_system
        self.navigation_grid=navigation_grid; self.player=None; self.player_health=None
        self.enabled=True; self.noises=[]; self.monsters_updated=0
        def choose(name):
            return ActionNode(lambda context: context.__setitem__("desired_state", name))
        self._behavior_tree = BehaviorTree(SelectorNode([
            SequenceNode([ConditionNode(lambda c: c["visible"] and c["distance"] <= c["ai"].attack_range), choose("attack")]),
            SequenceNode([ConditionNode(lambda c: c["visible"]), choose("chase")]),
            SequenceNode([ConditionNode(lambda c: not c["visible"] and c["state"] in ("chase", "attack")), choose("search")]),
            SequenceNode([ConditionNode(lambda c: c["state"] == "suspicion" and c["ai"].state_timer < 0.6), choose("suspicion")]),
            SequenceNode([ConditionNode(lambda c: c["heard"] and c["state"] not in ("suspicion", "search", "chase", "attack")), choose("suspicion")]),
            SequenceNode([ConditionNode(lambda c: c["ai"].last_known_position is not None), choose("search")]),
            choose("patrol"),
        ]))
    def report_noise(self,position,loudness=1.0):
        if not isinstance(position,Vector3) or not all(math.isfinite(v) for v in position.to_tuple()): raise ValueError("Position de bruit invalide.")
        loudness=float(loudness)
        if not math.isfinite(loudness) or not 0<=loudness<=1: raise ValueError("Loudness doit être entre 0 et 1.")
        if loudness:
            self.noises.append((position,loudness,2.0))
            if len(self.noises)>128: self.noises.pop(0)
    def _find_player(self):
        return next((o for o in self.scene_system.active_scene.iter_objects() if o.active and o.get_component(PlayerControllerComponent) is not None),None)
    def _visible(self,monster,player,ai):
        offset=player.world_position-monster.world_position; distance=offset.length()
        if distance>ai.sight_range or distance<=1e-6: return False
        direction=offset.normalized()
        forward=monster.transform.rotation.rotate_vector(Vector3.FORWARD).normalized()
        if forward.dot(direction)<math.cos(math.radians(ai.field_of_view*.5)): return False
        hit=self.physics_system.raycast(monster.world_position+Vector3(0,.8,0),direction,max(0,distance-.25),ignore_object=monster)
        return hit is None or hit.game_object is player
    def _heard(self,monster,ai):
        best=None; score_best=0
        for pos,loudness,_ in self.noises:
            reach=ai.hearing_range*loudness; distance=(pos-monster.world_position).length()
            score=loudness*(1-distance/reach) if reach>0 and distance<=reach else 0
            if score > 0.0 and distance > 0.25:
                direction = (pos - monster.world_position).normalized()
                obstruction = self.physics_system.raycast(
                    monster.world_position + Vector3(0, 0.8, 0),
                    direction,
                    max(0.0, distance - 0.25),
                    ignore_object=monster,
                )
                if obstruction is not None:
                    score *= ai.hearing_occlusion
            if score>score_best: best,score_best=pos,score
        return best
    def _move(self,obj,target,speed,dt):
        delta=target-obj.world_position; flat=Vector3(delta.x,0,delta.z); distance=flat.length()
        body=obj.get_component(RigidBodyComponent)
        if distance<=.15:
            if body: body.velocity=Vector3(0,body.velocity.y,0)
            return True
        direction=flat/distance; destination=target
        if self.navigation_grid:
            path=self.navigation_grid.find_path(obj.world_position,target)
            if path:
                destination=path[0]; d=destination-obj.world_position
                direction=Vector3(d.x,0,d.z).normalized()
        if body and body.enabled: body.velocity=Vector3(direction.x*speed,body.velocity.y,direction.z*speed)
        else: obj.transform.position=obj.transform.position+Vector3(direction.x,0,direction.z)*min(distance,speed*dt)
        obj.transform.rotation=Quaternion.from_axis_angle(Vector3.UP,math.atan2(direction.x,-direction.z))
        return False
    @staticmethod
    def _state(ai,name): ai.state=name; ai.state_timer=0.0
    def update(self,delta_time):
        if not self.enabled or delta_time<=0: return
        dt=min(float(delta_time),.1)
        self.noises=[(p,l,t-dt) for p,l,t in self.noises if t-dt>0]
        player=self._find_player(); self.player=player
        self.player_health=player.get_component(HealthComponent) if player else None
        self.monsters_updated=0
        if player is None: return
        for monster in self.scene_system.active_scene.iter_objects():
            if not monster.active: continue
            ai=monster.get_component(MonsterAIComponent)
            if ai is None or not ai.enabled: continue
            self.monsters_updated+=1; ai.attack_timer=max(0,ai.attack_timer-dt); ai.state_timer+=dt
            visible=self._visible(monster,player,ai)
            heard = None
            if visible:
                ai.last_known_position=player.world_position
            else:
                heard=self._heard(monster,ai)
                # Un même bruit reste présent plusieurs frames : ne pas réinitialiser
                # le timer de suspicion à chaque tick, sinon l'enquête ne progresse jamais.
                if heard is not None and ai.state not in ("chase", "attack", "search"):
                    changed = ai.last_known_position is None or (heard - ai.last_known_position).length() > 0.25
                    ai.last_known_position = heard
                    if ai.state != "suspicion" or changed:
                        self._state(ai, "suspicion")
            distance=(player.world_position-monster.world_position).length()
            decision = {"ai": ai, "visible": visible, "heard": heard is not None,
                        "distance": distance, "state": ai.state, "desired_state": ai.state}
            self._behavior_tree.tick(decision)
            desired_state = decision["desired_state"]
            if desired_state != ai.state:
                self._state(ai, desired_state)
            if ai.state == "attack":
                body=monster.get_component(RigidBodyComponent)
                if body: body.velocity=Vector3(0,body.velocity.y,0)
                if ai.attack_timer<=0:
                    ai.last_damage=self.player_health.damage(ai.attack_damage) if self.player_health else 0
                    ai.attack_timer=ai.attack_cooldown
                continue
            if ai.state=="chase":
                if ai.last_known_position: self._move(monster,ai.last_known_position,ai.chase_speed,dt)
            elif ai.state=="suspicion":
                if ai.last_known_position: self._move(monster,ai.last_known_position,ai.walk_speed,dt)
            elif ai.state=="search":
                arrived=not ai.last_known_position or self._move(monster,ai.last_known_position,ai.walk_speed,dt)
                if arrived or ai.state_timer>=ai.search_duration: ai.last_known_position=None; self._state(ai,"patrol")
            elif ai.state=="patrol":
                if ai.patrol_points:
                    target=ai.patrol_points[ai.patrol_index%len(ai.patrol_points)]
                    if self._move(monster,target,ai.walk_speed,dt): ai.patrol_index=(ai.patrol_index+1)%len(ai.patrol_points)
                else:
                    body=monster.get_component(RigidBodyComponent)
                    if body: body.velocity=Vector3(0,body.velocity.y,0)
    def shutdown(self):
        self.noises.clear(); self.player=None; self.player_health=None
