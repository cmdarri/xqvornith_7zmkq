/* Outfit switching for models/couple_studio_outfits.glb (three.js).
 *
 *   const outfits = Outfits.attach(gltf.scene);             // call once after loading; both start in "classic"
 *   outfits.set('wife', 'granny');                          // any time, including while a clip is playing
 *   outfits.set('husband', 'parka');
 *
 * Switch by video time (safe to call every frame, also when scrubbing backwards):
 *   const cue = outfits.timeline([
 *     {t: 0,    husband: 'classic', wife: 'classic'},
 *     {t: 12.5, wife: 'granny'},
 *     {t: 21,   husband: 'parka'},
 *   ]);
 *   cue(currentTimeInSeconds);
 *
 * Every outfit is animated by the same clips all the time, so switching only toggles visibility.
 */
(function (global) {
  function attach(root, initial) {
    const groups = {}, current = {};
    root.traverse(o => {
      const u = o.userData;
      if (u && u.outfit_id && u.outfit_character) (groups[u.outfit_character] = groups[u.outfit_character] || {})[u.outfit_id] = o;
    });
    function set(who, id) {
      const g = groups[who];
      if (!g || !g[id]) throw new Error('No outfit "' + id + '" for "' + who + '"');
      for (const k in g) g[k].visible = k === id;
      current[who] = id;
    }
    function options() {
      const out = {};
      for (const who in groups) out[who] = Object.keys(groups[who]);
      return out;
    }
    function timeline(cues) {
      const sorted = cues.slice().sort((a, b) => a.t - b.t);
      return function (t) {
        const want = {};
        for (const who in groups) want[who] = 'classic';
        for (const c of sorted) {
          if (c.t > t) break;
          for (const who in groups) if (c[who]) want[who] = c[who];
        }
        for (const who in want) if (current[who] !== want[who]) set(who, want[who]);
      };
    }
    for (const who in groups) set(who, (initial && initial[who]) || 'classic');
    return { set, options, timeline, current: () => Object.assign({}, current) };
  }
  global.Outfits = { attach };
})(typeof window !== 'undefined' ? window : globalThis);
