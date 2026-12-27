/* LowPoly Lab front-end — vanilla JS + WebGL, no dependencies, no build step. */
'use strict';

(() => {
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const MAX_SEED = 2147483647;
  const REDUCE_MOTION = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)').matches : false;
  const numberFormatter = new Intl.NumberFormat('en-US');

  const RECIPE_ICONS = {
    crystal_cluster:
      '<path d="M12 2.5 16.5 8 14 21H9.5L7.5 8Z"/><path d="M12 2.5 10 8l-.5 13M10 8h6.5M7.5 8 16.5 8"/><path d="m4.5 10 2.7 1.8-1 8.2H3.8Z"/><path d="m19.7 10.5-2.7 1.5.4 8h2.3Z"/>',
    pine_tree:
      '<path d="M12 2.5 7.2 9h2.4L5.8 14.5h3L4.8 19h14.4l-4-4.5h3L14.4 9h2.4Z"/><path d="M12 19v3m-2.4-1.4L12 22l2.4-1.4"/>',
    mossy_rock:
      '<path d="m3.8 16.2 1.4-6.2L9.6 6l5.7 1 4.9 5-1.5 5-4.5 2.8H7.5Z"/><path d="m7.3 9.8 3.4 1.5 2.2-3M10.7 11.3l1.4 5.3M12.1 16.6 8.7 19m4.7-2.4 3.8-2.5"/><circle cx="6.3" cy="15.6" r=".7" fill="currentColor" stroke="none"/><circle cx="16.8" cy="11.6" r=".6" fill="currentColor" stroke="none"/>',
    mushroom:
      '<path d="M3.8 11c.5-4.3 3.8-7.2 8.2-7.2s7.7 2.9 8.2 7.2Z"/><path d="M8.5 11v6.4c0 2 1.6 3.6 3.5 3.6s3.5-1.6 3.5-3.6V11"/><circle cx="9.3" cy="8.2" r=".8" fill="currentColor" stroke="none"/><circle cx="14.6" cy="7.3" r=".95" fill="currentColor" stroke="none"/><path d="M9.7 17.6c1.4.5 3.2.5 4.6 0"/>',
    sword:
      '<path d="M14.4 2.5 21 4.2l-1.6 6.6L10 20l-3-3Z"/><path d="M11.4 11.5 13 13M4.2 13.7l6.1 6.1M8.2 15.8 4 20l.2.2L8.5 16"/>',
    shield:
      '<path d="M12 2.5 20 5.5v6.2c0 4.3-3.2 7.8-8 9.8-4.8-2-8-5.5-8-9.8V5.5Z"/><path d="M12 6.2v12.4M7.3 10.5h9.4"/><circle cx="12" cy="10.5" r="1.5" fill="currentColor" stroke="none"/>',
    chest:
      '<path d="M3.5 10.2 5 6.4h14l1.5 3.8v8.3h-17Z"/><path d="M3.5 10.2h17M8.7 10.2v8.3M15.3 10.2v8.3M12 10.2v3.3m-1 0h2v2.3h-2Z"/>',
    barrel:
      '<path d="M8 3.5h8c4 5 4 12 0 17H8c-4-5-4-12 0-17Z"/><path d="M6.2 7.5h11.6M4.9 12h14.2M6.2 16.5h11.6M12 9.5v5"/>',
    potion:
      '<path d="M9.5 3h5M10.5 3v4.2L6.7 12a5.3 5.3 0 1 0 10.6 0l-3.8-4.8V3"/><path d="M8.4 15.3c1.2-1 2.5-.7 3.4 0 .9.8 2.3.8 3.7 0"/><circle cx="10" cy="12.4" r=".65" fill="currentColor" stroke="none"/>',
    turret:
      '<path d="M4.3 21h15.4l-2.1-4.3H6.4Z"/><rect x="7.2" y="8.2" width="8.3" height="6.2" rx="1"/><path d="M15.5 10.1h4.8v2h-4.8M7.2 12.8v3.9M15.5 12.8v3.9M11.3 8.2V5"/><circle cx="11.3" cy="11.2" r="1.25"/><path d="M11.3 5 10 3"/>',
  };

  const state = {
    prompt: '',
    seed: 7,
    recipe: 'auto',
    palette: 'auto',
    detail: 'medium',
    size: 1.0,
  };

  const els = {};
  let catalog = null;
  let recipeById = new Map();
  let paletteById = new Map();
  let current = null;
  let viewer = null;
  let loadSeq = 0;
  let genAbort = null;
  let loadingTimer = 0;
  let debounceTimer = 0;
  let toastTimer = 0;
  let isGenerating = false;
  let packBusy = false;

  function esc(value) {
    return String(value).replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
  }

  function iconSvg(id) {
    return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${RECIPE_ICONS[id] || ''}</svg>`;
  }

  function formatInt(value) {
    return numberFormatter.format(Math.round(Number(value) || 0));
  }

  function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(bytes < 10240 ? 1 : 0)} KB`;
    return `${(bytes / 1048576).toFixed(2)} MB`;
  }

  function formatDims(dimensions) {
    return dimensions.map((value) => Number(value).toFixed(2)).join(' × ');
  }

  function showToast(message, isError = false) {
    window.clearTimeout(toastTimer);
    els.toast.textContent = message;
    els.toast.classList.toggle('is-error', isError);
    els.toast.classList.add('is-visible');
    toastTimer = window.setTimeout(() => els.toast.classList.remove('is-visible'), 3600);
  }

  function setFormNote(message) {
    if (!message) {
      els.formNote.hidden = true;
      els.formNote.textContent = '';
      return;
    }
    els.formNote.hidden = false;
    els.formNote.textContent = message;
  }

  function updateGlStatus(kind, text) {
    els.glStatus.classList.remove('is-ok', 'is-error', 'is-warn');
    if (kind === 'ok') els.glStatus.classList.add('is-ok');
    if (kind === 'error') els.glStatus.classList.add('is-error');
    if (kind === 'warn') els.glStatus.classList.add('is-warn');
    els.glStatus.lastChild.textContent = ` ${text}`;
  }

  function updatePromptCount() {
    const length = els.prompt.value.length;
    els.charCount.textContent = `${length} / 600`;
  }

  function updateRangeFill() {
    const value = Number(els.size.value);
    const percent = ((value - 0.5) / 1.5) * 100;
    els.size.style.setProperty('--pct', `${percent.toFixed(2)}%`);
    els.sizeOutput.textContent = `× ${value.toFixed(2)}`;
  }

  function refreshAutoButtons() {
    const recipeAuto = state.recipe === 'auto';
    els.autoRecipe.classList.toggle('is-on', recipeAuto);
    els.autoRecipe.textContent = recipeAuto ? '自动识别' : '切回自动';
    els.autoRecipe.setAttribute('aria-pressed', recipeAuto ? 'true' : 'false');
    els.autoRecipe.title = recipeAuto
      ? `当前由提示词自动识别配方${current ? `：${current.manifest.recipe_name}` : ''}`
      : '当前已手动锁定配方；点击切回自动识别';

    const paletteAuto = state.palette === 'auto';
    els.autoPalette.classList.toggle('is-on', paletteAuto);
    els.autoPalette.textContent = paletteAuto ? '自动识别' : '切回自动';
    els.autoPalette.setAttribute('aria-pressed', paletteAuto ? 'true' : 'false');
    els.autoPalette.title = paletteAuto
      ? `当前由提示词自动识别配色${current ? `：${current.manifest.palette.name}` : ''}`
      : '当前已手动锁定配色；点击切回自动识别';
  }

  function refreshSelections() {
    const prompt = els.prompt ? els.prompt.value.trim() : state.prompt;
    const promptMatches = !!(current && current.manifest.prompt === prompt);
    const effectiveRecipe = state.recipe !== 'auto' ? state.recipe : (promptMatches ? current.manifest.recipe : null);
    const effectivePalette = state.palette !== 'auto' ? state.palette : (promptMatches ? current.manifest.palette.id : null);

    $$('[data-recipe]').forEach((el) => {
      const active = el.dataset.recipe === effectiveRecipe;
      el.classList.toggle('is-active', active);
      if (el.classList.contains('recipe-chip')) el.setAttribute('aria-pressed', active ? 'true' : 'false');
      if (el.classList.contains('recipe-card')) el.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
    $$('.palette-btn').forEach((el) => {
      const active = el.dataset.palette === effectivePalette;
      el.classList.toggle('is-active', active);
      el.setAttribute('aria-checked', active ? 'true' : 'false');
    });
    $$('#detail-control button').forEach((el) => {
      const active = el.dataset.detail === state.detail;
      el.classList.toggle('is-active', active);
      el.setAttribute('aria-checked', active ? 'true' : 'false');
    });

    if (effectivePalette && paletteById.has(effectivePalette)) {
      els.paletteDesc.textContent = paletteById.get(effectivePalette).description;
    } else if (state.palette === 'auto') {
      els.paletteDesc.textContent = '由提示词自动识别配色；也可以点选上方色板覆盖。';
    } else {
      els.paletteDesc.textContent = '已手动选择配色。';
    }
    refreshAutoButtons();
  }

  function syncControlsFromState() {
    els.prompt.value = state.prompt;
    els.seed.value = String(state.seed);
    els.seed.classList.remove('is-invalid');
    els.size.value = String(state.size);
    updatePromptCount();
    updateRangeFill();
    refreshSelections();
  }

  function populateFromCatalog() {
    recipeById = new Map(catalog.recipes.map((recipe) => [recipe.id, recipe]));
    paletteById = new Map(catalog.palettes.map((palette) => [palette.id, palette]));
    els.recipeCountLabel.textContent = `${catalog.recipes.length} RECIPES`;

    els.recipeChips.innerHTML = catalog.recipes.map((recipe, index) => {
      const category = recipe.category.includes('/') ? recipe.category.split('/').pop().trim() : recipe.name_en;
      return `<button type="button" class="recipe-chip" data-recipe="${esc(recipe.id)}" aria-pressed="false" title="${esc(recipe.description)}">
        <span class="chip-icon">${iconSvg(recipe.id)}</span>
        <span class="chip-text"><strong>${esc(recipe.name)}</strong><small>${esc(category)}</small></span>
      </button>`;
    }).join('');

    els.recipeGrid.innerHTML = catalog.recipes.map((recipe, index) => {
      const tags = recipe.tags.slice(0, 2).map((tag) => `#${esc(tag)}`).join(' ');
      return `<button type="button" class="recipe-card" data-recipe="${esc(recipe.id)}" aria-pressed="false" aria-label="载入「${esc(recipe.name)}」示例提示词并生成">
        <span class="card-top">
          <span class="card-icon">${iconSvg(recipe.id)}</span>
          <span class="card-index">${String(index + 1).padStart(2, '0')}</span>
        </span>
        <span class="card-title">${esc(recipe.name)}</span>
        <span class="card-en">${esc(recipe.name_en)}</span>
        <span class="card-desc">${esc(recipe.description)}</span>
        <span class="card-foot">
          <span class="card-tags">${tags}</span>
          <span class="card-arrow"><svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M3.5 8h9m0 0L9 4.5M12.5 8 9 11.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg></span>
        </span>
      </button>`;
    }).join('');

    els.quickPrompts.innerHTML = catalog.quick_prompts.map((item, index) =>
      `<button type="button" class="quick-chip" data-quick="${index}" title="${esc(item.prompt)}">${esc(item.label)}</button>`
    ).join('');

    els.detailControl.innerHTML = catalog.details.map((detail) =>
      `<button type="button" role="radio" aria-checked="false" data-detail="${esc(detail.id)}" title="${esc(detail.description)}">${esc(detail.name)}</button>`
    ).join('');

    els.paletteOptions.innerHTML = catalog.palettes.map((palette) => {
      const swatches = ['primary', 'secondary', 'accent', 'glow'].map((role) =>
        `<i style="background:${esc(palette.colors[role])}"></i>`
      ).join('');
      return `<button type="button" class="palette-btn" role="radio" aria-checked="false" data-palette="${esc(palette.id)}" title="${esc(palette.name)} · ${esc(palette.description)}">
        <span class="swatch" aria-hidden="true">${swatches}</span>
        <span class="palette-name">${esc(palette.name)}</span>
      </button>`;
    }).join('');
  }

  function restoreStateFromQuery() {
    const params = new URLSearchParams(window.location.search);
    const validRecipe = (value) => value === 'auto' || recipeById.has(value);
    const validPalette = (value) => value === 'auto' || paletteById.has(value);
    const recipeParam = params.get('recipe');
    const paletteParam = params.get('palette');
    const detailParam = params.get('detail');
    const seedParam = params.get('seed');
    const sizeParam = params.get('size');
    const promptParam = params.get('prompt');
    const seedNumber = seedParam === null || seedParam === '' ? NaN : Number(seedParam);
    const sizeNumber = sizeParam === null || sizeParam === '' ? NaN : Number(sizeParam);

    state.prompt = promptParam && promptParam.trim() ? promptParam.trim().slice(0, 600) : catalog.recipes[0].example_prompt;
    state.seed = Number.isInteger(seedNumber) && seedNumber >= 0 && seedNumber <= MAX_SEED ? seedNumber : 7;
    state.recipe = validRecipe(recipeParam || 'auto') ? (recipeParam || 'auto') : 'auto';
    state.palette = validPalette(paletteParam || 'auto') ? (paletteParam || 'auto') : 'auto';
    state.detail = catalog.details.some((item) => item.id === detailParam) ? detailParam : 'medium';
    state.size = Number.isFinite(sizeNumber) && sizeNumber >= 0.5 && sizeNumber <= 2.0
      ? Math.round(sizeNumber * 20) / 20
      : 1.0;
  }

  function requestPayload() {
    const payload = {
      prompt: state.prompt,
      seed: state.seed,
      detail: state.detail,
      size: state.size,
    };
    if (state.recipe !== 'auto') payload.recipe = state.recipe;
    if (state.palette !== 'auto') payload.palette = state.palette;
    return payload;
  }

  function setGenerating(flag) {
    isGenerating = flag;
    els.generateBtn.disabled = flag;
    els.generateBtn.classList.toggle('is-loading', flag);
    els.generateLabel.textContent = flag ? '正在锻造…' : '生成资产';
    els.viewport.setAttribute('aria-busy', flag ? 'true' : 'false');
    window.clearTimeout(loadingTimer);
    if (flag) {
      loadingTimer = window.setTimeout(() => {
        if (isGenerating) els.stageLoading.hidden = false;
      }, 150);
    } else {
      els.stageLoading.hidden = true;
    }
  }

  function validateSeed({ focus = false } = {}) {
    const raw = els.seed.value.trim();
    const value = Number(raw);
    const valid = raw !== '' && Number.isInteger(value) && value >= 0 && value <= MAX_SEED;
    els.seed.classList.toggle('is-invalid', !valid);
    if (!valid && focus) {
      els.seed.focus();
      els.seed.select();
    }
    return valid ? value : null;
  }

  function scheduleGenerate(delay = 160) {
    window.clearTimeout(debounceTimer);
    debounceTimer = window.setTimeout(() => {
      generateNow();
    }, delay);
  }

  function selectRecipePreset(recipeId, { fromLibrary = false } = {}) {
    const recipe = recipeById.get(recipeId);
    if (!recipe) return;
    window.clearTimeout(debounceTimer);
    state.recipe = recipeId;
    state.palette = 'auto';
    state.prompt = recipe.example_prompt;
    els.prompt.value = recipe.example_prompt;
    setFormNote('');
    updatePromptCount();
    refreshSelections();
    if (fromLibrary) {
      els.studio.scrollIntoView({ behavior: REDUCE_MOTION ? 'auto' : 'smooth', block: 'start' });
    }
    generateNow();
  }

  function selectPromptPreset(prompt) {
    window.clearTimeout(debounceTimer);
    state.recipe = 'auto';
    state.palette = 'auto';
    state.prompt = prompt;
    els.prompt.value = prompt;
    setFormNote('');
    updatePromptCount();
    refreshSelections();
    generateNow();
  }

  function randomSeed() {
    let value = 7;
    if (window.crypto && window.crypto.getRandomValues) {
      const buffer = new Uint32Array(1);
      window.crypto.getRandomValues(buffer);
      value = buffer[0] % 1000000;
    } else {
      value = Math.floor(Math.random() * 1000000);
    }
    if (value === state.seed) value = (value + 1) % 1000000;
    return value;
  }

  async function generateNow() {
    window.clearTimeout(debounceTimer);
    const prompt = els.prompt.value.trim();
    if (!prompt) {
      setFormNote('请先输入一句资产描述，或点击上方的一键示例。');
      els.prompt.focus();
      return;
    }
    const seed = validateSeed();
    if (seed === null) {
      setFormNote('种子必须是 0 到 2147483647 之间的整数。');
      showToast('种子必须是 0–2147483647 的整数', true);
      return;
    }
    state.prompt = prompt;
    state.seed = seed;
    state.size = Math.round(Number(els.size.value) * 100) / 100;
    setFormNote('');

    const seq = ++loadSeq;
    if (genAbort) genAbort.abort();
    genAbort = new AbortController();
    setGenerating(true);
    try {
      const response = await fetch('/api/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(requestPayload()),
        signal: genAbort.signal,
      });
      let data = null;
      try {
        data = await response.json();
      } catch (parseError) {
        throw new Error(`服务返回了无法解析的响应（HTTP ${response.status}）`);
      }
      if (!response.ok || !data || !data.ok) {
        throw new Error((data && data.error) || `生成失败（HTTP ${response.status}）`);
      }
      if (seq !== loadSeq) return;
      applyGenerated(data);
    } catch (error) {
      if (error && error.name === 'AbortError') return;
      if (seq !== loadSeq) return;
      const message = error && error.message ? error.message : '生成失败，请检查本地服务是否仍在运行。';
      setFormNote(message);
      showToast(message, true);
      updateGlStatus('error', '生成失败 · 请查看提示');
    } finally {
      if (seq === loadSeq) setGenerating(false);
    }
  }

  function applyGenerated(data) {
    const manifest = data.manifest;
    const bytes = base64ToBytes(data.files.glb_base64);
    if (bytes.length !== data.files.sizes.glb) {
      throw new Error('GLB 数据长度与接口声明不一致');
    }
    const parsed = parseGLB(bytes.buffer);
    if (parsed.triangleCount !== manifest.stats.triangles) {
      throw new Error('GLB 三角面数与 manifest 不一致');
    }
    if (parsed.vertexCount !== manifest.stats.vertices) {
      throw new Error('GLB 顶点数与 manifest 不一致');
    }

    let rendered = false;
    if (viewer && viewer.available) {
      rendered = viewer.setModel(parsed, manifest);
    }
    current = {
      manifest,
      intent: data.intent,
      parsed,
      bytes,
      files: data.files,
    };
    updateStageInfo(manifest, rendered);
    updateStats(manifest);
    updateDownloads(data.files, manifest);
    refreshSelections();
    document.body.classList.add('has-asset');
    if (rendered) {
      updateGlStatus('ok', 'GLB 已解析 · WebGL 渲染中');
    } else if (viewer && !viewer.available) {
      updateGlStatus('warn', 'GLB 已校验 · WebGL 不可用');
    } else {
      updateGlStatus('warn', 'GLB 已校验 · 预览失败');
    }
    document.title = `${manifest.name} · ${manifest.palette.name} — LowPoly Lab`;
    writeUrlToLocation(manifest);
  }

  function updateStageInfo(manifest, rendered) {
    const primaryWord = String(manifest.name_en || manifest.name).split(/\s+/)[0].toUpperCase();
    els.stageWatermark.textContent = primaryWord;
    els.stageId.textContent = rendered ? 'GLB 2.0 · WEBGL' : 'GLB 2.0';
    els.stageCode.textContent = `${manifest.name_en} // ${manifest.palette.name_en}`;
    els.modelName.textContent = manifest.name;
    els.canvas.setAttribute(
      'aria-label',
      `${manifest.name} 的交互式 3D 预览：${manifest.stats.triangles} 个三角面，配色 ${manifest.palette.name}。${rendered ? '可拖拽旋转，滚轮缩放。' : '当前 WebGL 不可用，文件下载仍可使用。'}`
    );
    const tags = [
      { text: manifest.palette.name, lime: true },
      { text: `${manifest.options.detail_label} LOD` },
      { text: `SEED #${String(manifest.seed).padStart(2, '0')}` },
      { text: `${manifest.stats.materials} MATS` },
      { text: 'GLB 2.0' },
    ];
    els.stageTags.replaceChildren(...tags.map((tag) => {
      const span = document.createElement('span');
      span.className = `stage-tag${tag.lime ? ' is-lime' : ''}`;
      span.textContent = tag.text;
      return span;
    }));
  }

  function updateStats(manifest) {
    const stats = manifest.stats;
    els.statTris.textContent = formatInt(stats.triangles);
    els.statVerts.textContent = formatInt(stats.vertices);
    els.statDims.textContent = formatDims(manifest.bounds.dimensions);
    els.statDims.title = `X ${manifest.bounds.dimensions[0]} × Y ${manifest.bounds.dimensions[1]} × Z ${manifest.bounds.dimensions[2]}`;
    els.statMats.textContent = `${stats.materials} 种`;
    const colliderType = manifest.collider.type;
    const colliderLabel = colliderType === 'box' ? 'box 包围盒' : colliderType === 'sphere' ? 'sphere 包围球' : 'convex 凸包';
    els.statCollider.textContent = `${colliderLabel} · 碰撞建议`;
    els.downloadId.textContent = manifest.id;
    els.downloadId.title = manifest.id;
  }

  function updateDownloads(files, manifest) {
    const seed = manifest.seed;
    const packAllowed = seed + 2 <= MAX_SEED;
    $$('[data-download]').forEach((button) => {
      const type = button.dataset.download;
      if (type === 'pack') {
        button.disabled = !packAllowed;
        button.title = packAllowed
          ? `用种子 ${seed}、${seed + 1}、${seed + 2} 各生成一套资产并打包为 ZIP`
          : '种子接近上限，无法生成相邻 3 个种子的合集';
        return;
      }
      button.disabled = false;
      if (type === 'glb') button.title = `下载 ${files.names.glb}（${formatBytes(files.sizes.glb)}）`;
      if (type === 'obj') button.title = `下载 ${files.names.obj}（${formatBytes(files.sizes.obj)}）`;
      if (type === 'mtl') button.title = `下载 ${files.names.mtl}（${formatBytes(files.sizes.mtl)}）`;
      if (type === 'manifest') button.title = `下载 ${files.names.manifest}（${formatBytes(files.sizes.manifest)}）`;
    });
    els.sizeGlb.textContent = `.glb · ${formatBytes(files.sizes.glb)}`;
    els.sizeObj.textContent = `.obj · ${formatBytes(files.sizes.obj)}`;
    els.sizeMtl.textContent = `.mtl · ${formatBytes(files.sizes.mtl)}`;
    els.sizeManifest.textContent = `.json · ${formatBytes(files.sizes.manifest)}`;
  }

  function writeUrlToLocation(manifest) {
    const params = new URLSearchParams();
    params.set('prompt', manifest.prompt);
    params.set('recipe', manifest.recipe);
    params.set('palette', manifest.palette.id);
    params.set('detail', manifest.options.detail);
    params.set('size', String(manifest.options.size));
    params.set('seed', String(manifest.seed));
    try {
      window.history.replaceState(null, '', `${window.location.pathname}?${params.toString()}`);
    } catch (error) {
      /* History replacement is a convenience; ignore environments that block it. */
    }
  }

  function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.rel = 'noopener';
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 2000);
  }

  function handleDownload(type) {
    if (!current) return;
    const files = current.files;
    const names = files.names;
    if (type === 'glb') {
      downloadBlob(new Blob([current.bytes], { type: 'model/gltf-binary' }), names.glb);
    } else if (type === 'obj') {
      downloadBlob(new Blob([files.obj], { type: 'text/plain;charset=utf-8' }), names.obj);
    } else if (type === 'mtl') {
      downloadBlob(new Blob([files.mtl], { type: 'text/plain;charset=utf-8' }), names.mtl);
    } else if (type === 'manifest') {
      downloadBlob(new Blob([files.manifest_json], { type: 'application/json;charset=utf-8' }), names.manifest);
    } else {
      return;
    }
    showToast(`已开始下载 ${names[type]}`);
  }

  async function handlePackDownload(button) {
    if (!current || packBusy) return;
    const manifest = current.manifest;
    packBusy = true;
    button.classList.add('is-busy');
    const copy = $('.download-copy strong', button);
    const previousLabel = copy ? copy.textContent : '3 连包';
    if (copy) copy.textContent = '打包中…';
    try {
      const response = await fetch('/api/pack', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: manifest.prompt,
          seed: manifest.seed,
          recipe: manifest.recipe,
          palette: manifest.palette.id,
          detail: manifest.options.detail,
          size: manifest.options.size,
          count: 3,
        }),
      });
      if (!response.ok) {
        let message = `打包失败（HTTP ${response.status}）`;
        try {
          const data = await response.json();
          if (data && data.error) message = data.error;
        } catch (error) { /* keep HTTP message */ }
        throw new Error(message);
      }
      const blob = await response.blob();
      let filename = response.headers.get('X-LowPolyLab-Filename');
      if (!filename) {
        filename = `lowpoly_pack_${manifest.recipe}_${manifest.palette.id}_${manifest.options.detail}_s${manifest.seed}x3.zip`;
      }
      downloadBlob(blob, filename);
      showToast(`三个种子已打包：${filename}`);
    } catch (error) {
      showToast(error && error.message ? error.message : '打包失败，请稍后重试', true);
    } finally {
      packBusy = false;
      button.classList.remove('is-busy');
      if (copy) copy.textContent = previousLabel;
    }
  }

  function bindUI() {
    els.form.addEventListener('submit', (event) => {
      event.preventDefault();
      generateNow();
    });
    els.form.addEventListener('keydown', (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
        event.preventDefault();
        generateNow();
      }
    });

    els.prompt.addEventListener('input', () => {
      state.prompt = els.prompt.value;
      state.recipe = 'auto';
      setFormNote('');
      updatePromptCount();
      refreshSelections();
    });

    els.seed.addEventListener('input', () => {
      if (validateSeed() !== null) scheduleGenerate(360);
    });
    els.seed.addEventListener('blur', () => {
      const value = validateSeed();
      if (value !== null) {
        state.seed = value;
        if (els.seed.value !== String(value)) els.seed.value = String(value);
      }
    });
    els.diceBtn.addEventListener('click', () => {
      const value = randomSeed();
      state.seed = value;
      els.seed.value = String(value);
      els.seed.classList.remove('is-invalid');
      setFormNote('');
      generateNow();
    });

    els.size.addEventListener('input', () => {
      state.size = Math.round(Number(els.size.value) * 100) / 100;
      updateRangeFill();
      scheduleGenerate(150);
    });

    els.detailControl.addEventListener('click', (event) => {
      const button = event.target.closest('[data-detail]');
      if (!button || button.dataset.detail === state.detail) return;
      state.detail = button.dataset.detail;
      refreshSelections();
      generateNow();
    });

    els.paletteOptions.addEventListener('click', (event) => {
      const button = event.target.closest('[data-palette]');
      if (!button) return;
      const id = button.dataset.palette;
      if (state.palette === id) return;
      state.palette = id;
      refreshSelections();
      generateNow();
    });

    els.autoRecipe.addEventListener('click', () => {
      state.recipe = 'auto';
      refreshSelections();
      generateNow();
    });
    els.autoPalette.addEventListener('click', () => {
      state.palette = 'auto';
      refreshSelections();
      generateNow();
    });

    els.quickPrompts.addEventListener('click', (event) => {
      const button = event.target.closest('[data-quick]');
      if (!button) return;
      const item = catalog.quick_prompts[Number(button.dataset.quick)];
      if (item) selectPromptPreset(item.prompt);
    });
    const handleRecipeClick = (event, fromLibrary) => {
      const button = event.target.closest('[data-recipe]');
      if (!button) return;
      selectRecipePreset(button.dataset.recipe, { fromLibrary });
    };
    els.recipeChips.addEventListener('click', (event) => handleRecipeClick(event, false));
    els.recipeGrid.addEventListener('click', (event) => handleRecipeClick(event, true));

    els.downloadGrid.addEventListener('click', (event) => {
      const button = event.target.closest('[data-download]');
      if (!button || button.disabled || !current) return;
      if (button.dataset.download === 'pack') {
        handlePackDownload(button);
      } else {
        handleDownload(button.dataset.download);
      }
    });

    els.autoRotateBtn.addEventListener('click', () => {
      if (!viewer || !viewer.available) return;
      viewer.autoRotate = !viewer.autoRotate;
      syncAutoRotateButton();
    });
    els.resetViewBtn.addEventListener('click', () => {
      if (!viewer || !viewer.available) return;
      viewer.resetView();
    });
  }

  function syncAutoRotateButton() {
    const active = !!(viewer && viewer.available && viewer.autoRotate);
    els.autoRotateBtn.classList.toggle('is-active', active);
    els.autoRotateBtn.setAttribute('aria-pressed', active ? 'true' : 'false');
    els.autoRotateBtn.title = active ? '自动旋转已开启，点击暂停' : '自动旋转已关闭，点击开启';
  }

  function bindHelpDialog() {
    const dialog = els.helpDialog;
    if (!dialog || typeof dialog.showModal !== 'function') {
      els.openHelp.addEventListener('click', () => showToast('使用说明：输入描述 → 生成 → 下载 GLB/OBJ。'));
      return;
    }
    els.openHelp.addEventListener('click', () => dialog.showModal());
    els.closeHelp.addEventListener('click', () => dialog.close());
    els.closeHelpPrimary.addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) dialog.close();
    });
  }

  function setupViewer() {
    viewer = new LowPolyViewer(els.canvas);
    if (!viewer.available) {
      els.viewerFallback.hidden = false;
      els.autoRotateBtn.disabled = true;
      els.resetViewBtn.disabled = true;
      updateGlStatus('warn', 'WebGL 不可用 · 文件下载不受影响');
      syncAutoRotateButton();
      return;
    }
    viewer.autoRotate = !REDUCE_MOTION;
    els.viewerFallback.hidden = true;
    els.autoRotateBtn.disabled = false;
    els.resetViewBtn.disabled = false;
    syncAutoRotateButton();
    updateGlStatus('ok', 'WebGL 就绪 · 等待资产');
  }

  async function init() {
    els.form = $('#gen-form');
    els.prompt = $('#prompt');
    els.charCount = $('#char-count');
    els.formNote = $('#form-note');
    els.quickPrompts = $('#quick-prompts');
    els.recipeCountLabel = $('#recipe-count-label');
    els.autoRecipe = $('#auto-recipe');
    els.autoPalette = $('#auto-palette');
    els.recipeChips = $('#recipe-chips');
    els.recipeGrid = $('#recipe-grid');
    els.quickPrompts = $('#quick-prompts');
    els.seed = $('#seed');
    els.diceBtn = $('#dice-btn');
    els.detailControl = $('#detail-control');
    els.size = $('#size');
    els.sizeOutput = $('#size-output');
    els.paletteOptions = $('#palette-options');
    els.paletteDesc = $('#palette-desc');
    els.generateBtn = $('#generate-btn');
    els.generateLabel = $('#generate-label');
    els.viewport = $('#viewport');
    els.stage = $('#stage');
    els.stageLoading = $('#stage-loading');
    els.stageTags = $('#stage-tags');
    els.modelName = $('#model-name');
    els.stageCode = $('#stage-code');
    els.stageWatermark = $('#stage-watermark');
    els.stageId = $('#stage-id');
    els.glCanvas = $('#gl-canvas');
    els.glStatus = $('#gl-status');
    els.viewerFallback = $('#viewer-fallback');
    els.autoRotateBtn = $('#autorotate-btn');
    els.resetViewBtn = $('#reset-view-btn');
    els.statTris = $('#stat-tris');
    els.statVerts = $('#stat-verts');
    els.statDims = $('#stat-dims');
    els.statMats = $('#stat-mats');
    els.statCollider = $('#stat-collider');
    els.downloadId = $('#download-id');
    els.downloadGrid = $('#download-grid');
    els.sizeGlb = $('#size-glb');
    els.sizeObj = $('#size-obj');
    els.sizeMtl = $('#size-mtl');
    els.sizeManifest = $('#size-manifest');
    els.openHelp = $('#open-help');
    els.helpDialog = $('#help-dialog');
    els.closeHelp = $('#close-help');
    els.closeHelpPrimary = $('#close-help-primary');
    els.toast = $('#toast');
    els.studio = $('#studio');
    els.canvas = els.glCanvas;

    setupViewer();
    bindHelpDialog();
    bindUI();
    validateSeed();
    updateRangeFill();
    updatePromptCount();

    try {
      const response = await fetch('/api/recipes');
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      catalog = await response.json();
    } catch (error) {
      setFormNote('无法连接本地服务，请确认启动脚本仍在运行，然后刷新页面。');
      updateGlStatus('error', '本地服务未响应');
      showToast('无法载入配方：' + (error && error.message ? error.message : '网络错误'), true);
      return;
    }
    populateFromCatalog();
    restoreStateFromQuery();
    syncControlsFromState();
    await generateNow();
  }

  // =======================================================================
  // GLB parsing & binary helpers (the viewer consumes the actual export)

  function base64ToBytes(base64) {
    const binary = atob(base64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i);
    return bytes;
  }

  function readAccessor(gltf, dataView, binOffset, accessorIndex) {
    const accessor = gltf.accessors[accessorIndex];
    if (!accessor) throw new Error(`缺少 accessor ${accessorIndex}`);
    const view = gltf.bufferViews[accessor.bufferView];
    if (!view) throw new Error(`缺少 bufferView ${accessor.bufferView}`);
    const componentCounts = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
    const componentSizes = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 };
    const typedArrays = { 5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array };
    const comps = componentCounts[accessor.type];
    const compSize = componentSizes[accessor.componentType];
    const ArrayType = typedArrays[accessor.componentType];
    if (!comps || !compSize || !ArrayType) throw new Error('不支持的 accessor 类型');
    const count = accessor.count;
    const stride = view.byteStride || comps * compSize;
    const start = binOffset + (view.byteOffset || 0) + (accessor.byteOffset || 0);
    const out = new ArrayType(count * comps);
    const getter = accessor.componentType === 5126 ? 'getFloat32'
      : accessor.componentType === 5125 ? 'getUint32'
      : accessor.componentType === 5123 ? 'getUint16'
      : accessor.componentType === 5122 ? 'getInt16'
      : accessor.componentType === 5121 ? 'getUint8' : 'getInt8';
    for (let i = 0; i < count; i += 1) {
      for (let c = 0; c < comps; c += 1) {
        out[i * comps + c] = dataView[getter](start + i * stride + c * compSize, true);
      }
    }
    return out;
  }

  function parseGLB(buffer) {
    const view = new DataView(buffer);
    if (buffer.byteLength < 20) throw new Error('GLB 文件过短');
    const magic = view.getUint32(0, true);
    const version = view.getUint32(4, true);
    const totalLength = view.getUint32(8, true);
    if (magic !== 0x46546c67 || version !== 2) throw new Error('不是合法的 glTF 2.0 二进制文件');
    if (totalLength !== buffer.byteLength) throw new Error('GLB 总长度与文件头不一致');

    let offset = 12;
    let gltf = null;
    let binOffset = -1;
    let binLength = 0;
    while (offset + 8 <= buffer.byteLength) {
      const chunkLength = view.getUint32(offset, true);
      const chunkType = view.getUint32(offset + 4, true);
      offset += 8;
      if (offset + chunkLength > buffer.byteLength) throw new Error('GLB 数据块被截断');
      if (chunkType === 0x4e4f534a) {
        const bytes = new Uint8Array(buffer, offset, chunkLength);
        gltf = JSON.parse(new TextDecoder('utf-8').decode(bytes));
      } else if (chunkType === 0x004e4942) {
        binOffset = offset;
        binLength = chunkLength;
      }
      offset += chunkLength;
    }
    if (!gltf) throw new Error('GLB 缺少 JSON 数据块');
    if (!gltf.asset || gltf.asset.version !== '2.0') throw new Error('不支持的 glTF 版本');
    if (binOffset < 0 || !gltf.meshes || !gltf.meshes.length) throw new Error('GLB 缺少网格数据');

    const primitives = [];
    let triangleCount = 0;
    let vertexCount = 0;
    for (const mesh of gltf.meshes) {
      for (const primitive of mesh.primitives || []) {
        if (primitive.mode !== undefined && primitive.mode !== 4) throw new Error('预览器只支持三角形图元');
        const attrs = primitive.attributes || {};
        if (attrs.POSITION === undefined || primitive.indices === undefined) {
          throw new Error('GLB 图元缺少 POSITION 或 indices');
        }
        const positions = readAccessor(gltf, view, binOffset, attrs.POSITION);
        const normals = attrs.NORMAL !== undefined
          ? readAccessor(gltf, view, binOffset, attrs.NORMAL)
          : new Float32Array(positions.length);
        const colors = attrs.COLOR_0 !== undefined
          ? readAccessor(gltf, view, binOffset, attrs.COLOR_0)
          : new Float32Array(positions.length).fill(1);
        const indices = readAccessor(gltf, view, binOffset, primitive.indices);
        const vertexTotal = positions.length / 3;
        if (!Number.isInteger(vertexTotal) || vertexTotal < 3) throw new Error('GLB 顶点数据无效');
        if (normals.length !== positions.length || colors.length !== positions.length) throw new Error('GLB 顶点属性数量不一致');
        if (indices.length === 0 || indices.length % 3 !== 0) throw new Error('GLB 索引数量不是 3 的倍数');
        let maxIndex = 0;
        for (let i = 0; i < indices.length; i += 1) {
          if (indices[i] > maxIndex) maxIndex = indices[i];
        }
        if (maxIndex >= vertexTotal) throw new Error('GLB 索引越界');
        const material = primitive.material !== undefined ? gltf.materials[primitive.material] : null;
        primitives.push({
          positions,
          normals,
          colors,
          indices: indices instanceof Uint32Array ? indices : new Uint16Array(indices),
          material,
        });
        vertexCount += vertexTotal;
        triangleCount += indices.length / 3;
      }
    }
    if (!primitives.length) throw new Error('GLB 不含可用图元');
    return { gltf, primitives, triangleCount, vertexCount };
  }

  // =======================================================================
  // Minimal column-major matrix helpers

  function mat4Perspective(fovy, aspect, near, far) {
    const f = 1 / Math.tan(fovy / 2);
    return new Float32Array([
      f / aspect, 0, 0, 0,
      0, f, 0, 0,
      0, 0, (far + near) / (near - far), -1,
      0, 0, (2 * far * near) / (near - far), 0,
    ]);
  }

  function vec3Cross(a, b) {
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  }

  function vec3Normalize(v) {
    const length = Math.hypot(v[0], v[1], v[2]) || 1;
    return [v[0] / length, v[1] / length, v[2] / length];
  }

  function vec3Dot(a, b) {
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  }

  function mat4LookAt(eye, target, up) {
    const zAxis = vec3Normalize([eye[0] - target[0], eye[1] - target[1], eye[2] - target[2]]);
    const xAxis = vec3Normalize(vec3Cross(up, zAxis));
    const yAxis = vec3Cross(zAxis, xAxis);
    return new Float32Array([
      xAxis[0], yAxis[0], zAxis[0], 0,
      xAxis[1], yAxis[1], zAxis[1], 0,
      xAxis[2], yAxis[2], zAxis[2], 0,
      -vec3Dot(xAxis, eye), -vec3Dot(yAxis, eye), -vec3Dot(zAxis, eye), 1,
    ]);
  }

  function mat4Multiply(a, b) {
    const out = new Float32Array(16);
    for (let column = 0; column < 4; column += 1) {
      for (let row = 0; row < 4; row += 1) {
        let sum = 0;
        for (let k = 0; k < 4; k += 1) sum += a[k * 4 + row] * b[column * 4 + k];
        out[column * 4 + row] = sum;
      }
    }
    return out;
  }

  function clamp(value, lo, hi) {
    return Math.max(lo, Math.min(hi, value));
  }

  // =======================================================================
  // WebGL viewer

  const MODEL_VERTEX_SHADER = `
    attribute vec3 aPosition;
    attribute vec3 aNormal;
    attribute vec3 aColor;
    uniform mat4 uViewProj;
    varying vec3 vNormal;
    varying vec3 vColor;
    varying vec3 vWorldPos;
    void main() {
      vNormal = aNormal;
      vColor = aColor;
      vWorldPos = aPosition;
      gl_Position = uViewProj * vec4(aPosition, 1.0);
    }
  `;

  const MODEL_FRAGMENT_SHADER = `
    #ifdef GL_FRAGMENT_PRECISION_HIGH
      precision highp float;
    #else
      precision mediump float;
    #endif
    varying vec3 vNormal;
    varying vec3 vColor;
    varying vec3 vWorldPos;
    uniform vec3 uBaseColor;
    uniform vec3 uEmissive;
    uniform vec3 uCameraPos;
    void main() {
      vec3 N = normalize(vNormal);
      if (!gl_FrontFacing) N = -N;
      vec3 V = normalize(uCameraPos - vWorldPos);
      vec3 L = normalize(vec3(0.36, 0.90, 0.52));
      float diff = max(dot(N, L), 0.0);
      float hemi = 0.5 + 0.5 * N.y;
      float rim = pow(1.0 - clamp(dot(N, V), 0.0, 1.0), 2.7);
      vec3 base = uBaseColor * vColor;
      vec3 color = base * (0.44 + 0.24 * hemi + 0.50 * diff);
      color += base * rim * 0.10;
      color += uEmissive * (0.55 + 0.25 * vColor.x);
      color = clamp(color, 0.0, 1.0);
      color = pow(color, vec3(1.0 / 2.2));
      gl_FragColor = vec4(color, 1.0);
    }
  `;

  const GRID_VERTEX_SHADER = `
    attribute vec2 aGrid;
    uniform mat4 uViewProj;
    varying vec2 vXZ;
    void main() {
      vXZ = aGrid;
      gl_Position = uViewProj * vec4(aGrid.x, 0.003, aGrid.y, 1.0);
    }
  `;

  const GRID_FRAGMENT_SHADER = `
    precision mediump float;
    varying vec2 vXZ;
    uniform float uRadius;
    void main() {
      float distanceFromCenter = length(vXZ);
      float fade = 1.0 - smoothstep(uRadius * 0.24, uRadius, distanceFromCenter);
      gl_FragColor = vec4(vec3(0.56, 0.82, 0.68), 0.22 * fade);
    }
  `;

  class LowPolyViewer {
    constructor(canvas) {
      this.canvas = canvas;
      this.gl = null;
      this.available = false;
      this.hasModel = false;
      this.autoRotate = !REDUCE_MOTION;
      this.view = { yaw: 0.62, pitch: 0.22, zoom: 1 };
      this.orbit = { target: [0, 1, 0], radius: 2 };
      this.primitives = [];
      this.pointers = new Map();
      this.dragging = false;
      this.lastPointer = null;
      this.lastPinch = 0;
      this.width = 1;
      this.height = 1;
      this.dirty = true;
      this.loop = this.loop.bind(this);

      try {
        const options = { antialias: true, alpha: true, premultipliedAlpha: true, depth: true };
        this.gl = canvas.getContext('webgl', options) || canvas.getContext('experimental-webgl', options);
      } catch (error) {
        this.gl = null;
      }
      if (!this.gl) return;
      try {
        this.initGL();
      } catch (error) {
        console.warn('LowPoly Lab WebGL init failed:', error);
        this.gl = null;
        return;
      }
      this.available = true;
      this.bindEvents();
      if ('ResizeObserver' in window) {
        this.resizeObserver = new ResizeObserver(() => this.resize());
        this.resizeObserver.observe(canvas);
      } else {
        window.addEventListener('resize', () => this.resize());
      }
      this.resize();
      window.requestAnimationFrame(this.loop);
    }

    initGL() {
      const gl = this.gl;
      const compile = (type, source) => {
        const shader = gl.createShader(type);
        gl.shaderSource(shader, source);
        gl.compileShader(shader);
        if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
          throw new Error(gl.getShaderInfoLog(shader) || 'shader compile error');
        }
        return shader;
      };
      const link = (vertexSource, fragmentSource, attributes) => {
        const program = gl.createProgram();
        gl.attachShader(program, compile(gl.VERTEX_SHADER, vertexSource));
        gl.attachShader(program, compile(gl.FRAGMENT_SHADER, fragmentSource));
        Object.entries(attributes).forEach(([name, location]) => gl.bindAttribLocation(program, location, name));
        gl.linkProgram(program);
        if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
          throw new Error(gl.getProgramInfoLog(program) || 'program link error');
        }
        return program;
      };

      this.modelProgram = link(MODEL_VERTEX_SHADER, MODEL_FRAGMENT_SHADER, { aPosition: 0, aNormal: 1, aColor: 2 });
      this.gridProgram = link(GRID_VERTEX_SHADER, GRID_FRAGMENT_SHADER, { aGrid: 0 });
      this.modelLoc = {
        vp: gl.getUniformLocation(this.modelProgram, 'uViewProj'),
        base: gl.getUniformLocation(this.modelProgram, 'uBaseColor'),
        emissive: gl.getUniformLocation(this.modelProgram, 'uEmissive'),
        camera: gl.getUniformLocation(this.modelProgram, 'uCameraPos'),
      };
      this.gridLoc = {
        vp: gl.getUniformLocation(this.gridProgram, 'uViewProj'),
        radius: gl.getUniformLocation(this.gridProgram, 'uRadius'),
      };

      const grid = [];
      const halfExtent = 24;
      for (let value = -halfExtent; value <= halfExtent; value += 1) {
        grid.push(-halfExtent, value, halfExtent, value, value, -halfExtent, value, halfExtent);
      }
      this.gridCount = grid.length / 2;
      this.gridBuffer = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, this.gridBuffer);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(grid), gl.STATIC_DRAW);
      gl.enable(gl.DEPTH_TEST);
      gl.depthFunc(gl.LEQUAL);
      gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      gl.disable(gl.CULL_FACE);
    }

    resize() {
      if (!this.available) return;
      const rect = this.canvas.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const width = Math.max(1, Math.round(rect.width * dpr));
      const height = Math.max(1, Math.round(rect.height * dpr));
      if (this.width !== width || this.height !== height || this.canvas.width !== width || this.canvas.height !== height) {
        this.canvas.width = width;
        this.canvas.height = height;
        this.width = width;
        this.height = height;
        this.dirty = true;
      }
    }

    createPrimitive(primitive) {
      const gl = this.gl;
      const makeBuffer = (target, data) => {
        const buffer = gl.createBuffer();
        gl.bindBuffer(target, buffer);
        gl.bufferData(target, data, gl.STATIC_DRAW);
        return buffer;
      };
      const material = primitive.material || {};
      const pbr = material.pbrMetallicRoughness || {};
      const base = pbr.baseColorFactor || [0.8, 0.8, 0.8, 1];
      const emissive = material.emissiveFactor || [0, 0, 0];
      return {
        positionBuffer: makeBuffer(gl.ARRAY_BUFFER, primitive.positions),
        normalBuffer: makeBuffer(gl.ARRAY_BUFFER, primitive.normals),
        colorBuffer: makeBuffer(gl.ARRAY_BUFFER, primitive.colors),
        indexBuffer: makeBuffer(gl.ELEMENT_ARRAY_BUFFER, primitive.indices),
        indexCount: primitive.indices.length,
        indexType: primitive.indices instanceof Uint32Array ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT,
        baseColor: [base[0], base[1], base[2]],
        emissive: [emissive[0], emissive[1], emissive[2]],
      };
    }

    disposePrimitives() {
      const gl = this.gl;
      if (!gl) return;
      this.primitives.forEach((primitive) => {
        gl.deleteBuffer(primitive.positionBuffer);
        gl.deleteBuffer(primitive.normalBuffer);
        gl.deleteBuffer(primitive.colorBuffer);
        gl.deleteBuffer(primitive.indexBuffer);
      });
      this.primitives = [];
    }

    setModel(parsed, manifest) {
      if (!this.available) return false;
      const gl = this.gl;
      try {
        this.disposePrimitives();
        parsed.primitives.forEach((primitive) => {
          this.primitives.push(this.createPrimitive(primitive));
        });
      } catch (error) {
        console.warn('LowPoly Lab could not upload mesh:', error);
        return false;
      }
      const dimensions = manifest.bounds.dimensions;
      const center = manifest.bounds.center;
      this.orbit.target = [center[0], center[1], center[2]];
      this.orbit.radius = Math.max(0.35, 0.5 * Math.hypot(dimensions[0], dimensions[1], dimensions[2]));
      this.hasModel = true;
      this.dirty = true;
      return true;
    }

    resetView() {
      this.view.yaw = 0.62;
      this.view.pitch = 0.22;
      this.view.zoom = 1;
      this.dirty = true;
    }

    camera() {
      const aspect = Math.max(0.2, this.width / this.height);
      const fovy = (36 * Math.PI) / 180;
      const fitFov = Math.min(fovy, 2 * Math.atan(Math.tan(fovy / 2) * aspect));
      const distance = (this.orbit.radius / Math.sin(fitFov / 2)) * 1.08 / this.view.zoom;
      const target = this.orbit.target;
      const cp = Math.cos(this.view.pitch);
      const eye = [
        target[0] + distance * cp * Math.sin(this.view.yaw),
        target[1] + distance * Math.sin(this.view.pitch),
        target[2] + distance * cp * Math.cos(this.view.yaw),
      ];
      const view = mat4LookAt(eye, target, [0, 1, 0]);
      const projection = mat4Perspective(fovy, aspect, 0.03, 200);
      return { eye, viewProj: mat4Multiply(projection, view) };
    }

    render() {
      const gl = this.gl;
      if (!gl || !this.hasModel) return;
      this.resize();
      const camera = this.camera();

      gl.viewport(0, 0, this.width, this.height);
      gl.clearColor(0, 0, 0, 0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST);
      gl.depthFunc(gl.LEQUAL);
      gl.disable(gl.CULL_FACE);

      // Ground grid ---------------------------------------------------------
      gl.useProgram(this.gridProgram);
      gl.uniformMatrix4fv(this.gridLoc.vp, false, camera.viewProj);
      gl.uniform1f(this.gridLoc.radius, Math.max(3.2, this.orbit.radius * 2.8));
      gl.enable(gl.BLEND);
      gl.depthMask(false);
      gl.disableVertexAttribArray(1);
      gl.disableVertexAttribArray(2);
      gl.bindBuffer(gl.ARRAY_BUFFER, this.gridBuffer);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.LINES, 0, this.gridCount);
      gl.disable(gl.BLEND);
      gl.depthMask(true);

      // Model ---------------------------------------------------------------
      gl.useProgram(this.modelProgram);
      gl.uniformMatrix4fv(this.modelLoc.vp, false, camera.viewProj);
      gl.uniform3f(this.modelLoc.camera, camera.eye[0], camera.eye[1], camera.eye[2]);
      this.primitives.forEach((primitive) => {
        gl.bindBuffer(gl.ARRAY_BUFFER, primitive.positionBuffer);
        gl.enableVertexAttribArray(0);
        gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, primitive.normalBuffer);
        gl.enableVertexAttribArray(1);
        gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ARRAY_BUFFER, primitive.colorBuffer);
        gl.enableVertexAttribArray(2);
        gl.vertexAttribPointer(2, 3, gl.FLOAT, false, 0, 0);
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, primitive.indexBuffer);
        gl.uniform3fv(this.modelLoc.base, primitive.baseColor);
        gl.uniform3fv(this.modelLoc.emissive, primitive.emissive);
        gl.drawElements(gl.TRIANGLES, primitive.indexCount, primitive.indexType, 0);
      });
    }

    loop(now) {
      const delta = Math.min(0.05, Math.max(0, (now - (this.lastTime || now)) / 1000));
      this.lastTime = now;
      if (this.autoRotate && this.hasModel && !this.dragging && this.pointers.size === 0) {
        this.view.yaw += delta * 0.28;
        this.dirty = true;
      }
      if (this.dirty && this.hasModel) {
        this.render();
        this.dirty = false;
      }
      window.requestAnimationFrame(this.loop);
    }

    pinchDistance() {
      const points = Array.from(this.pointers.values());
      if (points.length < 2) return 0;
      return Math.hypot(points[0].x - points[1].x, points[0].y - points[1].y);
    }

    bindEvents() {
      const canvas = this.canvas;
      canvas.addEventListener('pointerdown', (event) => {
        if (!this.hasModel) return;
        if (event.pointerType === 'mouse' && event.button !== 0) return;
        try { canvas.setPointerCapture(event.pointerId); } catch (error) { /* ignore */ }
        this.pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
        if (this.pointers.size === 1) {
          this.dragging = true;
          this.lastPointer = { x: event.clientX, y: event.clientY };
          canvas.classList.add('is-grabbing');
        } else if (this.pointers.size === 2) {
          this.dragging = false;
          this.lastPinch = this.pinchDistance();
        }
      });
      canvas.addEventListener('pointermove', (event) => {
        const pointer = this.pointers.get(event.pointerId);
        if (!pointer) return;
        pointer.x = event.clientX;
        pointer.y = event.clientY;
        if (this.pointers.size === 1 && this.dragging && this.lastPointer) {
          const dx = event.clientX - this.lastPointer.x;
          const dy = event.clientY - this.lastPointer.y;
          this.lastPointer = { x: event.clientX, y: event.clientY };
          this.view.yaw -= dx * 0.0075;
          this.view.pitch = clamp(this.view.pitch + dy * 0.006, -0.06, 1.18);
          this.dirty = true;
        } else if (this.pointers.size === 2) {
          const distance = this.pinchDistance();
          if (this.lastPinch > 0 && distance > 0) {
            this.view.zoom = clamp(this.view.zoom * (distance / this.lastPinch), 0.55, 2.8);
            this.dirty = true;
          }
          this.lastPinch = distance;
        }
      });
      const endPointer = (event) => {
        if (!this.pointers.has(event.pointerId)) return;
        this.pointers.delete(event.pointerId);
        try { canvas.releasePointerCapture(event.pointerId); } catch (error) { /* ignore */ }
        if (this.pointers.size === 1) {
          const only = Array.from(this.pointers.values())[0];
          this.dragging = true;
          this.lastPointer = { x: only.x, y: only.y };
          this.lastPinch = 0;
        } else if (this.pointers.size === 0) {
          this.dragging = false;
          this.lastPointer = null;
          this.lastPinch = 0;
          canvas.classList.remove('is-grabbing');
        }
      };
      canvas.addEventListener('pointerup', endPointer);
      canvas.addEventListener('pointercancel', endPointer);
      canvas.addEventListener('wheel', (event) => {
        if (!this.hasModel) return;
        event.preventDefault();
        const delta = event.deltaMode === 1 ? event.deltaY * 32 : event.deltaY;
        this.view.zoom = clamp(this.view.zoom * Math.exp(-delta * 0.0012), 0.55, 2.8);
        this.dirty = true;
      }, { passive: false });
      canvas.addEventListener('dblclick', () => this.resetView());
      canvas.addEventListener('webglcontextlost', (event) => {
        event.preventDefault();
        this.available = false;
        this.hasModel = false;
      });
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
