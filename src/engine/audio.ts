import {
  getComponent,
  getWorldTransform,
  isHierarchyActive,
  iterSceneObjects,
  SceneData,
  Vec3,
  vec3Dot,
  vec3Length,
  vec3Normalize,
  vec3Sub,
} from "./types";

export class ProceduralAudioEngine {
  private ctx: AudioContext | null = null;
  private masterGain: GainNode | null = null;
  private sfxGain: GainNode | null = null;
  private ambianceGain: GainNode | null = null;
  private musicGain: GainNode | null = null;

  public masterVolume = 0.85;
  public sfxVolume = 1.0;
  public ambianceVolume = 0.7;
  public musicVolume = 0.5;
  public musicPlaying = false;

  private musicNodes: AudioNode[] = [];
  private loopSources = new Map<
    string,
    { osc: OscillatorNode; lfo: OscillatorNode; gain: GainNode; panner: StereoPannerNode; delay?: DelayNode; feedback?: GainNode }
  >();

  private ensureContext(): AudioContext | null {
    if (typeof window === "undefined") return null;
    if (!this.ctx) {
      const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!AudioCtx) return null;
      this.ctx = new AudioCtx();
      this.masterGain = this.ctx.createGain();
      this.masterGain.gain.value = this.masterVolume;
      this.masterGain.connect(this.ctx.destination);

      this.sfxGain = this.ctx.createGain();
      this.sfxGain.gain.value = this.sfxVolume;
      this.sfxGain.connect(this.masterGain);

      this.ambianceGain = this.ctx.createGain();
      this.ambianceGain.gain.value = this.ambianceVolume;
      this.ambianceGain.connect(this.masterGain);

      this.musicGain = this.ctx.createGain();
      this.musicGain.gain.value = this.musicVolume;
      this.musicGain.connect(this.masterGain);
    }
    if (this.ctx.state === "suspended") {
      this.ctx.resume().catch(() => {});
    }
    return this.ctx;
  }

  public setMasterVolume(v: number): void {
    this.masterVolume = Math.max(0, Math.min(1, v));
    if (this.masterGain && this.ctx) this.masterGain.gain.setTargetAtTime(this.masterVolume, this.ctx.currentTime, 0.03);
  }

  public setSfxVolume(v: number): void {
    this.sfxVolume = Math.max(0, Math.min(1, v));
    if (this.sfxGain && this.ctx) this.sfxGain.gain.setTargetAtTime(this.sfxVolume, this.ctx.currentTime, 0.03);
  }

  public setAmbianceVolume(v: number): void {
    this.ambianceVolume = Math.max(0, Math.min(1, v));
    if (this.ambianceGain && this.ctx) this.ambianceGain.gain.setTargetAtTime(this.ambianceVolume, this.ctx.currentTime, 0.03);
  }

  public setMusicVolume(v: number): void {
    this.musicVolume = Math.max(0, Math.min(1, v));
    if (this.musicGain && this.ctx) this.musicGain.gain.setTargetAtTime(this.musicVolume, this.ctx.currentTime, 0.03);
  }

  public startMusic(): void {
    const ctx = this.ensureContext();
    if (!ctx || !this.musicGain || this.musicPlaying) return;
    this.musicPlaying = true;

    const now = ctx.currentTime;
    const osc1 = ctx.createOscillator();
    const osc2 = ctx.createOscillator();
    const lfo = ctx.createOscillator();
    const lfoGain = ctx.createGain();
    const filter = ctx.createBiquadFilter();
    const droneGain = ctx.createGain();

    osc1.type = "sawtooth";
    osc1.frequency.setValueAtTime(55, now); // A1 deep horror drone
    osc2.type = "triangle";
    osc2.frequency.setValueAtTime(58.27, now); // eerie beating dissonance

    filter.type = "lowpass";
    filter.frequency.setValueAtTime(190, now);

    lfo.type = "sine";
    lfo.frequency.setValueAtTime(0.18, now);
    lfoGain.gain.setValueAtTime(75, now);
    lfo.connect(lfoGain);
    lfoGain.connect(filter.frequency);

    droneGain.gain.setValueAtTime(0.16, now);

    osc1.connect(filter);
    osc2.connect(filter);
    filter.connect(droneGain);
    droneGain.connect(this.musicGain);

    osc1.start(now);
    osc2.start(now);
    lfo.start(now);

    this.musicNodes = [osc1, osc2, lfo, lfoGain, filter, droneGain];
  }

  public stopMusic(): void {
    for (const node of this.musicNodes) {
      try {
        if ("stop" in node && typeof (node as OscillatorNode).stop === "function") {
          (node as OscillatorNode).stop();
        }
        node.disconnect();
      } catch {
        // ignore already stopped
      }
    }
    this.musicNodes = [];
    this.musicPlaying = false;
  }

  public playSfx(kind: "step" | "pickup" | "door" | "locked" | "attack"): void {
    const ctx = this.ensureContext();
    if (!ctx || !this.sfxGain) return;
    const now = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();

    if (kind === "step") {
      osc.type = "triangle";
      osc.frequency.setValueAtTime(95, now);
      osc.frequency.exponentialRampToValueAtTime(42, now + 0.08);
      gain.gain.setValueAtTime(0.08, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.09);
      osc.connect(gain);
      gain.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 0.1);
    } else if (kind === "pickup") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(660, now);
      osc.frequency.exponentialRampToValueAtTime(990, now + 0.14);
      gain.gain.setValueAtTime(0.18, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
      osc.connect(gain);
      gain.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 0.24);
    } else if (kind === "door") {
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(140, now);
      osc.frequency.linearRampToValueAtTime(88, now + 0.28);
      gain.gain.setValueAtTime(0.14, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.32);
      osc.connect(gain);
      gain.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 0.34);
    } else if (kind === "locked") {
      osc.type = "square";
      osc.frequency.setValueAtTime(160, now);
      osc.frequency.setValueAtTime(125, now + 0.07);
      gain.gain.setValueAtTime(0.12, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.16);
      osc.connect(gain);
      gain.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 0.18);
    } else if (kind === "attack") {
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(180, now);
      osc.frequency.exponentialRampToValueAtTime(52, now + 0.28);
      gain.gain.setValueAtTime(0.28, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.3);
      osc.connect(gain);
      gain.connect(this.sfxGain);
      osc.start(now);
      osc.stop(now + 0.32);
    }
  }

  public updateSpatialSources(
    scene: SceneData,
    listenerPos: Vec3,
    listenerRight: Vec3,
    isPlaying: boolean,
  ): void {
    if (!isPlaying || !this.ctx || !this.sfxGain || !this.ambianceGain) {
      if (this.loopSources.size > 0) this.stopAllSpatialLoops();
      return;
    }

    const activeIds = new Set<string>();
    const normRight = vec3Normalize(listenerRight);

    for (const obj of iterSceneObjects(scene)) {
      if (!isHierarchyActive(scene, obj.id)) continue;
      const src = getComponent(obj, "AudioSourceComponent");
      if (!src || !src.enabled || !src.loop) continue;
      activeIds.add(obj.id);

      let nodes = this.loopSources.get(obj.id);
      if (!nodes) {
        const osc = this.ctx.createOscillator();
        const lfo = this.ctx.createOscillator();
        const lfoGain = this.ctx.createGain();
        const gain = this.ctx.createGain();
        const panner = this.ctx.createStereoPanner();
        osc.type = src.bus === "AMBIANCE" ? "sine" : "sawtooth";
        osc.frequency.value = src.bus === "AMBIANCE" ? 65 : 72;
        lfo.type = "sine";
        lfo.frequency.value = src.bus === "AMBIANCE" ? 0.35 : 2.2;
        lfoGain.gain.value = 12;
        lfo.connect(lfoGain);
        lfoGain.connect(osc.frequency);
        gain.gain.value = 0;

        osc.connect(gain);
        gain.connect(panner);
        const busTarget = src.bus === "AMBIANCE" ? this.ambianceGain : this.sfxGain;
        panner.connect(busTarget);
        if (src.echoAmount > 0.01) {
          const delay = this.ctx.createDelay(1.0);
          delay.delayTime.value = Math.min(1.0, Math.max(0.04, src.echoDelayMs / 1000));
          const feedback = this.ctx.createGain();
          feedback.gain.value = Math.min(0.8, src.echoAmount);
          panner.connect(delay);
          delay.connect(feedback);
          feedback.connect(delay);
          delay.connect(busTarget);
          nodes = { osc, lfo, gain, panner, delay, feedback };
        } else {
          nodes = { osc, lfo, gain, panner };
        }
        osc.start();
        lfo.start();
        this.loopSources.set(obj.id, nodes);
      }

      let attenuation = 1.0;
      let pan = 0.0;
      if (src.spatial) {
        const w = getWorldTransform(scene, obj.id);
        const pos = w ? w.position : obj.transform.position;
        const delta = vec3Sub(pos, listenerPos);
        const dist = vec3Length(delta);
        if (dist <= src.minDistance) {
          attenuation = 1.0;
        } else if (dist >= src.maxDistance) {
          attenuation = 0.0;
        } else {
          attenuation = 1.0 - (dist - src.minDistance) / Math.max(0.001, src.maxDistance - src.minDistance);
        }
        if (dist > 1e-4) {
          pan = Math.max(-1, Math.min(1, vec3Dot(vec3Normalize(delta), normRight)));
        }
      }

      nodes.gain.gain.setTargetAtTime(src.volume * attenuation * 0.14, this.ctx.currentTime, 0.05);
      nodes.panner.pan.setTargetAtTime(pan, this.ctx.currentTime, 0.05);
    }

    for (const [id, nodes] of this.loopSources.entries()) {
      if (!activeIds.has(id)) {
        try {
          nodes.osc.stop();
          nodes.lfo.stop();
          nodes.osc.disconnect();
          nodes.panner.disconnect();
        } catch {
          // ignore
        }
        this.loopSources.delete(id);
      }
    }
  }

  public stopAllSpatialLoops(): void {
    for (const nodes of this.loopSources.values()) {
      try {
        nodes.osc.stop();
        nodes.lfo.stop();
        nodes.osc.disconnect();
        nodes.panner.disconnect();
      } catch {
        // ignore
      }
    }
    this.loopSources.clear();
  }

  public dispose(): void {
    this.stopMusic();
    this.stopAllSpatialLoops();
    if (this.ctx) {
      this.ctx.close().catch(() => {});
      this.ctx = null;
    }
  }
}
