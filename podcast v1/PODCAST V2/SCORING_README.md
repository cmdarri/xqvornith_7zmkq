# Podcast room v2 - score paddles, logos, paper

File: `podcast_room_v2.glb`   (rebuild script: `build2.mjs`, needs `npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions three`)

## Clips (play with a three.js AnimationMixer)
| clip | who | what |
|---|---|---|
| `ShowScore_Judge_1` .. `_5` | judges, left->right | pull paddle out at hip, raise, hold, lower, put away (6.4 s) |
| `ShowScore_Host` | old man | same, while his left hand keeps holding the paper (8.04 s loop) |
| `SitIdle_Paper_Center`, `SitTalk_Paper_Center`, `SitRead_Paper_Center` | old man | paper clips from `models/Narator studio ... v6.glb` |

## Changing a score (1-10)
Every paddle is a node `Paddle_<Judge_N|Host>` under that character's `RightHand`.
Its face material uses one 4x3 atlas (`score_atlas`) through KHR_texture_transform.
```js
function setScore(root, who, s){            // who = 'Judge_1' ... 'Judge_5' | 'Host'
  const n = root.getObjectByName('Paddle_' + who);
  n.traverse(o => { if (o.material && o.material.map && o.material.name.startsWith('paddle_face')) {
    o.material.map.offset.set(((s-1)%4)/4, 1 - (Math.floor((s-1)/4)+1)/3);   // three.js flips V
    o.material.map.repeat.set(1/4, 1/3); o.material.map.needsUpdate = true; } });
}
```
Defaults: Judge_1 8, Judge_2 9, Judge_3 9, Judge_4 7, Judge_5 8, Host 10.

## Badges
Judge_1 ChatGPT, Judge_2 Gemini, Judge_3 Claude, Judge_4 DeepSeek, Judge_5 purple logo; guests ChatGPT + Claude.
Logo PNGs: `badges_new/`.
