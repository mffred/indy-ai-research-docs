/* Ambient music engine for the retro desktop's music window (_src/desktop.html).
   Everything is synthesized live with the Web Audio API: no audio files, no libraries.
   Four parts (bass, rhythm, lead, drums), each on its own volume bus, plus shared reverb and echo.
   The lead improvises: it picks notes from the current chord as it goes, so it never repeats exactly.
   Usage: Ambient.start() (must follow a click or key press), Ambient.stop(), Ambient.set({...}),
   Ambient.onChord(fn) to hear about chord changes. Ambient.lab changes the sound tables (the hidden Music Lab). */
window.Ambient = (function () {
  "use strict";

  // ---------- Music data ----------
  // Keys in circle-of-fifths order; the UI places them around a 12-sided shape in this order
  const KEYS = ["C", "G", "D", "A", "E", "B", "F#", "Db", "Ab", "Eb", "Bb", "F"];
  const PC = { C: 0, "C#": 1, Db: 1, D: 2, "D#": 3, Eb: 3, E: 4, F: 5, "F#": 6, G: 7, "G#": 8, Ab: 8, A: 9, "A#": 10, Bb: 10, B: 11 };
  // Minor keys: the relative minor of each major key ("Am" is the relative minor of C), same order as KEYS
  const MINOR_KEYS = ["Am", "Em", "Bm", "F#m", "C#m", "G#m", "D#m", "Bbm", "Fm", "Cm", "Gm", "Dm"];
  const NAMES = ["C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"];
  const DEG = { I: 0, II: 2, III: 4, IV: 5, V: 7, VI: 9, VII: 11 };
  const QUAL = { maj7: [0, 4, 7, 11], "7": [0, 4, 7, 10], m7: [0, 3, 7, 10], m7b5: [0, 3, 6, 10] };
  const QNAME = { maj7: "maj7", "7": "7", m7: "m7", m7b5: "m7b5" };
  // In a minor key each chord moves to the same step of the natural minor scale and takes that step's
  // natural quality; dominant 7ths stay dominant so they keep their pull (V7 stays E7 in A minor).
  // So Imaj7 · vi7 · ii7 · V7 in A minor is Am7 · Fmaj7 · Bm7b5 · E7.
  const MDEG = { I: 0, II: 2, III: 3, IV: 5, V: 7, VI: 8, VII: 10 };
  const MQUAL = { I: "m7", II: "m7b5", III: "maj7", IV: "m7", V: "m7", VI: "maj7", VII: "7" };
  // Notes the lead may add on top of the chord tones (as intervals above the root)
  const COLOR = { maj7: [2, 9], "7": [2, 9], m7: [2, 5], m7b5: [5] };
  // [degree, quality, beats]. 8 beats = two slow bars per chord. Option 1 ends with a turnaround:
  // v7 and I7 share the last two bars, and I7 leads back into IVmaj7 when the loop repeats.
  const PROGS = [
    { label: "IVmaj7 · III7 · vi7 · v7 I7", chords: [["IV", "maj7", 8], ["III", "7", 8], ["VI", "m7", 8], ["V", "m7", 4], ["I", "7", 4]] },
    { label: "ii7 · V7 · iii7 · vi7", chords: [["II", "m7", 8], ["V", "7", 8], ["III", "m7", 8], ["VI", "m7", 8]] },
    { label: "Imaj7 · vi7 · ii7 · V7", chords: [["I", "maj7", 8], ["VI", "m7", 8], ["II", "m7", 8], ["V", "7", 8]] },
    { label: "Imaj7 · II7 · ii7 · V7", chords: [["I", "maj7", 8], ["II", "7", 8], ["II", "m7", 8], ["V", "7", 8]] },
  ];

  // ---------- Vibes ----------
  // Each vibe sets the sound of every part, how busy the lead is, and the effects. The tempo is shared by all of them.
  const VIBES = {
    ambient: { // inspired by Brian Eno's ambient records: slow swells, bells, lots of space
      reverb: 0.75, echo: 0.45, drumTone: 4500, crackle: 0,
      pad: { waves: [["sine", 0, 1], ["triangle", 6, 0.5], ["sine", -7, 0.6]], a: 3.5, d: 2, s: 0.8, r: 5, peak: 0.09, lp: 1600 },
      arp: null,
      bass: { waves: [["sine", 0, 1]], a: 1.5, d: 2, s: 0.8, r: 3, peak: 0.28, lp: 400, pattern: "long" },
      lead: { waves: [["sine", 0, 1]], fm: { ratio: 3.01, index: 2.2, decay: 1.2 }, a: 0.02, d: 3, s: 0, r: 3, peak: 0.07, lp: 4000, density: 0.05, len: [4, 12] },
    },
    console: { // inspired by '90s PlayStation menus: bell arpeggios, warm synth strings, a square-wave lead
      reverb: 0.5, echo: 0.3, drumTone: 9000, crackle: 0,
      pad: { waves: [["sawtooth", -5, 0.5], ["sawtooth", 5, 0.5], ["square", 0, 0.25]], a: 1.2, d: 1, s: 0.7, r: 2, peak: 0.035, lp: 1300 },
      arp: { waves: [["sine", 0, 1]], fm: { ratio: 3.5, index: 3, decay: 0.5 }, a: 0.005, d: 0.9, s: 0, r: 0.6, peak: 0.05, lp: 6000, every: 2 },
      bass: { waves: [["triangle", 0, 1]], a: 0.02, d: 0.6, s: 0.6, r: 0.4, peak: 0.3, lp: 900, pattern: "pulse" },
      lead: { waves: [["square", 0, 0.6], ["square", 7, 0.4]], a: 0.05, d: 0.5, s: 0.6, r: 0.8, peak: 0.035, lp: 2200, vib: 6, density: 0.09, len: [2, 6] },
    },
    lofi: { // lo-fi study beats: dusty electric piano, round bass, a soft lead, a little vinyl crackle
      reverb: 0.35, echo: 0.2, drumTone: 3800, crackle: 0.05,
      pad: null,
      ep: { waves: [["sine", 0, 1], ["sine", 1200, 0.12]], fm: { ratio: 1, index: 1.4, decay: 0.7 }, a: 0.01, d: 2.2, s: 0.25, r: 1.2, peak: 0.055, lp: 2300, wow: 9 },
      bass: { waves: [["sine", 0, 1], ["triangle", 0, 0.3]], a: 0.02, d: 0.8, s: 0.7, r: 0.5, peak: 0.32, lp: 500, pattern: "lofi" },
      lead: { waves: [["triangle", 0, 1]], a: 0.06, d: 0.6, s: 0.5, r: 1, peak: 0.05, lp: 1700, vib: 4, density: 0.06, len: [2, 6] },
    },
    sunrise: { // inspired by Tycho: shimmering filtered pads, plucked arpeggios, pulsing bass
      reverb: 0.55, echo: 0.4, drumTone: 7000, crackle: 0,
      pad: { waves: [["sawtooth", -9, 0.5], ["sawtooth", 9, 0.5], ["sawtooth", 0, 0.4]], a: 2.5, d: 2, s: 0.8, r: 3, peak: 0.03, lp: 900, sweep: 1400 },
      arp: { waves: [["sawtooth", 0, 0.7], ["square", 12, 0.3]], a: 0.004, d: 0.35, s: 0, r: 0.3, peak: 0.035, lp: 1800, lpEnv: 2200, every: 2 },
      bass: { waves: [["sawtooth", 0, 0.8], ["sine", 0, 0.6]], a: 0.01, d: 0.3, s: 0.5, r: 0.2, peak: 0.2, lp: 420, pattern: "eighths" },
      lead: { waves: [["sawtooth", -4, 0.5], ["sawtooth", 4, 0.5]], a: 0.08, d: 0.8, s: 0.6, r: 1.5, peak: 0.028, lp: 1900, vib: 5, density: 0.07, len: [3, 8] },
    },
  };

  // ---------- Drum patterns ----------
  // 16 steps per bar, one character per step: "." silent, 1-9 loudness.
  // Played strictly on the grid: no swing, no timing or volume variation.
  const PATTERNS = [
    { name: "Lo-fi", parts: { kick: "8......6..7.....", snare: "....8.......8...", hat: "5.3.5.3.5.3.5.43" } },
    { name: "Half-time", parts: { kick: "8.........6.....", rim: "........7.......", hat: "4...3...4...3..2", shaker: "..2...2...2...2." } },
    { name: "Jazz ride", parts: { ride: "7...6.4.7...6.4.", chick: "....5.......5...", kick: "3...2...3...2..." } },
    { name: "House", parts: { kick: "8...8...8...8...", ohat: "..5...5...5...5.", clap: "....7.......7...", shaker: "3232323232323232" } },
  ];

  // ---------- Tuning (the hidden Music Lab) ----------
  // The tables above are the defaults. The lab changes them in place and the scheduler reads them as it plays.
  const WAVES = ["sine", "triangle", "sawtooth", "square"], BASS = ["long", "pulse", "lofi", "eighths"], EVERY = [1, 2, 4, 8];
  const RANGE = { // [lowest, highest, step]
    reverb: [0, 1.5, 0.05], echo: [0, 1, 0.05], echoTime: [0.25, 1.5, 0.25], feedback: [0, 0.8, 0.02], drumTone: [500, 12000, 100], crackle: [0, 0.5, 0.01],
    peak: [0, 0.5, 0.005], a: [0.001, 5, 0.001], d: [0.05, 5, 0.05], s: [0, 1, 0.05], r: [0.05, 6, 0.05], lp: [100, 8000, 50],
    sweep: [0, 4000, 50], lpEnv: [0, 6000, 50], vib: [0, 30, 1], wow: [0, 30, 1], density: [0, 0.4, 0.005], len: [1, 16, 1],
    ratio: [0.25, 8, 0.01], index: [0, 8, 0.1], decay: [0.05, 4, 0.05], cents: [-1200, 1200, 1], level: [0, 1, 0.05],
  };
  // Give every vibe and part the same set of settings, at values that change nothing, so the lab can turn them up
  Object.values(VIBES).forEach(v => {
    v.echoTime = 0.75; v.feedback = 0.38;
    ["pad", "arp", "ep", "bass", "lead"].forEach(n => { const p = v[n]; if (p) v[n] = { sweep: 0, lpEnv: 0, vib: 0, wow: 0, ...p, fm: p.fm || { ratio: 1, index: 0, decay: 0.5 } }; });
  });
  const copy = o => JSON.parse(JSON.stringify(o));
  const TABLES = { vibes: VIBES, drums: PATTERNS, progs: PROGS };
  const DEFAULTS = copy(TABLES);

  // ---------- State ----------
  const st = { key: "C", prog: 0, vibe: "ambient", drums: false, pattern: 0, bpm: 60, vol: { bass: 0.7, rhythm: 0.7, lead: 0.55, drums: 0.6 } };
  let ctx = null, buses = null, noise = null, crackleSrc = null, timer = null, playing = false;
  let nextTime = 0, step = 0, chordPos = 0, leadUntil = 0, lastLead = 76, voicing = null, pendingProg = null, chordCb = null;

  const bpm = () => st.bpm;   // one tempo for every vibe, set by the tempo slider
  const mtof = m => 440 * Math.pow(2, (m - 69) / 12);
  const rnd = (a, b) => a + Math.random() * (b - a);
  const pick = arr => arr[Math.floor(Math.random() * arr.length)];

  // ---------- Audio graph ----------
  function build() {
    ctx = new (window.AudioContext || window.webkitAudioContext)();
    const master = ctx.createGain(); master.gain.value = 0;
    const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -18; comp.ratio.value = 3; comp.attack.value = 0.02; comp.release.value = 0.3;
    master.connect(comp).connect(ctx.destination);

    // Reverb: a convolver fed with a few seconds of decaying stereo noise
    const rev = ctx.createConvolver(), len = ctx.sampleRate * 4.5, ir = ctx.createBuffer(2, len, ctx.sampleRate);
    for (let c = 0; c < 2; c++) { const d = ir.getChannelData(c); for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3); }
    rev.buffer = ir;
    const revIn = ctx.createGain(), revOut = ctx.createGain(); revIn.connect(rev).connect(revOut).connect(master);

    // Echo: a dotted-eighth delay with darkening feedback
    const delay = ctx.createDelay(3), fb = ctx.createGain(), dlp = ctx.createBiquadFilter(), echoIn = ctx.createGain();
    dlp.type = "lowpass"; dlp.frequency.value = 2800;
    echoIn.connect(delay); delay.connect(dlp).connect(fb).connect(delay); dlp.connect(master); dlp.connect(revIn);

    noise = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    const nd = noise.getChannelData(0); for (let i = 0; i < nd.length; i++) nd[i] = Math.random() * 2 - 1;

    const bus = (name, sendRev, sendEcho) => {
      const g = ctx.createGain(), sr = ctx.createGain(), se = ctx.createGain();
      g.gain.value = st.vol[name]; sr.gain.value = sendRev; se.gain.value = sendEcho;
      g.connect(master); g.connect(sr).connect(revIn); g.connect(se).connect(echoIn);
      return { in: g, rev: sr, echo: se };
    };
    buses = { master, revOut, delay, fb, bass: bus("bass", 0.15, 0), rhythm: bus("rhythm", 0.6, 0.15), lead: bus("lead", 0.6, 0.6), drums: bus("drums", 0.15, 0) };

    // Drums pass through a tone filter (dusty for lo-fi, open for house) and fade in and out when toggled
    const dTone = ctx.createBiquadFilter(), dGate = ctx.createGain();
    dTone.type = "lowpass"; dGate.gain.value = 0; dTone.connect(dGate).connect(buses.drums.in);
    buses.dTone = dTone; buses.dGate = dGate;

    // Vinyl crackle for lo-fi: sparse clicks over a little hiss, looped
    const cl = ctx.createBuffer(1, ctx.sampleRate * 3, ctx.sampleRate), cd = cl.getChannelData(0);
    for (let i = 0; i < cd.length; i++) cd[i] = (Math.random() * 2 - 1) * 0.04 + (Math.random() < 0.0006 ? (Math.random() * 2 - 1) * 0.9 : 0);
    crackleSrc = ctx.createBufferSource(); crackleSrc.buffer = cl; crackleSrc.loop = true;
    const cf = ctx.createBiquadFilter(); cf.type = "bandpass"; cf.frequency.value = 3000; cf.Q.value = 0.4;
    buses.crackle = ctx.createGain(); buses.crackle.gain.value = 0;
    crackleSrc.connect(cf).connect(buses.crackle).connect(buses.rhythm.in); crackleSrc.start();
    applyVibe(true);
  }

  function applyVibe(now) {
    if (!ctx) return;
    const v = VIBES[st.vibe], t = ctx.currentTime, k = now ? 0.01 : 1.5;
    buses.rhythm.rev.gain.setTargetAtTime(v.reverb * 0.8, t, k);
    buses.lead.rev.gain.setTargetAtTime(v.reverb, t, k);
    buses.lead.echo.gain.setTargetAtTime(v.echo, t, k);
    buses.rhythm.echo.gain.setTargetAtTime(v.echo * 0.35, t, k);
    buses.delay.delayTime.setTargetAtTime(v.echoTime * 60 / bpm(), t, k);
    buses.fb.gain.setTargetAtTime(v.feedback, t, k);
    buses.dTone.frequency.setTargetAtTime(v.drumTone, t, k);
    buses.crackle.gain.setTargetAtTime(v.crackle, t, k);
  }

  // ---------- Instruments ----------
  // One note: a few oscillators (optionally FM) through a lowpass filter and an ADSR envelope
  function voice(t, midi, dur, p, out) {
    const f0 = mtof(midi), end = t + dur, stopAt = end + p.r * 2 + 0.1;
    const g = ctx.createGain(), flt = ctx.createBiquadFilter();
    flt.type = "lowpass"; flt.Q.value = 0.7;
    if (p.lpEnv) { flt.frequency.setValueAtTime(p.lp + p.lpEnv, t); flt.frequency.setTargetAtTime(p.lp, t + 0.005, p.d / 3); }
    else if (p.sweep) { flt.frequency.setValueAtTime(p.lp, t); flt.frequency.linearRampToValueAtTime(p.lp + p.sweep, t + dur * 0.6); flt.frequency.linearRampToValueAtTime(p.lp, end + p.r); }
    else flt.frequency.value = p.lp;
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(p.peak, t + p.a);
    g.gain.setTargetAtTime(p.peak * p.s, t + p.a, Math.max(0.01, p.d / 3));
    g.gain.setTargetAtTime(0, Math.max(end, t + p.a), Math.max(0.02, p.r / 4));
    const wow = p.wow ? rnd(-p.wow, p.wow) : 0;
    let fmGain = null;
    if (p.fm && p.fm.index) { // a sine modulator whose depth fades: bells and electric piano
      const mod = ctx.createOscillator(); fmGain = ctx.createGain();
      mod.frequency.value = f0 * p.fm.ratio;
      fmGain.gain.setValueAtTime(f0 * p.fm.index, t); fmGain.gain.setTargetAtTime(0, t, p.fm.decay / 3);
      mod.connect(fmGain); mod.start(t); mod.stop(stopAt);
    }
    let lfo = null;
    if (p.vib) { lfo = ctx.createOscillator(); const lg = ctx.createGain(); lfo.frequency.value = 5; lg.gain.setValueAtTime(0, t); lg.gain.linearRampToValueAtTime(p.vib, t + 0.6); lfo.connect(lg); lfo.start(t); lfo.stop(stopAt); lfo = lg; }
    p.waves.forEach(([type, cents, lvl]) => {
      const o = ctx.createOscillator(), og = ctx.createGain();
      o.type = type; o.frequency.value = f0; o.detune.value = cents + wow; og.gain.value = lvl;
      if (fmGain) fmGain.connect(o.frequency);
      if (lfo) lfo.connect(o.detune);
      o.connect(og).connect(flt); o.start(t); o.stop(stopAt);
    });
    flt.connect(g).connect(out);
  }

  function noiseHit(t, out, { type = "highpass", freq = 7000, q = 0.7, peak = 0.3, a = 0.001, decay = 0.05, dur = 0.5 }) {
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = noise;
    f.type = type; f.frequency.value = freq; f.Q.value = q;
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(peak, t + a); g.gain.setTargetAtTime(0, t + a, decay / 3);
    s.connect(f).connect(g).connect(out); s.start(t, 0.5); s.stop(t + dur);   // the same slice of noise every hit
  }

  const DRUM = {
    kick(t, v, out) {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.setValueAtTime(110, t); o.frequency.exponentialRampToValueAtTime(42, t + 0.13);
      g.gain.setValueAtTime(0.9 * v, t); g.gain.setTargetAtTime(0, t + 0.02, 0.12);
      o.connect(g).connect(out); o.start(t); o.stop(t + 0.7);
    },
    snare(t, v, out) {
      noiseHit(t, out, { type: "bandpass", freq: 1900, q: 0.8, peak: 0.45 * v, decay: 0.2 });
      const o = ctx.createOscillator(), g = ctx.createGain(); o.type = "triangle"; o.frequency.value = 185;
      g.gain.setValueAtTime(0.25 * v, t); g.gain.setTargetAtTime(0, t, 0.03); o.connect(g).connect(out); o.start(t); o.stop(t + 0.2);
    },
    rim(t, v, out) {
      const o = ctx.createOscillator(), f = ctx.createBiquadFilter(), g = ctx.createGain();
      o.type = "square"; o.frequency.value = 1750; f.type = "bandpass"; f.frequency.value = 2200; f.Q.value = 3;
      g.gain.setValueAtTime(0.3 * v, t); g.gain.setTargetAtTime(0, t, 0.012); o.connect(f).connect(g).connect(out); o.start(t); o.stop(t + 0.1);
    },
    hat(t, v, out) { noiseHit(t, out, { freq: 7500, peak: 0.16 * v, decay: 0.045, dur: 0.2 }); },
    ohat(t, v, out) { noiseHit(t, out, { freq: 7000, peak: 0.13 * v, decay: 0.3, dur: 0.6 }); },
    shaker(t, v, out) { noiseHit(t, out, { type: "bandpass", freq: 6000, q: 1.2, peak: 0.12 * v, a: 0.012, decay: 0.07, dur: 0.2 }); },
    clap(t, v, out) { [0, 0.011, 0.023].forEach((d, i) => noiseHit(t + d, out, { type: "bandpass", freq: 1500, q: 1.1, peak: 0.35 * v, decay: i < 2 ? 0.01 : 0.17, dur: 0.4 })); },
    // Jazz ride: six square waves at inharmonic ratios (the classic drum-machine cymbal), band-passed high,
    // with a quick "tick" for the stick and a long shimmering tail
    ride(t, v, out) {
      const bp = ctx.createBiquadFilter(), hp = ctx.createBiquadFilter(), g = ctx.createGain();
      bp.type = "bandpass"; bp.frequency.value = 9000; bp.Q.value = 0.6; hp.type = "highpass"; hp.frequency.value = 5500;
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(0.09 * v, t + 0.002); g.gain.setTargetAtTime(0.025 * v, t + 0.01, 0.05); g.gain.setTargetAtTime(0, t + 0.08, 0.55);
      [263, 400, 421, 474, 587, 845].forEach(f => { const o = ctx.createOscillator(); o.type = "square"; o.frequency.value = f * 1.6; o.connect(bp); o.start(t); o.stop(t + 2.6); });
      bp.connect(hp).connect(g).connect(out);
      noiseHit(t, out, { freq: 9000, peak: 0.05 * v, decay: 0.02, dur: 0.1 });   // the stick
    },
    // Hi-hat foot ("chick"): short, closed, a little lower than a stick hat
    chick(t, v, out) { noiseHit(t, out, { type: "bandpass", freq: 5200, q: 1.4, peak: 0.12 * v, a: 0.004, decay: 0.035, dur: 0.15 }); },
  };

  // ---------- Harmony ----------
  function chordAt(pos) { // the chord sounding at beat `pos` of the progression
    const P = PROGS[st.prog].chords;
    let acc = 0;
    for (let i = 0; i < P.length; i++) { if (pos < acc + P[i][2]) return { i, start: acc, c: P[i] }; acc += P[i][2]; }
    return { i: 0, start: 0, c: P[0] };
  }
  const progBeats = () => PROGS[st.prog].chords.reduce((a, c) => a + c[2], 0);
  const isMinor = () => st.key.endsWith("m");
  const tonic = () => PC[st.key.replace(/m$/, "")];
  // The chord actually played: its root pitch class and quality, in the current key and mode
  function spec(c) {
    if (!isMinor()) return { root: (tonic() + DEG[c[0]]) % 12, q: c[1] };
    return { root: (tonic() + MDEG[c[0]]) % 12, q: c[1] === "7" ? "7" : MQUAL[c[0]] };
  }
  const rootPc = c => spec(c).root;
  const chordName = c => { const x = spec(c); return NAMES[x.root] + QNAME[x.q]; };

  // Rhythm voicing: the four chord tones arranged near the previous chord (smooth voice leading), G3 to D5
  function voice4(c) {
    const x = spec(c), r = x.root, tones = QUAL[x.q].map(iv => (r + iv) % 12);
    let best = null, bestCost = Infinity;
    for (let inv = 0; inv < 4; inv++) {
      for (let base = 52; base <= 64; base++) {
        const v = []; let m = base;
        for (let j = 0; j < 4; j++) { const pc = tones[(inv + j) % 4]; while (((m % 12) + 12) % 12 !== pc) m++; v.push(m); m++; }
        if (v[0] < 55 || v[3] > 74) continue;
        const cost = voicing ? v.reduce((a, n, j) => a + Math.abs(n - voicing[j]), 0) : Math.abs(v[0] - 60);
        if (cost < bestCost) { bestCost = cost; best = v; }
      }
    }
    voicing = best;
    return best;
  }

  // Lead: a note near the last one, from the chord tones plus a few color tones
  function leadNote(c) {
    const x = spec(c), r = x.root, q = QUAL[x.q];
    // Chord tones twice as likely as color tones; dominants in minor keys stick to chord tones
    const colors = x.q === "7" && isMinor() ? [] : COLOR[x.q];
    const pcs = [...q, ...q, ...colors].map(iv => (r + iv) % 12);
    const opts = [];
    for (let m = 67; m <= 86; m++) if (pcs.includes(m % 12) && Math.abs(m - lastLead) <= 7 && m !== lastLead) opts.push(m);
    const n = opts.length ? pick(opts) : 72 + r % 12;
    lastLead = n;
    return n;
  }

  // ---------- Scheduler ----------
  // Every 25 ms, schedule any sixteenth notes that start in the next 150 ms
  function schedule() {
    const v = VIBES[st.vibe], spb = 60 / bpm(), sixteenth = spb / 4;
    while (nextTime < ctx.currentTime + 0.15) {
      playStep(nextTime, step, sixteenth, spb, v);
      nextTime += sixteenth; step++;
    }
  }

  function playStep(t, s, sx, spb, v) {
    const inBar = s % 16;
    if (s % 4 === 0) { // a new beat
      if (s > 0) chordPos += 1;
      if (chordPos >= progBeats()) chordPos = 0;
      // A progression change waits for the next bar so the switch lands on a downbeat
      if (pendingProg !== null && inBar === 0) { st.prog = pendingProg; pendingProg = null; chordPos = 0; }
    }
    const { i, start, c } = chordAt(chordPos), atChord = s % 4 === 0 && chordPos === start;
    const chordBeats = c[2], chordSecs = chordBeats * spb;
    const B = buses;

    if (atChord) {
      const notes = voice4(c), root = rootPc(c);
      if (chordCb) setTimeout(() => chordCb({ index: i, name: chordName(c), prog: st.prog }), Math.max(0, (t - ctx.currentTime) * 1000));
      if (v.pad) notes.forEach((n, j) => voice(t + j * 0.04, n, chordSecs + 0.3, v.pad, B.rhythm.in));
      if (v.ep) { // lo-fi electric piano: a rolled chord on the downbeat, a lighter one later in the bar
        notes.forEach((n, j) => voice(t + j * 0.025, n, spb * 2.5, v.ep, B.rhythm.in));
        if (chordBeats >= 8) notes.forEach((n, j) => voice(t + spb * 4 + spb * 0.5 + j * 0.02, n, spb * 2, { ...v.ep, peak: v.ep.peak * 0.6 }, B.rhythm.in));
      }
      const bassM = 36 + root + (root < 4 ? 12 : 0);   // E2 to D#3
      if (v.bass.pattern === "long") voice(t, bassM, chordSecs * 0.95, v.bass, B.bass.in);
      if (v.bass.pattern === "pulse") for (let b = 0; b < chordBeats; b += 2) voice(t + b * spb, b % 4 === 2 ? bassM + 7 : bassM, spb * 1.6, v.bass, B.bass.in);
      if (v.bass.pattern === "lofi") { voice(t, bassM, spb * 2.6, v.bass, B.bass.in); if (chordBeats >= 4) voice(t + spb * 3.5, bassM + (Math.random() < 0.5 ? 7 : 12), spb * 0.4, v.bass, B.bass.in); if (chordBeats >= 8) voice(t + spb * 4, bassM, spb * 3, v.bass, B.bass.in); }
      if (v.bass.pattern === "eighths") for (let e = 0; e < chordBeats * 2; e++) voice(t + e * spb / 2, e % 8 === 7 ? bassM + 12 : bassM, spb * 0.42, { ...v.bass, peak: v.bass.peak * (e % 2 ? 0.7 : 1) }, B.bass.in);
    }

    // Arpeggio (console, sunrise): walks up and down the current voicing
    if (v.arp && voicing && s % v.arp.every === 0) {
      const seq = [0, 1, 2, 3, 2, 1], n = voicing[seq[(s / v.arp.every) % seq.length]] + 12;
      voice(t, n, sx * v.arp.every * 0.9, v.arp, B.rhythm.in);
    }

    // Lead: improvises, more often on strong beats, never overlapping itself
    if (t >= leadUntil) {
      const weight = s % 4 === 0 ? 2.2 : s % 2 === 0 ? 1 : 0.3;
      if (Math.random() < v.lead.density * weight) {
        const steps = Math.round(rnd(v.lead.len[0], v.lead.len[1]));
        voice(t, leadNote(c), steps * sx, v.lead, B.lead.in);
        leadUntil = t + steps * sx + (Math.random() < 0.5 ? spb * rnd(1, 4) : 0);
      }
    }

    // Drums: always scheduled into a gate that fades in and out, so toggling never cuts a beat in half
    const P = PATTERNS[st.pattern];
    Object.entries(P.parts).forEach(([inst, pat]) => {
      const ch = pat[inBar];
      if (ch && ch !== ".") DRUM[inst](t, +ch / 9, B.dTone);
    });
  }

  // Change one setting, e.g. tune("vibes", "lofi", ["bass", "lp"], 700). Anything unknown or malformed is
  // ignored, and numbers are held inside RANGE, so a bad saved value can't break the music.
  function tune(table, id, path, value) {
    let obj = Object.hasOwn(TABLES, table) && Object.hasOwn(TABLES[table], id) ? TABLES[table][id] : null;
    for (const k of path.slice(0, -1)) obj = obj && Object.hasOwn(obj, k) ? obj[k] : null;
    const key = String(path[path.length - 1]);
    if (!obj) return false;
    if (table === "drums") {
      if (path.length !== 2 || path[0] !== "parts" || !Object.hasOwn(DRUM, key) || !/^[.1-9]{16}$/.test(value)) return false;
    } else {
      if (!Object.hasOwn(obj, key)) return false;
      const group = String(path[path.length - 2]);
      if (table === "progs") {
        if (path[0] !== "chords" || path.length !== 3 || !(key === "0" ? Object.hasOwn(DEG, value) : key === "1" && Object.hasOwn(QUAL, value))) return false;
      } else if (path[path.length - 3] === "waves" && key === "0") { if (!WAVES.includes(value)) return false; }
      else if (key === "pattern") { if (!BASS.includes(value)) return false; }
      else if (key === "every") { value = +value; if (!EVERY.includes(value)) return false; }
      else {
        const name = path[path.length - 3] === "waves" ? (key === "1" ? "cents" : "level") : group === "len" ? "len" : key;
        if (!Object.hasOwn(RANGE, name) || typeof obj[key] !== "number" || !Number.isFinite(+value)) return false;
        value = Math.max(RANGE[name][0], Math.min(RANGE[name][1], +value));
      }
    }
    obj[key] = value;
    if (table === "vibes") applyVibe(false);
    return true;
  }
  // Put one vibe, drum pattern or progression back to how it shipped
  function reset(table, id) {
    TABLES[table][id] = copy(DEFAULTS[table][id]);
    if (table === "vibes") applyVibe(false);
  }

  // ---------- Public API ----------
  function start() {
    if (!ctx) build();
    if (ctx.state === "suspended") ctx.resume();
    if (playing) return;
    playing = true;
    nextTime = ctx.currentTime + 0.1; step = 0; chordPos = 0; voicing = null; leadUntil = 0;
    buses.master.gain.cancelScheduledValues(ctx.currentTime);
    buses.master.gain.setTargetAtTime(0.85, ctx.currentTime, 1.2);
    buses.dGate.gain.setTargetAtTime(st.drums ? 1 : 0, ctx.currentTime, 0.3);
    clearInterval(timer);   // a quick Stop then Play must not leave two schedulers running
    timer = setInterval(schedule, 25);
  }
  function stop() {
    if (!ctx || !playing) return;
    playing = false;
    buses.master.gain.cancelScheduledValues(ctx.currentTime);
    buses.master.gain.setTargetAtTime(0, ctx.currentTime, 0.6);
    const t = timer; setTimeout(() => { if (!playing) clearInterval(t); }, 2500);
  }
  function set(o) {
    if (o.key && (KEYS.includes(o.key) || MINOR_KEYS.includes(o.key))) { st.key = o.key; voicing = null; }
    if (o.prog !== undefined && PROGS[o.prog]) { if (playing && o.prog !== st.prog) pendingProg = o.prog; else st.prog = o.prog; }
    if (o.vibe && VIBES[o.vibe]) { st.vibe = o.vibe; applyVibe(false); }
    if (o.pattern !== undefined && PATTERNS[o.pattern]) st.pattern = o.pattern;
    if (o.bpm !== undefined && +o.bpm > 0) { st.bpm = Math.max(40, Math.min(100, Math.round(+o.bpm))); applyVibe(false); }
    if (o.drums !== undefined) { st.drums = !!o.drums; if (ctx) buses.dGate.gain.setTargetAtTime(st.drums ? 1 : 0, ctx.currentTime, st.drums ? 0.6 : 0.4); }
    if (o.vol) Object.keys(o.vol).forEach(k => { if (k in st.vol) { st.vol[k] = +o.vol[k]; if (ctx) buses[k].in.gain.setTargetAtTime(st.vol[k], ctx.currentTime, 0.05); } });
  }
  return {
    KEYS, MINOR_KEYS, PROGS, PATTERNS, chordNames: (key, prog) => { const k = st.key; st.key = key; const out = PROGS[prog].chords.map(chordName); st.key = k; return out; }, VIBES: Object.keys(VIBES), state: st,
    start, stop, set,
    lab: { tables: TABLES, tune, reset, RANGE, WAVES, BASS, EVERY, DRUMS: Object.keys(DRUM), DEGREES: Object.keys(DEG), QUALITIES: Object.keys(QUAL) },
    isPlaying: () => playing,
    onChord(fn) { chordCb = fn; },
  };
})();
