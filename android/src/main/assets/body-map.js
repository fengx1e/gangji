'use strict';

/*
 * Muscle map drawing for the summary page (SVG) and the share image (Canvas).
 * Colors always come from the theme's CSS variables; nothing here is hard-coded.
 */
(function () {
  const PATHS = window.GANGJI_BODY_PATHS || {};
  // Crop boxes around each figure inside the source artboards: [x, y, width, height].
  const VIEW = {
    male: { front: [110, 40, 504, 1380], back: [834, 40, 504, 1380] },
    female: { front: [40, 0, 620, 1480], back: [800, 0, 690, 1448] }
  };
  const NEUTRAL = { head: true, hair: true };
  const OPACITY = [0, 0.3, 0.52, 0.76, 1];
  const NAMES = {
    chest: '胸', obliques: '腹斜肌', abs: '腹肌', biceps: '肱二头', triceps: '肱三头', neck: '颈部',
    trapezius: '斜方肌', deltoids: '肩', adductors: '内收肌', quadriceps: '股四头', knees: '膝',
    tibialis: '胫骨前肌', calves: '小腿', forearm: '前臂', hands: '手', ankles: '踝', feet: '足',
    'upper-back': '上背', 'lower-back': '下背', gluteal: '臀', hamstring: '腘绳肌'
  };

  function sexOf(sex) { return sex === 'female' ? 'female' : 'male'; }

  /** Inline SVG; fills use classes styled from theme variables in insights.css. */
  function svg(sex, side, levels, label) {
    const s = sexOf(sex), parts = (PATHS[s] && PATHS[s][side]) || [], box = VIEW[s][side];
    let body = '';
    for (const [slug, d] of parts) {
      const cls = NEUTRAL[slug] ? 'bm-neutral' : 'bm-l' + ((levels && levels[slug]) || 0);
      body += '<path class="' + cls + '" d="' + d + '"/>';
    }
    return '<svg class="body-map" viewBox="' + box.join(' ') + '" role="img" aria-label="' + (label || '') + '">' + body + '</svg>';
  }

  /** Same body geometry as the summary. Each named muscle is one target, including both sides. */
  function interactive(sex, side, states, selected, rehearsal=false) {
    const s = sexOf(sex), box = VIEW[s][side];
    const paths = (PATHS[s]?.[side] || []).map(([k,d])=>{
      if (!Object.hasOwn(states,k)) return '<path class="rm-neutral" d="'+d+'"/>';
      const state=states[k], active=k===selected;
      return '<path class="rm-region rm-'+state.level+(active?' rm-selected':'')+'" '+(rehearsal?'data-try':'data-tool')+'="muscle" data-ref="'+k+
        '" role="button" aria-label="'+NAMES[k]+'，'+state.label+'" aria-pressed="'+active+'" tabindex="0" d="'+d+'"/>';
    });
    return '<svg class="rm-body" viewBox="'+box.join(' ')+'" role="group" aria-label="'+(side==='front'?'正面':'背面')+'肌群">'+paths.join('')+'</svg>';
  }

  /** Reads a theme variable from :root. */
  function token(name) {
    return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  }

  /** Draws one figure into a Canvas box (x, y, height); returns the drawn width. */
  function draw(ctx, sex, side, levels, x, y, height, colors) {
    const s = sexOf(sex), parts = (PATHS[s] && PATHS[s][side]) || [], box = VIEW[s][side];
    const scale = height / box[3];
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    ctx.translate(-box[0], -box[1]);
    ctx.lineJoin = 'round';
    ctx.lineWidth = 5;
    ctx.strokeStyle = colors.stroke;
    for (const [slug, d] of parts) {
      const path = new Path2D(d);
      const level = NEUTRAL[slug] ? -1 : (levels && levels[slug]) || 0;
      ctx.globalAlpha = 1;
      ctx.fillStyle = level < 0 ? colors.neutral : colors.base;
      ctx.fill(path);
      if (level >= 0 && colors.tint) {
        // Same as --map-base in insights.css: the base color with 15 % of the secondary text color.
        ctx.globalAlpha = 0.15;
        ctx.fillStyle = colors.tint;
        ctx.fill(path);
        ctx.globalAlpha = 1;
      }
      if (level > 0) {
        ctx.globalAlpha = OPACITY[level];
        ctx.fillStyle = colors.accent;
        ctx.fill(path);
        ctx.globalAlpha = 1;
      }
      ctx.stroke(path);
    }
    ctx.restore();
    return box[2] * scale;
  }

  function width(sex, side, height) {
    const box = VIEW[sexOf(sex)][side];
    return box[2] * height / box[3];
  }

  window.GangjiBody = { svg, interactive, draw, width, token, NAMES, OPACITY };
})();
