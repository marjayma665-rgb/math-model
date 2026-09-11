/* ============================================================
 * 数模竞赛全链路作战面板 · 应用逻辑
 * 依赖：js/data.js (window.MM_DATA)
 * 纯前端、零依赖，数据存 localStorage，可导入导出。
 * ============================================================ */
(function () {
  'use strict';

  const D = window.MM_DATA;
  const STORAGE_KEY = 'mm_panel_state_v1';
  const $ = function (s, r) { return (r || document).querySelector(s); };
  const $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  /* ---------------- 状态 ---------------- */
  let state = load();

  function load() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const s = JSON.parse(raw);
        return migrate(s);
      }
    } catch (e) { console.warn('state load failed', e); }
    return D.newState();
  }

  function migrate(s) {
    const base = D.newState();
    s.meta = Object.assign(base.meta, s.meta || {});
    s.hub = Object.assign(base.hub, s.hub || {});
    s.stages = s.stages || {};
    s.gates = s.gates || {};
    s.redlines = s.redlines || {};
    s.checklist = s.checklist || {};
    s.scoring = s.scoring || {};
    s.registries = s.registries || {};
    D.REGISTRIES.forEach(function (r) { if (!Array.isArray(s.registries[r.id])) s.registries[r.id] = []; });
    return s;
  }

  function save() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(state)); }
    catch (e) { toast('保存失败：' + e.message, 'danger'); }
  }

  /* ---------------- 工具 ---------------- */
  function esc(v) {
    return String(v == null ? '' : v)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function uid(p) { return (p || 'ID') + '-' + Date.now().toString(36).slice(-4) + Math.random().toString(36).slice(2, 5); }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }

  function getPath(obj, path) {
    return path.split('.').reduce(function (o, k) { return o == null ? o : o[k]; }, obj);
  }
  function setPath(obj, path, val) {
    const parts = path.split('.'); const last = parts.pop();
    const t = parts.reduce(function (o, k) { if (o[k] == null) o[k] = {}; return o[k]; }, obj);
    t[last] = val;
  }

  function download(filename, text, mime) {
    const blob = new Blob(['\ufeff' + text], { type: (mime || 'text/plain') + ';charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = filename; document.body.appendChild(a); a.click();
    document.body.removeChild(a); setTimeout(function () { URL.revokeObjectURL(url); }, 500);
  }

  function toast(msg, kind) {
    const t = document.createElement('div');
    t.className = 'toast ' + (kind || '');
    t.textContent = msg;
    $('#toastRoot').appendChild(t);
    setTimeout(function () { t.style.opacity = '0'; t.style.transition = 'opacity .3s'; }, 2200);
    setTimeout(function () { t.remove(); }, 2600);
  }

  let modalResolve = null;
  function openModal(title, bodyHTML, footHTML) {
    const root = $('#modalRoot');
    root.hidden = false;
    root.innerHTML =
      '<div class="modal"><div class="modal-head"><h3>' + title + '</h3>' +
      '<button class="close-x" data-action="close-modal">&times;</button></div>' +
      '<div class="modal-body">' + bodyHTML + '</div>' +
      (footHTML ? '<div class="modal-foot">' + footHTML + '</div>' : '') + '</div>';
  }
  function closeModal() { $('#modalRoot').hidden = true; $('#modalRoot').innerHTML = ''; if (modalResolve) { modalResolve(null); modalResolve = null; } }

  function promptModal(title, label, value) {
    return new Promise(function (resolve) {
      modalResolve = resolve;
      openModal(title,
        '<div class="field"><label>' + esc(label) + '</label>' +
        '<input class="input" id="pmInput" value="' + esc(value || '') + '" autofocus></div>',
        '<button class="btn" data-action="close-modal">取消</button>' +
        '<button class="btn primary" data-action="prompt-ok">确定</button>');
      const inp = $('#pmInput');
      if (inp) { inp.focus(); inp.select(); }
    });
  }

  /* ---------------- CSV ---------------- */
  function csvEscape(v) {
    const s = String(v == null ? '' : v);
    return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }
  function toCSV(cols, rows) {
    const head = cols.map(function (c) { return csvEscape(c.key); }).join(',');
    const body = rows.map(function (r) { return cols.map(function (c) { return csvEscape(r[c.key]); }).join(','); });
    return [head].concat(body).join('\r\n');
  }
  function parseCSV(text) {
    const rows = []; let cur = []; let val = ''; let q = false;
    text = text.replace(/^\ufeff/, '');
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (q) {
        if (ch === '"') { if (text[i + 1] === '"') { val += '"'; i++; } else q = false; }
        else val += ch;
      } else if (ch === '"') q = true;
      else if (ch === ',') { cur.push(val); val = ''; }
      else if (ch === '\n') { cur.push(val); rows.push(cur); cur = []; val = ''; }
      else if (ch === '\r') { /* skip */ }
      else val += ch;
    }
    if (val !== '' || cur.length) { cur.push(val); rows.push(cur); }
    return rows.filter(function (r) { return r.some(function (c) { return String(c).trim() !== ''; }); });
  }

  /* ---------------- 派生指标 ---------------- */
  function reg(id) { return state.registries[id] || (state.registries[id] = []); }
  function yes(v) { return String(v).trim().toUpperCase() === 'Y'; }

  function metrics() {
    const claims = reg('claim_ledger');
    const results = reg('result_registry');
    const figures = reg('figure_evidence');
    const audit = reg('consistency_audit');
    const runs = reg('run_record');
    const diag = reg('numerical_diagnostics');
    const poc = reg('poc_registry');
    const review = reg('review_pass_items');

    const claimVerified = claims.filter(function (r) { return yes(r.verified); }).length;
    const claimPaper = claims.filter(function (r) { return r.tier === 'paper-ready'; }).length;
    const resFrozen = results.filter(function (r) { return yes(r.verified) && r.status === 'paper-ready'; }).length;
    const figPass = figures.filter(function (r) { return r.visual_check === 'pass'; }).length;
    const auditBad = audit.filter(function (r) { return !yes(r.consistent); }).length;
    const runOk = runs.filter(function (r) { return r.status === 'success'; }).length;
    const diagBad = diag.filter(function (r) { return !yes(r.passed); }).length;
    const pocPass = poc.filter(function (r) { return yes(r.passed); }).length;
    const reviewOk = review.filter(function (r) { return yes(r.fixed); }).length;

    const stageList = D.STAGES.map(function (s) { return state.hub.stage === s.id ? 'active' : 'pending'; });
    const stageDoneCount = D.STAGES.filter(function (s) { return (state.stages && state.stages[s.id]) === 'done'; }).length;

    const redViolated = D.RED_LINES.filter(function (r) { return state.redlines[r.id] === 'violated'; });
    const gateChecked = D.FINAL_GATE.filter(function (g) { return state.checklist[g.id]; }).length;
    const blockers = state.hub.blockers || [];
    const blockersOpen = blockers.filter(function (b) { return !b.resolved; });
    const blockersP0 = blockersOpen.filter(function (b) { return b.severity === 'P0'; });

    const ratio = function (a, b) { return b > 0 ? a / b : 0; };
    const readiness = Math.round(100 * (
      0.32 * ratio(gateChecked, D.FINAL_GATE.length) +
      0.18 * ratio(stageDoneCount, D.STAGES.length) +
      0.15 * ratio(claimVerified, Math.max(claims.length, 1)) +
      0.15 * ratio(resFrozen, Math.max(results.length, 1)) +
      0.10 * ratio(figPass, Math.max(figures.length, 1)) +
      0.10 * (redViolated.length === 0 && blockersP0.length === 0 ? 1 : 0)
    ));

    return {
      claims, results, figures, audit, runs, diag, poc, review,
      claimVerified, claimPaper, resFrozen, figPass, auditBad, runOk, diagBad, pocPass, reviewOk,
      stageDoneCount, redViolated, gateChecked, blockers, blockersOpen, blockersP0, readiness,
      status: (blockersP0.length > 0 || redViolated.length > 0) ? 'blocked'
        : (readiness >= 85 ? 'ready' : 'wip')
    };
  }

  /* ---------------- 路由 / 视图 ---------------- */
  const VIEWS = {
    overview: { title: '总览 / Hub 锁定', desc: '竞赛级质量控制中枢：锁定范围、交付物与允许的下一步模块', render: viewOverview },
    hubdesk: { title: 'Hub 作战台', desc: '真实工件（hub_state.json / dag.md / 登记表）与面板状态的一致性核对、裁定台账与阻塞处置', render: viewHubDesk },
    skills: { title: '技能矩阵', desc: 'My-MathModeling-skills 的 14 个 math-* 技能与其触发条件、产出工件', render: viewSkills },
    pipeline: { title: '全链路阶段', desc: '从题面到提交的 9 个阶段，每阶段绑定对应模块与门禁', render: viewPipeline },
    registries: { title: '证据登记表', desc: '8 张核心工件登记表：声明 / 结果 / PoC / 运行 / 诊断 / 图表 / 一致性 / 审查', render: viewRegistries },
    gates: { title: '门禁 / 红线', desc: '事件触发门禁、Hub 红线与自动断链检测', render: viewGates },
    routing: { title: '任务路由', desc: '按任务内容路由到最小阻塞模块（路由是许可，不是证明）', render: viewRouting },
    review: { title: '评委视角审查', desc: '六维评分风险映射与 QC 输出生成', render: viewReview },
    finalgate: { title: '最终提交门禁', desc: '提交包就绪度、匿名性、AI 披露与官方规则合规', render: viewFinalGate },
    export: { title: '导出 / 交付', desc: '一键导出状态、登记表 CSV、hub_state.json 与审查报告', render: viewExport }
  };

  let currentView = 'overview';
  let currentReg = 'claim_ledger';

  function setView(v) {
    if (!VIEWS[v]) v = 'overview';
    currentView = v;
    try { if (location.hash.slice(1) !== v) history.replaceState(null, '', '#' + v); } catch (e) { }
    $$('#nav .nav-item').forEach(function (b) { b.classList.toggle('active', b.dataset.view === v); });
    $('#pageTitle').textContent = VIEWS[v].title;
    $('#pageDesc').textContent = VIEWS[v].desc;
    render();
  }

  function render() {
    updateShell();
    const html = VIEWS[currentView].render();
    $('#view').innerHTML = typeof html === 'string' ? html : '';
    if (typeof html !== 'string') html && $('#view').appendChild(html);
  }

  function updateShell() {
    const m = metrics();
    $('#miniScore').textContent = m.readiness + '%';
    $('#miniBar').style.width = m.readiness + '%';
    const hb = $('#navBadgeHub');
    if (hb) {
      const ao = (art().blockers || []).filter(function (b) { return !b.resolved; }).length;
      hb.textContent = ao;
      hb.style.background = ao ? 'rgba(248,113,113,.28)' : '';
      hb.title = '真实工件中未解阻塞 ' + ao + ' 项';
    }
    const pill = $('#globalStatus');
    if (m.status === 'blocked') { pill.className = 'status-pill danger'; pill.textContent = '阻塞 ' + (m.blockersP0.length + m.redViolated.length) + ' 项'; }
    else if (m.status === 'ready') { pill.className = 'status-pill ok'; pill.textContent = '论文级候选'; }
    else { pill.className = 'status-pill warn'; pill.textContent = '进行中 · ' + m.readiness + '%'; }
  }

  /* ============================================================
   * 视图 1：总览 / Hub 锁定
   * ============================================================ */
  function viewOverview() {
    const m = metrics();
    const h = state.hub;
    const dt = (m.claims.length + m.results.length + m.figures.length);
    const t = [
      stat('论文级就绪度', m.readiness + '%', '由门禁/阶段/声明/结果加权', m.readiness >= 85 ? 'ok' : (m.status === 'blocked' ? 'danger' : 'warn')),
      stat('声明核验', m.claimVerified + ' / ' + m.claims.length, 'paper-ready ' + m.claimPaper + ' 条', m.claims.length && m.claimVerified === m.claims.length ? 'ok' : 'warn'),
      stat('结果冻结', m.resFrozen + ' / ' + m.results.length, '已核验且已冻结', m.results.length && m.resFrozen === m.results.length ? 'ok' : 'warn'),
      stat('未解阻塞', m.blockersOpen.length, 'P0 ' + m.blockersP0.length + ' · 红线 ' + m.redViolated.length, (m.blockersP0.length || m.redViolated.length) ? 'danger' : 'ok')
    ].join('');

    const stageOpts = D.STAGES.map(function (s) {
      return '<option value="' + s.id + '"' + (h.stage === s.id ? ' selected' : '') + '>' + s.id + ' · ' + esc(s.name) + '</option>';
    }).join('');

    const modOpts = D.SKILLS.map(function (s) {
      return '<option value="' + s.id + '"' + (h.allowedNextModule === s.id ? ' selected' : '') + '>' + s.slug + ' · ' + esc(s.name) + '</option>';
    }).join('');

    const stageIdx = D.STAGES.findIndex(function (s) { return s.id === h.stage; });
    const stage = D.STAGES[stageIdx] || D.STAGES[0];

    return `
    <div class="grid g-4 mb-16">${t}</div>

    <div class="grid g-2-1 mb-16">
      <div class="card">
        <div class="card-head"><h3>项目档案 <span class="sub">Startup Lock 基础信息</span></h3></div>
        <div class="card-body">
          <div class="grid g-2">
            ${field('项目名称', 'meta.projectName', state.meta.projectName, '如：XX城市交通信号优化')}
            ${field('竞赛类型', 'meta.contest', state.meta.contest)}
            ${field('题号', 'meta.problemId', state.meta.problemId, '如：2026-A')}
            ${field('队伍 / 队号', 'meta.team', state.meta.team)}
            ${field('开始时间', 'meta.startDate', state.meta.startDate, '', 'date')}
            ${field('截止时间', 'meta.deadline', state.meta.deadline, '', 'date')}
          </div>
          <div class="hr"></div>
          <div class="grid g-2">
            <div class="field">
              <label>当前阶段 <span class="hint">决定下游允许的模块</span></label>
              <select class="input" data-bind="hub.stage">${stageOpts}</select>
            </div>
            <div class="field">
              <label>允许的下一步模块 <span class="hint">Allowed next module</span></label>
              <select class="input" data-bind="hub.allowedNextModule">${modOpts}</select>
            </div>
          </div>
          <div class="note info">当前阶段 <b>${stage.id}</b>：${esc(stage.desc)}<br>建议模块：${stage.modules.map(function (x) { return '<span class="badge brand">' + x + '</span>'; }).join(' ')}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3>Hub 状态锁</h3></div>
        <div class="card-body">
          ${field('激活子问', 'hub.activeSubquestion', h.activeSubquestion, '如：问题二')}
          <div class="field">
            <label>合规门禁</label>
            <select class="input" data-bind="hub.compliance">${optList(['unknown', 'pass', 'blocked'], h.compliance)}</select>
          </div>
          <div class="field">
            <label>AI 使用披露</label>
            <select class="input" data-bind="hub.aiDisclosure">${optList(['unknown', 'required-pending', 'disclosed', 'not-required'], h.aiDisclosure)}</select>
          </div>
          <div class="field" style="margin-bottom:0">
            <label>预算 / 时间门禁</label>
            <select class="input" data-bind="hub.budget">${optList(['unknown', 'on-track', 'at-risk', 'over'], h.budget)}</select>
          </div>
        </div>
      </div>
    </div>

    <div class="grid g-2 mb-16">
      <div class="card">
        <div class="card-head"><h3>必需交付物矩阵 <span class="sub">deliverable_matrix</span></h3>
          <button class="btn sm" data-action="add-deliverable">+ 新增</button></div>
        <div class="card-body tight">
          ${deliverableTable(h.deliverables)}
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3>未解阻塞项 <span class="sub">违反门禁 = 阻塞项</span></h3>
          <button class="btn sm" data-action="add-blocker">+ 新增</button></div>
        <div class="card-body tight">
          ${blockerList(m.blockers)}
        </div>
      </div>
    </div>

    <div class="grid g-3 mb-16">
      ${chipCard('统一术语', 'unifiedWording', h.unifiedWording, 'add-wording')}
      ${chipCard('论文级结论', 'paperReady', h.paperReady, 'add-paper', 'ok')}
      ${chipCard('候选 / 中间内容', 'candidateOnly', h.candidateOnly, 'add-candidate', 'warn')}
    </div>

    <div class="card">
      <div class="card-head"><h3>证据链概览</h3><span class="sub">记录总数 ${dt}</span></div>
      <div class="card-body">
        <div class="grid g-4">
          ${miniStat('声明台账', m.claims.length, m.claimVerified + ' 已核验')}
          ${miniStat('结果登记', m.results.length, m.resFrozen + ' 已冻结')}
          ${miniStat('图表证据', m.figures.length, m.figPass + ' 视觉通过')}
          ${miniStat('一致性审计', m.audit.length, m.auditBad + ' 处不一致')}
        </div>
        <div class="mt-16">
          <div class="section-title">下一步建议</div>
          <div class="list-lines">
            ${nextSteps(m).map(function (s, i) { return '<div class="line-item"><span class="n">' + (i + 1) + '</span><div>' + s + '</div></div>'; }).join('')}
          </div>
        </div>
      </div>
    </div>`;
  }

  function stat(k, v, d, kind) {
    return '<div class="stat ' + (kind || '') + '"><div class="k">' + esc(k) + '</div><div class="v">' + esc(v) + '</div><div class="d">' + esc(d) + '</div></div>';
  }
  function miniStat(k, v, d) {
    return '<div><div class="k" style="font-size:11.5px;color:var(--text-3)">' + esc(k) + '</div>' +
      '<div style="font-size:19px;font-weight:700">' + v + '</div>' +
      '<div style="font-size:11.5px;color:var(--text-3)">' + esc(d) + '</div></div>';
  }
  function field(label, bind, val, hint, type) {
    return '<div class="field"><label>' + esc(label) + (hint ? '<span class="hint">' + esc(hint) + '</span>' : '') + '</label>' +
      '<input class="input" type="' + (type || 'text') + '" data-bind="' + bind + '" value="' + esc(val || '') + '"></div>';
  }
  function optList(list, cur) {
    return list.map(function (o) { return '<option value="' + esc(o) + '"' + (cur === o ? ' selected' : '') + '>' + esc(o) + '</option>'; }).join('');
  }
  function chipCard(title, key, arr, action, kind) {
    arr = arr || [];
    return '<div class="card"><div class="card-head"><h3>' + esc(title) + ' <span class="sub">' + arr.length + '</span></h3>' +
      '<button class="btn sm" data-action="' + action + '">+ 添加</button></div>' +
      '<div class="card-body tight"><div class="chips">' +
      (arr.length ? arr.map(function (v, i) {
        return '<span class="chip ' + (kind || '') + '">' + esc(v) + '<button data-action="del-chip" data-key="' + key + '" data-i="' + i + '">&times;</button></span>';
      }).join('') : '<span class="empty" style="padding:10px">暂无</span>') +
      '</div></div></div>';
  }

  function deliverableTable(rows) {
    if (!rows.length) return '<div class="empty"><span class="big">▢</span>尚未锁定交付物。先跑 math-problem-reader 首读题面。</div>';
    return '<div class="table-wrap" style="max-height:none"><table class="tbl"><thead><tr>' +
      '<th>子问</th><th>必需交付物</th><th>状态</th><th class="actions"></th></tr></thead><tbody>' +
      rows.map(function (r, i) {
        return '<tr>' +
          '<td><input data-dl="' + i + '" data-k="sub" value="' + esc(r.sub) + '"></td>' +
          '<td><input data-dl="' + i + '" data-k="deliverable" value="' + esc(r.deliverable) + '"></td>' +
          '<td><select data-dl="' + i + '" data-k="status">' + optList(['pending', 'wip', 'done'], r.status) + '</select></td>' +
          '<td class="actions"><button data-action="del-deliverable" data-i="' + i + '">&times;</button></td></tr>';
      }).join('') + '</tbody></table></div>';
  }

  function blockerList(rows) {
    if (!rows.length) return '<div class="empty"><span class="big">✓</span>当前无阻塞项，可继续下游工作。</div>';
    return '<div class="list-lines">' + rows.map(function (b, i) {
      const sev = b.severity === 'P0' ? 'danger' : (b.severity === 'P1' ? 'warn' : 'plain');
      return '<div class="line-item" style="align-items:center">' +
        '<span class="badge ' + sev + '">' + esc(b.severity) + '</span>' +
        '<div style="flex:1"><b style="font-size:12.6px">' + esc(b.desc) + '</b>' +
        '<div style="font-size:11.4px;color:var(--text-3)">负责模块 ' + esc(b.module || 'math-hub') + (b.stop ? ' · 停止条件：' + esc(b.stop) : '') + '</div></div>' +
        '<button class="btn sm ' + (b.resolved ? '' : 'primary') + '" data-action="toggle-blocker" data-i="' + i + '">' + (b.resolved ? '已解决' : '标记解决') + '</button>' +
        '<button class="btn sm danger-text" data-action="del-blocker" data-i="' + i + '">&times;</button>' +
        '</div>';
    }).join('') + '</div>';
  }

  function nextSteps(m) {
    const s = [];
    if (!state.meta.problemId) s.push('先在「项目档案」填写竞赛与题号，完成 Startup Lock。');
    if (!state.hub.deliverables.length) s.push('跑 <code class="mono">math-problem-reader</code> 锁定 deliverable_matrix（每个分问的必需交付物）。');
    if (m.claims.length && m.claimVerified < m.claims.length) s.push('推进 <code class="mono">math-code</code> / <code class="mono">math-hub</code>：核验剩余 ' + (m.claims.length - m.claimVerified) + ' 条声明。');
    if (m.results.length && m.resFrozen < m.results.length) s.push('推进 <code class="mono">math-code</code>：冻结剩余 ' + (m.results.length - m.resFrozen) + ' 条结果为 paper-ready。');
    if (m.figures.length && m.figPass < m.figures.length) s.push('跑 <code class="mono">math-figure</code> 视觉就绪检查：' + (m.figures.length - m.figPass) + ' 张图待通过。');
    if (m.auditBad) s.push('跑 <code class="mono">math-consistency</code> 修复 ' + m.auditBad + ' 处不一致。');
    if (m.blockersP0.length || m.redViolated.length) s.push('本轮存在 P0/红线阻塞，先跑 <code class="mono">math-hub</code> QC 定位最小修复项。');
    if (!m.reviewOk || m.review.length < 5) s.push('跑 <code class="mono">math-review</code> 补齐 ≥5 条 review_pass_items。');
    if (!s.length) s.push('各门禁暂无硬阻塞。跑 <code class="mono">math-hub</code> final gate 做最终提交判定。');
    return s.slice(0, 5);
  }

  /* ============================================================
   * 视图 1b：Hub 作战台（真实工件 ↔ 面板 一致性核对）
   * ============================================================ */
  var hubSync = { live: false, at: '' };

  function art() { return D.HUB_ARTIFACT || {}; }

  function dagBadge(st) {
    return st === 'done' ? 'ok' : (st === 'ready' ? 'cyan' : (st === 'partial' ? 'warn' : 'plain'));
  }

  function hubDiff() {
    const a = art(), h = state.hub, m = metrics();
    const openA = (a.blockers || []).filter(function (b) { return !b.resolved; }).length;
    const openH = (h.blockers || []).filter(function (b) { return !b.resolved; }).length;
    const L = a.lock || {}, G = a.gates || {};
    const rows = [
      ['阶段 stage', h.stage, L.stage],
      ['允许的下一步模块', h.allowedNextModule, L.allowedNextModule],
      ['激活子问', h.activeSubquestion, L.activeSubquestion],
      ['合规门禁', h.compliance, G.compliance],
      ['AI 使用披露', h.aiDisclosure, G.aiDisclosure],
      ['预算 / 时间门禁', h.budget, G.budget],
      ['统一术语条数', (h.unifiedWording || []).length, (a.unifiedWording || []).length],
      ['候选内容条数', (h.candidateOnly || []).length, (a.candidateOnly || []).length],
      ['未解阻塞数', openH, openA],
      ['交付物条数', (h.deliverables || []).length, (a.deliverables || []).length],
      ['就绪度', m.readiness + '%', (a.readiness != null ? a.readiness + '%' : '—')]
    ];
    return rows.map(function (r) {
      return { k: r[0], panel: String(r[1]), file: String(r[2]), same: String(r[1]) === String(r[2]) };
    });
  }

  function viewHubDesk() {
    const a = art();
    const rows = hubDiff();
    const bad = rows.filter(function (r) { return !r.same; }).length;
    const open = (a.blockers || []).filter(function (b) { return !b.resolved; });
    const p0 = open.filter(function (b) { return b.severity === 'P0'; }).length;
    const live = hubSync.live;

    const stats = [
      stat('工件阶段', (a.lock || {}).stage || '—', ((a.lock || {}).problemId || '') + ' · ' + ((a.lock || {}).activeSubquestion || ''), 'ok'),
      stat('Hub 裁定', (a.adjudications || []).length, '全部已裁定并冻结', 'ok'),
      stat('未解阻塞', open.length, 'P0 ' + p0 + ' · P1 ' + (open.length - p0), p0 ? 'danger' : 'warn'),
      stat('工件就绪度', (a.readiness != null ? a.readiness + '%' : '—'), 'verdict: ' + (a.verdict || '—'), 'warn')
    ].join('');

    const diffRows = rows.map(function (r) {
      return '<tr><td style="padding:8px 11px;font-size:12.2px">' + esc(r.k) + '</td>' +
        '<td style="padding:8px 11px" class="mono">' + esc(r.panel) + '</td>' +
        '<td style="padding:8px 11px" class="mono">' + esc(r.file) + '</td>' +
        '<td style="padding:8px 11px"><span class="badge ' + (r.same ? 'ok' : 'danger') + '">' + (r.same ? '一致' : '不一致') + '</span></td></tr>';
    }).join('');

    const blkRows = open.length ? open.map(function (b) {
      const sev = b.severity === 'P0' ? 'danger' : 'warn';
      return '<div class="line-item"><span class="badge ' + sev + '">' + esc(b.severity) + '</span>' +
        '<div style="flex:1"><b style="font-size:12.5px">' + esc(b.id) + (b.from ? '（' + esc(b.from) + '）' : '') + '</b>' +
        '<div style="font-size:12.2px;color:var(--text-2);margin-top:3px">' + esc(b.desc) + '</div>' +
        '<div style="font-size:11.4px;color:var(--text-3);margin-top:3px">负责模块 <span class="mono">' + esc(b.module || '') + '</span></div>' +
        '<div style="font-size:11.4px;color:var(--warn);margin-top:3px">停止条件：' + esc(b.stop || '—') + '</div>' +
        '<div style="font-size:11.3px;color:var(--text-3);margin-top:2px">证据：' + esc(b.evidence || '—') + '</div></div></div>';
    }).join('') : '<div class="empty"><span class="big">✓</span>工件中无未解阻塞项。</div>';

    const adjRows = (a.adjudications || []).map(function (q) {
      return '<tr><td style="padding:9px 11px;white-space:nowrap;vertical-align:top"><span class="badge brand mono">' + esc(q.id) + '</span></td>' +
        '<td style="padding:9px 11px"><b style="font-size:12.3px">' + esc(q.item) + '</b>' +
        '<div style="font-size:11.6px;color:var(--text-2);margin-top:3px">采纳：' + esc(q.decision) + '</div>' +
        '<div style="font-size:11.4px;color:var(--text-3);margin-top:2px">否决：' + esc(q.rejected || '—') + '</div></td>' +
        '<td style="padding:9px 11px;white-space:nowrap;font-size:11.5px;color:var(--text-3);vertical-align:top">' + esc(q.decidedAt || '') + '</td></tr>';
    }).join('');

    const dagRows = (D.DAG_NODES || []).map(function (n) {
      return '<tr><td style="padding:7px 11px" class="mono">' + esc(n.id) + '</td>' +
        '<td style="padding:7px 11px;white-space:nowrap"><span class="mono" style="font-size:11.4px">' + esc(n.module) + '</span></td>' +
        '<td style="padding:7px 11px;font-size:12.1px">' + esc(n.task) + '</td>' +
        '<td style="padding:7px 11px"><span class="badge ' + dagBadge(n.status) + '">' + esc(n.status) + '</span></td></tr>';
    }).join('');

    const artRows = (D.S3_ARTIFACTS || []).map(function (f) {
      return '<div class="line-item"><span class="badge cyan" style="font-size:10.4px;white-space:nowrap">' + esc(f.kind) + '</span>' +
        '<div style="flex:1"><div class="mono" style="font-size:11.8px">' + esc(f.path) + '</div>' +
        '<div style="font-size:11.5px;color:var(--text-3);margin-top:2px">' + esc(f.note) + '</div></div></div>';
    }).join('');

    const candRows = (a.candidateOnly || []).length ? (a.candidateOnly || []).map(function (c) {
      return '<div class="line-item"><span class="badge warn">候选</span><div style="flex:1;font-size:12.1px">' + esc(c) + '</div></div>';
    }).join('') : '<div class="empty" style="padding:14px">无</div>';

    return `
    <div class="grid g-4 mb-16">${stats}</div>

    <div class="card mb-16">
      <div class="card-head"><h3>真实工件同步 <span class="sub">${esc(a.source || 'artifacts/handoff/hub_state.json')}</span></h3>
        <span class="split">
          <span class="badge ${live ? 'ok' : 'warn'}">${live ? '实时拉取' : '内置快照'}</span>
          <button class="btn sm" data-action="sync-hub">重新同步</button>
          <button class="btn sm" data-action="apply-hub">工件写回面板</button>
          <button class="btn sm ghost" data-action="copy-hub-snapshot">复制工件 JSON</button>
        </span></div>
      <div class="card-body">
        <div class="note info">快照时间 <b>${esc(hubSync.at || a.syncedAt || '—')}</b>。本视图展示的是 <b>artifacts/ 下的真实工件</b>，与面板 localStorage 状态相互独立；两者不一致即视为跨工件断链（rl7），须由 <span class="mono">math-hub</span> 复核后回写。<br>若以 <span class="mono">file://</span> 打开，浏览器禁止读取本地文件，请改用本地 HTTP 服务（如 <span class="mono">python -m http.server</span>）后再点「重新同步」。</div>
      </div>
    </div>

    <div class="grid g-2 mb-16">
      <div class="card">
        <div class="card-head"><h3>工件 ↔ 面板 一致性核对 <span class="sub">不一致即断链</span></h3>
          <span class="badge ${bad ? 'danger' : 'ok'}">${bad ? bad + ' 项不一致' : '全部一致'}</span></div>
        <div class="card-body tight">
          <div class="table-wrap" style="max-height:none"><table class="tbl"><thead><tr>
            <th>核对项</th><th>面板状态</th><th>真实工件</th><th>结论</th></tr></thead>
            <tbody>${diffRows}</tbody></table></div>
          <div style="padding:11px 13px">
            <div class="note"><b>已知口径差异（须 hub 复核，不得静默）：</b>「就绪度」在两侧使用了<b>不同公式</b>——面板为 <span class="mono" style="font-size:11.4px">32% 门禁 + 18% 阶段 + 15% 声明 + 15% 结果 + 10% 图 + 10% 无 P0/红线</span>，而 <span class="mono">hub_state.json</span> 的 <span class="mono">readinessFormula</span> 为 <span class="mono" style="font-size:11.4px">20% 阶段 + 25% 门禁 + 20% 声明 + 20% 结果 + 15% 图（未解 P0 时封顶 5%）</span>。以工件为准；该行恒为「不一致」属预期。<br>其余各项点击「工件写回面板」后应全部转为「一致」。</div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3>未解阻塞项 <span class="sub">来自真实工件</span></h3>
          <span class="badge ${p0 ? 'danger' : 'warn'}">${open.length} 项</span></div>
        <div class="card-body tight">${blkRows}</div>
      </div>
    </div>

    <div class="card mb-16">
      <div class="card-head"><h3>Hub 裁定台账 <span class="sub">adjudications</span></h3>
        <span class="sub">${(a.adjudications || []).length} 条 · 已冻结，下游不得自行更改</span></div>
      <div class="card-body tight">
        <div class="table-wrap" style="max-height:none"><table class="tbl"><thead><tr>
          <th>编号</th><th>争议项 / 采纳与否决</th><th>裁定日</th></tr></thead>
          <tbody>${adjRows}</tbody></table></div>
      </div>
    </div>

    <div class="grid g-2 mb-16">
      <div class="card">
        <div class="card-head"><h3>DAG 节点状态 <span class="sub">dag.md 快照</span></h3></div>
        <div class="card-body tight">
          <div class="table-wrap"><table class="tbl"><thead><tr>
            <th>节点</th><th>模块</th><th>任务</th><th>状态</th></tr></thead>
            <tbody>${dagRows}</tbody></table></div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h3>已产出工件 <span class="sub">${(D.S3_ARTIFACTS || []).length} 件</span></h3></div>
        <div class="card-body tight"><div class="list-lines">${artRows}</div></div>
      </div>
    </div>

    <div class="card">
      <div class="card-head"><h3>候选 / 不得进正文 <span class="sub">candidateOnly ${(a.candidateOnly || []).length} 条</span></h3></div>
      <div class="card-body"><div class="list-lines mb-16">${candRows}</div>
        <div class="hr"></div>
        <div class="section-title">就绪度口径与判定</div>
        <div style="font-size:12.2px;color:var(--text-2)"><b>公式：</b><span class="mono" style="font-size:11.6px">${esc(a.readinessFormula || '—')}</span></div>
        <div class="note mt-12">${esc(a.verdictNote || '—')}</div>
      </div>
    </div>`;
  }

  function applyArtifactToPanel() {
    const a = art(), L = a.lock || {}, G = a.gates || {};
    state.hub.stage = L.stage || state.hub.stage;
    state.hub.allowedNextModule = L.allowedNextModule || state.hub.allowedNextModule;
    state.hub.activeSubquestion = L.activeSubquestion || state.hub.activeSubquestion;
    state.hub.compliance = G.compliance || state.hub.compliance;
    state.hub.aiDisclosure = G.aiDisclosure || state.hub.aiDisclosure;
    state.hub.budget = G.budget || state.hub.budget;
    if (a.unifiedWording) state.hub.unifiedWording = clone(a.unifiedWording);
    if (a.candidateOnly) state.hub.candidateOnly = clone(a.candidateOnly);
    if (a.paperReadyConclusions) state.hub.paperReady = clone(a.paperReadyConclusions);
    if (a.blockers) state.hub.blockers = clone(a.blockers);
    if (a.deliverables) state.hub.deliverables = clone(a.deliverables);
    state.stages = state.stages || {};
    const idx = D.STAGES.findIndex(function (s) { return s.id === state.hub.stage; });
    for (let i = 0; i <= idx; i++) state.stages[D.STAGES[i].id] = 'done';
    save(); render();
    toast('已按真实工件回写面板：阶段 / 模块 / 术语 / 候选 / 阻塞 / 交付物', 'ok');
  }

  function syncHubArtifact() {
    if (!window.fetch || location.protocol === 'file:') {
      toast('file:// 下浏览器禁止读取本地文件，请用本地 HTTP 服务打开本页面', 'warn');
      return;
    }
    fetch('artifacts/handoff/hub_state.json', { cache: 'no-store' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (j) {
        if (!j || !j.lock) throw new Error('缺少 lock 字段');
        D.HUB_ARTIFACT = j;
        hubSync.live = true;
        hubSync.at = (j.generatedAt || '') + ' · 实时拉取 ' + new Date().toLocaleTimeString();
        toast('已同步 artifacts/handoff/hub_state.json', 'ok');
        render();
      })
      .catch(function (e) { toast('同步失败：' + e.message + '（回落到内置快照）', 'danger'); });
  }

  /* ============================================================
   * 视图 2：技能矩阵
   * ============================================================ */
  function viewSkills() {
    const groups = [['hub', '枢纽'], ['stage', '链路主技能'], ['gate', '质量门禁'], ['support', '支撑技能']];
    let html = '<div class="note info mb-16">这 14 个 <code class="mono">math-*</code> 技能是一组<b>按事件触发</b>的专业技能——随叫随用、少打扰、不被固定流程绑架。点击任意卡片查看触发条件、产出工件与上下游依赖。</div>';
    groups.forEach(function (g) {
      const list = D.SKILLS.filter(function (s) { return s.kind === g[0]; });
      if (!list.length) return;
      html += '<div class="section-title mt-16">' + g[1] + ' · ' + list.length + '</div>';
      html += '<div class="skill-grid mb-16">' + list.map(skillCard).join('') + '</div>';
    });
    return html;
  }

  function skillCard(s) {
    const ico = s.slug.replace('math-', '').slice(0, 2).toUpperCase();
    const kindBadge = { hub: 'brand', stage: 'cyan', gate: 'warn', support: 'plain' }[s.kind];
    return '<div class="skill-card' + (s.kind === 'hub' ? ' hub-card' : '') + '" data-action="open-skill" data-id="' + s.id + '">' +
      '<div class="sc-top"><div class="sc-ico">' + ico + '</div>' +
      '<div style="flex:1"><h4>' + esc(s.name) + '</h4><span class="slug">' + s.slug + '</span></div>' +
      '<span class="badge ' + kindBadge + '">' + s.kind + '</span></div>' +
      '<p class="sc-desc">' + esc(s.role) + '</p>' +
      '<div class="sc-tags">' + s.triggers.slice(0, 3).map(function (t) { return '<span class="badge plain">' + esc(t) + '</span>'; }).join('') + '</div>' +
      '</div>';
  }

  function openSkill(id) {
    const s = D.skillById(id);
    if (!s) return;
    const body =
      '<div class="note info mb-16">' + esc(s.role) + '</div>' +
      '<div class="section-title">触发条件</div><div class="chips mb-16">' + s.triggers.map(function (t) { return '<span class="badge brand">' + esc(t) + '</span>'; }).join('') + '</div>' +
      '<div class="section-title">产出工件</div><ul style="margin:0 0 16px 18px;font-size:12.8px">' + s.outputs.map(function (o) { return '<li class="mono">' + esc(o) + '</li>'; }).join('') + '</ul>' +
      (s.modes ? '<div class="section-title">运行模式</div><div class="chips mb-16">' + s.modes.map(function (x) { return '<span class="badge cyan">' + esc(x) + '</span>'; }).join('') + '</div>' : '') +
      '<div class="grid g-2">' +
      '<div><div class="section-title">上游依赖</div>' + depList(s.upstream) + '</div>' +
      '<div><div class="section-title">下游可路由</div>' + depList(s.downstream) + '</div></div>' +
      (s.refs && s.refs.length ? '<div class="section-title mt-16">参考文件</div><div class="chips">' + s.refs.map(function (r) { return '<span class="badge plain mono">' + esc(r) + '</span>'; }).join('') + '</div>' : '') +
      (s.scripts && s.scripts.length ? '<div class="section-title mt-16">随附脚本</div><div class="chips">' + s.scripts.map(function (r) { return '<span class="badge cyan mono">' + esc(r) + '</span>'; }).join('') + '</div>' : '') +
      '<div class="hr"></div><div class="section-title">交付给 AI Agent 的触发指令</div>' +
      '<pre class="code">' + esc('使用 ' + s.slug + ' 技能：请针对当前赛题，' + s.triggers[0] + '，并输出 ' + s.outputs.join(' / ') + '。') + '</pre>';
    openModal('<span>' + esc(s.name) + '</span> <span class="slug">' + s.slug + '</span>', body,
      '<button class="btn" data-action="close-modal">关闭</button>' +
      '<button class="btn primary" data-action="copy-skill" data-id="' + s.id + '">复制触发指令</button>');
  }
  function depList(arr) {
    if (!arr || !arr.length) return '<div style="font-size:12.5px;color:var(--text-3)">—</div>';
    return '<div class="chips">' + arr.map(function (x) { return '<span class="badge plain mono">' + esc(x) + '</span>'; }).join('') + '</div>';
  }

  /* ============================================================
   * 视图 3：全链路阶段
   * ============================================================ */
  function viewPipeline() {
    state.stages = state.stages || {};
    return '<div class="note mb-16">阶段是<b>参考链路</b>而非强制流程：事件门禁决定何时必须回到 <code class="mono">math-hub</code> 做 QC。点击右侧按钮推进阶段状态。</div>' +
      '<div class="pipeline">' + D.STAGES.map(function (s, i) {
        const st = state.stages[s.id] || (state.hub.stage === s.id ? 'active' : 'pending');
        const cls = st === 'done' ? 'done' : (st === 'active' ? 'active' : '');
        return '<div class="stage ' + cls + '">' +
          '<div class="stage-num">' + (st === 'done' ? '✓' : i) + '</div>' +
          '<div class="stage-main">' +
          '<h4>' + s.id + ' · ' + esc(s.name) + ' ' + statusBadge(st) + '</h4>' +
          '<p>' + esc(s.desc) + '</p>' +
          '<div class="stage-mods">' + s.modules.map(function (mm) {
            const sk = D.skillById(mm);
            return '<span class="badge ' + (sk && sk.kind === 'hub' ? 'brand' : 'cyan') + ' mono" data-action="open-skill" data-id="' + mm + '" style="cursor:pointer">' + mm + '</span>';
          }).join('') + '</div></div>' +
          '<div class="stage-ctrl">' +
          '<select class="input" style="width:120px" data-stage="' + s.id + '">' + optList(['pending', 'active', 'done'], st) + '</select>' +
          (st !== 'done' ? '<button class="btn sm primary" data-action="stage-done" data-id="' + s.id + '">标记完成</button>' : '<button class="btn sm" data-action="stage-reopen" data-id="' + s.id + '">重新打开</button>') +
          '</div></div>';
      }).join('') + '</div>';
  }
  function statusBadge(st) {
    const map = { pending: ['plain', '未开始'], active: ['brand', '进行中'], done: ['ok', '已完成'] };
    const v = map[st] || map.pending;
    return '<span class="badge ' + v[0] + '">' + v[1] + '</span>';
  }

  /* ============================================================
   * 视图 4：证据登记表
   * ============================================================ */
  function viewRegistries() {
    const r = D.registryById(currentReg);
    const rows = reg(currentReg);
    const counts = D.REGISTRIES.map(function (x) { return '<span class="badge ' + (x.id === currentReg ? 'brand' : 'plain') + '">' + x.name + ' ' + reg(x.id).length + '</span>'; }).join(' ');

    let head = '<div class="tabs">' + D.REGISTRIES.map(function (x) {
      return '<button class="tab' + (x.id === currentReg ? ' active' : '') + '" data-action="switch-reg" data-id="' + x.id + '">' + esc(x.name) + '</button>';
    }).join('') + '</div>';

    let table;
    if (!rows.length) {
      table = '<div class="empty"><span class="big">▤</span>「' + esc(r.name) + '」暂无记录。<br>点击「+ 新增行」开始登记，或从 CSV 导入既有登记表。</div>';
    } else {
      table = '<div class="table-wrap"><table class="tbl"><thead><tr>' +
        r.columns.map(function (c) { return '<th>' + esc(c.label) + '<span class="col-key">' + esc(c.key) + '</span></th>'; }).join('') +
        '<th class="actions"></th></tr></thead><tbody>' +
        rows.map(function (row, ri) {
          return '<tr>' + r.columns.map(function (c) {
            const v = esc(row[c.key] == null ? '' : row[c.key]);
            if (c.options) {
              return '<td><select data-reg="' + r.id + '" data-row="' + ri + '" data-col="' + c.key + '">' +
                '<option value=""></option>' + c.options.map(function (o) { return '<option' + (String(row[c.key]) === o ? ' selected' : '') + '>' + esc(o) + '</option>'; }).join('') +
                '</select></td>';
            }
            return '<td><input data-reg="' + r.id + '" data-row="' + ri + '" data-col="' + c.key + '" value="' + v + '"' + (c.wide ? ' style="min-width:220px"' : '') + '></td>';
          }).join('') +
            '<td class="actions"><button data-action="del-row" data-reg="' + r.id + '" data-row="' + ri + '">&times;</button></td></tr>';
        }).join('') + '</tbody></table></div>';
    }

    return head +
      '<div class="card mb-16"><div class="card-head"><h3>' + esc(r.name) + ' <span class="sub mono">' + r.file + '</span></h3>' +
      '<span class="badge">负责模块 ' + r.owner + '</span></div>' +
      '<div class="card-body tight"><p style="font-size:12.6px;color:var(--text-2);margin-bottom:12px">' + esc(r.desc) + '</p>' +
      '<div class="split mb-16">' +
      '<button class="btn primary sm" data-action="add-row">+ 新增行</button>' +
      '<button class="btn sm" data-action="import-csv">导入 CSV</button>' +
      '<button class="btn sm" data-action="export-csv">导出 CSV</button>' +
      '<button class="btn sm" data-action="export-all-csv">导出全部 8 张</button>' +
      '<div class="spacer"></div>' +
      '<span class="status-pill">共 ' + rows.length + ' 条</span>' +
      '<button class="btn sm danger-text" data-action="clear-reg">清空本表</button>' +
      '</div>' + table + '</div></div>' +
      '<div class="card"><div class="card-head"><h3>登记表清单</h3></div><div class="card-body tight"><div class="chips">' + counts + '</div>' +
      '<div class="note mt-12">这 8 张 CSV 是 skill 之间传递证据的载体：<code class="mono">claim_ledger</code> → <code class="mono">result_registry</code> → <code class="mono">figure_evidence</code> → <code class="mono">consistency_audit</code> → <code class="mono">review_pass_items</code>。任何论文级声明都必须能沿链条回溯。</div></div></div>';
  }

  /* ============================================================
   * 视图 5：门禁 / 红线
   * ============================================================ */
  function viewGates() {
    const m = metrics();
    const autoChecks = autoDetect(m);

    return '<div class="grid g-3 mb-16">' +
      stat('事件门禁', D.EVENT_GATES.filter(function (g) { return state.gates[g.id]; }).length + ' / ' + D.EVENT_GATES.length, '已确认触发并完成 QC', 'ok') +
      stat('Hub 红线', m.redViolated.length, m.redViolated.length ? '存在违反，必须阻塞' : '全部清洁', m.redViolated.length ? 'danger' : 'ok') +
      stat('自动断链检测', autoChecks.filter(function (c) { return c.level === 'bad'; }).length, '由登记表自动推导', autoChecks.some(function (c) { return c.level === 'bad'; }) ? 'warn' : 'ok') +
      '</div>' +
      '<div class="grid g-2 mb-16">' +
      '<div class="card"><div class="card-head"><h3>事件门禁 <span class="sub">Event Gates · 触碰即需回 hub QC</span></h3></div>' +
      '<div class="card-body tight"><div class="check-list">' + D.EVENT_GATES.map(function (g) {
        return checkItem('event', g.id, state.gates[g.id], g.text, g.module, false);
      }).join('') + '</div></div></div>' +
      '<div class="card"><div class="card-head"><h3>Hub 红线 <span class="sub">Red Lines · 违反即阻塞</span></h3></div>' +
      '<div class="card-body tight"><div class="check-list">' + D.RED_LINES.map(function (r) {
        return checkItem('redline', r.id, state.redlines[r.id] === 'violated', r.text, null, true);
      }).join('') + '</div></div></div>' +
      '</div>' +
      '<div class="card"><div class="card-head"><h3>自动断链检测 <span class="sub">基于当前登记表实时推导</span></h3></div>' +
      '<div class="card-body tight"><div class="table-wrap" style="max-height:none"><table class="tbl"><thead><tr><th style="padding:9px 11px">检查</th><th style="padding:9px 11px">结果</th><th style="padding:9px 11px">说明</th></tr></thead><tbody>' +
      autoChecks.map(function (c) {
        const badge = c.level === 'bad' ? '<span class="badge danger">需处理</span>' : (c.level === 'warn' ? '<span class="badge warn">注意</span>' : '<span class="badge ok">通过</span>');
        return '<tr><td style="padding:9px 11px;font-weight:600">' + esc(c.name) + '</td><td style="padding:9px 11px">' + badge + '</td><td style="padding:9px 11px;color:var(--text-2)">' + c.msg + '</td></tr>';
      }).join('') +
      '</tbody></table></div>' +
      '<div class="note mt-12">检测规则对齐 skill 契约：论文级代码/写作前需 <code class="mono">problem_brief → deliverable_matrix → model_quality_review → model_handoff → math_verification → validation plan</code> 的完整链条；图必须绑定 claim 与结果来源。</div>' +
      '</div></div>';
  }

  function checkItem(kind, id, on, text, tag, block) {
    const attr = kind === 'event' ? 'data-gate' : 'data-redline';
    return '<div class="check-item' + (on ? ' on' : '') + (block ? ' block' : '') + '" data-action="toggle-check" ' + attr + '="' + id + '">' +
      '<span class="box">✓</span><div style="flex:1"><div class="ct">' + esc(text) + '</div>' +
      (tag ? '<div class="cd mono">→ ' + esc(tag) + '</div>' : '') + '</div></div>';
  }

  function autoDetect(m) {
    const out = [];
    const resMap = {}; m.results.forEach(function (r) { resMap[r.result_id] = r; });
    const claimMap = {}; m.claims.forEach(function (c) { claimMap[c.claim_id] = c; });

    // 1. 结果断链
    const orphanResults = m.results.filter(function (r) { return !r.run_id && r.verified !== 'Y'; });
    out.push({
      name: '结果是否有运行记录与核验',
      level: orphanResults.length ? 'bad' : 'ok',
      msg: orphanResults.length ? orphanResults.length + ' 条结果缺少运行号或未核验' : '所有结果均可回溯到运行记录'
    });

    // 2. 图绑定
    const orphanFigs = m.figures.filter(function (f) { return !f.claim_id || !f.result_ref; });
    out.push({
      name: '图是否绑定声明与结果来源',
      level: orphanFigs.length ? 'bad' : 'ok',
      msg: orphanFigs.length ? orphanFigs.length + ' 张图未绑定 claim_id / result_ref（漂亮但无证据）' : '每张图均绑定声明与结果来源'
    });

    // 3. 声明核验
    const unverifiedClaims = m.claims.filter(function (c) { return !yes(c.verified); });
    out.push({
      name: '论文级声明是否已核验',
      level: unverifiedClaims.length ? 'bad' : (m.claims.length ? 'ok' : 'warn'),
      msg: m.claims.length ? (unverifiedClaims.length ? unverifiedClaims.length + ' 条声明未核验，不得定稿' : '全部声明已核验') : '尚无声明记录，先跑 math-problem-reader / math-model'
    });

    // 4. 诊断
    const badDiag = m.diag.filter(function (d) { return !yes(d.passed); });
    out.push({
      name: '数值诊断是否全部通过',
      level: badDiag.length ? 'bad' : (m.diag.length ? 'ok' : 'warn'),
      msg: m.diag.length ? (badDiag.length ? badDiag.length + ' 项诊断未通过' : '收敛/残差/灵敏度/边界均通过') : '尚无诊断记录，正式运行前应有诊断'
    });

    // 5. 一致性
    out.push({
      name: '一致性审计是否存在未修复项',
      level: m.auditBad ? 'bad' : (m.audit.length ? 'ok' : 'warn'),
      msg: m.audit.length ? (m.auditBad ? m.auditBad + ' 处数值/单位/场景不一致' : '摘要/正文/表图/登记表一致') : '尚未做一致性审计'
    });

    // 6. PoC
    out.push({
      name: '是否完成真实数据 PoC',
      level: m.poc.length && m.pocPass === m.poc.length ? 'ok' : (m.poc.length ? 'warn' : 'warn'),
      msg: m.poc.length ? m.pocPass + '/' + m.poc.length + ' 个 PoC 通过（≤30 行真实数据验证）' : '正式建模前建议先做 ≤30 行真实数据 PoC'
    });

    // 7. 冻结数字
    out.push({
      name: '结果是否已冻结',
      level: m.results.length && m.resFrozen === m.results.length ? 'ok' : (m.results.length ? 'bad' : 'warn'),
      msg: m.results.length ? m.resFrozen + '/' + m.results.length + ' 条结果已冻结为 paper-ready' : '尚无可冻结结果'
    });

    // 8. 审查通过项
    out.push({
      name: '审查通过项是否 ≥5 条',
      level: m.reviewOk >= 5 ? 'ok' : 'bad',
      msg: '当前已修复通过项 ' + m.reviewOk + ' 条（最终稿要求 ≥5）'
    });

    // 9. 声明循环引用（模型名存在但无细节）
    out.push({
      name: '是否存在只有名字、无细节的模型',
      level: m.claims.some(function (c) { return c.claim_type === '模型结论' && !c.source_ref; }) ? 'bad' : 'ok',
      msg: '模型类声明需绑定变量/目标/约束/单位或结果 schema'
    });

    return out;
  }

  /* ============================================================
   * 视图 6：任务路由
   * ============================================================ */
  function viewRouting() {
    return '<div class="card mb-16"><div class="card-head"><h3>最小阻塞路由 <span class="sub">输入你现在的任务，匹配应调用的 skill</span></h3></div>' +
      '<div class="card-body"><div class="grid g-2">' +
      '<div class="field" style="margin-bottom:0"><label>任务描述</label>' +
      '<textarea class="input" id="routeQuery" placeholder="例如：需要核验摘要与结果表的数值是否一致"></textarea>' +
      '<div class="mt-12"><button class="btn primary sm" data-action="do-route">匹配模块</button> ' +
      '<button class="btn sm" data-action="clear-route">清空</button></div></div>' +
      '<div id="routeResult" style="font-size:12.8px;color:var(--text-3)">匹配结果将显示在这里。</div>' +
      '</div></div></div>' +
      '<div class="card"><div class="card-head"><h3>完整路由表 <span class="sub">来自 math-hub 路由规则</span></h3></div>' +
      '<div class="card-body tight">' + D.ROUTING.map(function (r) {
        const sk = D.skillById(r.module);
        return '<div class="route-row"><div class="route-task">' + esc(r.task) + '</div>' +
          '<span class="route-arrow">→</span>' +
          '<span class="route-mod badge ' + (sk && sk.kind === 'hub' ? 'brand' : 'cyan') + ' mono" data-action="open-skill" data-id="' + r.module + '" style="cursor:pointer">' + r.module + '</span></div>';
      }).join('') + '</div></div>' +
      '<div class="note info mt-16">关键原则：<b>路由是许可，不是证明</b>。下游模块只有在<b>上游门禁满足</b>时才能产出论文级输出。</div>';
  }

  function doRoute() {
    const q = ($('#routeQuery') && $('#routeQuery').value || '').trim();
    if (!q) { toast('请输入任务描述', 'warn'); return; }
    const scored = D.ROUTING.map(function (r) {
      let score = 0;
      r.task.split(/[、，,/\s]+/).forEach(function (w) {
        if (w.length >= 2 && q.indexOf(w) >= 0) score += 3;
      });
      const sk = D.skillById(r.module);
      if (sk) sk.triggers.forEach(function (t) { if (q.indexOf(t) >= 0) score += 4; });
      return { r: r, score: score };
    }).sort(function (a, b) { return b.score - a.score; });
    const top = scored.filter(function (s) { return s.score > 0; }).slice(0, 3);
    const box = $('#routeResult');
    if (!top.length) {
      box.innerHTML = '<div class="note">未匹配到明确模块，建议先跑 <span class="badge brand mono">math-hub</span> 做 QC 判定，再决定路由。</div>';
      return;
    }
    box.innerHTML = top.map(function (s, i) {
      const sk = D.skillById(s.r.module);
      return '<div class="line-item mb-16"><span class="n">#' + (i + 1) + '</span><div><b class="mono" style="color:var(--brand)">' + s.r.module + '</b>' +
        '<div style="margin:4px 0 6px">' + esc(s.r.task) + '</div>' +
        (sk ? '<div style="font-size:11.5px;color:var(--text-3)">产出：' + esc(sk.outputs.join(' / ')) + '</div>' : '') +
        '</div></div>';
    }).join('') + '<div class="accordion-note" style="font-size:11.5px;color:var(--text-3);margin-top:4px">匹配基于关键词命中，最终以 hub QC 判定为准。</div>';
  }

  /* ============================================================
   * 视图 7：评委视角审查 + QC 输出
   * ============================================================ */
  function viewReview() {
    const m = metrics();
    const dims = D.SCORING_DIMENSIONS.map(function (d) {
      const cur = state.scoring[d.id] || 'ok';
      const cls = cur === 'P0' ? 'danger' : cur === 'P1' ? 'warn' : cur === 'P2' ? 'brand' : 'ok';
      const cnt = m.review.filter(function (r) { return r.dimension === d.name && yes(r.fixed); }).length;
      return '<div class="line-item" style="align-items:center">' +
        '<div style="flex:1"><b style="font-size:12.7px">' + esc(d.name) + '</b>' +
        '<div style="font-size:11.4px;color:var(--text-3)">' + esc(d.hint) + ' · 已通过项 ' + cnt + '</div></div>' +
        '<select class="input" style="width:96px" data-score="' + d.id + '">' + optList(['ok', 'P2', 'P1', 'P0'], cur) + '</select>' +
        '<span class="badge ' + cls + '">' + esc(cur) + '</span>' +
        '</div>';
    }).join('');

    return '<div class="grid g-2 mb-16">' +
      '<div class="card"><div class="card-head"><h3>六维评分风险 <span class="sub">映射自 math-hub / scoring.md</span></h3></div>' +
      '<div class="card-body tight"><div class="list-lines">' + dims + '</div>' +
      '<div class="note mt-12">把每个阻塞项映射到评分维度，暴露 <code class="mono">score_risk</code>，再路由最小修复。</div></div></div>' +
      '<div class="card"><div class="card-head"><h3>审查通过项 <span class="sub">review_pass_items.csv</span></h3>' +
      '<span class="badge ' + (m.reviewOk >= 5 ? 'ok' : 'danger') + '">' + m.reviewOk + ' / ≥5</span></div>' +
      '<div class="card-body tight">' +
      (m.review.length ? '<div class="table-wrap" style="max-height:none"><table class="tbl"><thead><tr><th style="padding:9px 11px">维度</th><th style="padding:9px 11px">通过项</th><th style="padding:9px 11px">风险</th><th style="padding:9px 11px">修复</th></tr></thead><tbody>' +
        m.review.map(function (r) {
          const cls = r.judge_risk === 'P0' ? 'danger' : r.judge_risk === 'P1' ? 'warn' : 'plain';
          return '<tr><td style="padding:9px 11px">' + esc(r.dimension) + '</td><td style="padding:9px 11px">' + esc(r.pass_item) + '</td>' +
            '<td style="padding:9px 11px"><span class="badge ' + cls + '">' + esc(r.judge_risk) + '</span></td>' +
            '<td style="padding:9px 11px">' + (yes(r.fixed) ? '<span class="badge ok">已修复</span>' : '<span class="badge danger">未修复</span>') + '</td></tr>';
        }).join('') + '</tbody></table></div>'
        : '<div class="empty"><span class="big">⚖</span>尚无审查通过项。到「证据登记表 → 审查通过项」或跑 <span class="mono">math-review</span> 登记。</div>') +
      '<div class="mt-12"><button class="btn sm" data-action="goto-reg" data-id="review_pass_items">前往登记表</button></div>' +
      '</div></div></div>' +
      '<div class="card"><div class="card-head"><h3>QC 输出生成器 <span class="sub">math-hub 正式 QC 输出格式</span></h3>' +
      '<div class="split"><button class="btn sm primary" data-action="gen-qc">生成</button>' +
      '<button class="btn sm" data-action="copy-qc">复制</button></div></div>' +
      '<div class="card-body"><pre class="code" id="qcOut">' + esc(qcText()) + '</pre></div></div>';
  }

  function qcText() {
    const m = metrics();
    const h = state.hub;
    const stage = D.STAGES.find(function (s) { return s.id === h.stage; }) || D.STAGES[0];
    const deliverables = h.deliverables.length
      ? h.deliverables.map(function (d) { return d.sub + ':' + d.deliverable + '(' + d.status + ')'; }).join('; ')
      : 'unknown -> blocked';
    const topRisk = m.blockersP0.length ? ('P0 阻塞：' + m.blockersP0.map(function (b) { return b.desc; }).join('；'))
      : (m.redViolated.length ? ('红线违反：' + m.redViolated.map(function (r) { return r.text; }).join('；'))
        : (m.readiness >= 85 ? '无 P0，剩余为收尾一致性' : '证据链未闭合（声明/结果/图表未全绿）'));

    const judges = [];
    if (m.claims.length && m.claimVerified < m.claims.length) judges.push('“结果是否可复现？请给出运行记录与随机种子。”（' + (m.claims.length - m.claimVerified) + ' 条声明未核验）');
    if (m.figures.length && m.figPass < m.figures.length) judges.push('“这张图与结论的对应关系是什么？”（' + (m.figures.length - m.figPass) + ' 张图视觉未通过）');
    if (m.auditBad) judges.push('“摘要里的数值与正文表格为何不一致？”（' + m.auditBad + ' 处不一致）');
    if (m.reviewOk < 5) judges.push('“模型的检验与推广在哪里？”（审查通过项仅 ' + m.reviewOk + ' 条）');
    if (!judges.length) judges.push('暂无高风险提问；建议模拟“为什么选这个模型而非基线”的追问。');

    return [
      'Current lock: 竞赛=' + (state.meta.contest || 'unknown') + ' 题号=' + (state.meta.problemId || 'unknown') +
      ' 阶段=' + stage.id + ' 激活分问=' + (h.activeSubquestion || 'unknown') + ' 就绪度=' + m.readiness + '%',
      'Hub state update: 声明 ' + m.claims.length + '(已核验 ' + m.claimVerified + ') · 结果 ' + m.results.length + '(已冻结 ' + m.resFrozen + ') · 图 ' + m.figures.length + '(通过 ' + m.figPass + ') · 运行记录 ' + m.runs.length,
      'Required deliverables: ' + deliverables,
      'Modeling quality gate: ' + (m.results.length ? (m.resFrozen === m.results.length ? 'pass' : 'partial -> ' + (m.results.length - m.resFrozen) + ' 条未冻结') : 'unknown -> blocked'),
      'Unified wording: ' + (h.unifiedWording.length ? h.unifiedWording.join(' / ') : 'unknown -> blocked'),
      'Paper-ready conclusions: ' + (h.paperReady.length ? h.paperReady.join(' ; ') : 'unknown'),
      'Candidate/intermediate-only content: ' + (h.candidateOnly.length ? h.candidateOnly.join(' ; ') : 'none'),
      'Highest current risk: ' + topRisk,
      'Metrics/budget gate: ' + h.budget,
      'Compliance gate: ' + h.compliance,
      'AI disclosure update: ' + h.aiDisclosure,
      'QC summary fields: 事件门禁 ' + D.EVENT_GATES.filter(function (g) { return state.gates[g.id]; }).length + '/' + D.EVENT_GATES.length +
      ' · 红线违反 ' + m.redViolated.length + ' · 门禁通过 ' + m.gateChecked + '/' + D.FINAL_GATE.length + ' · 未解阻塞 ' + m.blockersOpen.length,
      'Top 3 likely judge questions or deductions if submitted now:\n  ' + judges.slice(0, 3).map(function (x, i) { return (i + 1) + ') ' + x; }).join('\n  '),
      'Allowed next module: ' + h.allowedNextModule + (m.status === 'blocked' ? ' （注意：当前为 blocked，需先跑 math-hub 最小修复）' : '')
    ].join('\n');
  }

  /* ============================================================
   * 视图 8：最终提交门禁
   * ============================================================ */
  function viewFinalGate() {
    const m = metrics();
    const groups = {};
    D.FINAL_GATE.forEach(function (g) { (groups[g.group] = groups[g.group] || []).push(g); });
    const blockUnchecked = D.FINAL_GATE.filter(function (g) { return g.block && !state.checklist[g.id]; });

    return '<div class="grid g-3 mb-16">' +
      stat('门禁通过', m.gateChecked + ' / ' + D.FINAL_GATE.length, '硬门禁未通过 ' + blockUnchecked.length + ' 项', blockUnchecked.length ? 'danger' : 'ok') +
      stat('提交判定', m.status === 'blocked' ? 'BLOCKED' : (blockUnchecked.length ? 'PARTIAL' : 'READY'), m.status === 'blocked' ? '存在 P0 / 红线阻塞' : '无硬阻塞', m.status === 'blocked' ? 'danger' : (blockUnchecked.length ? 'warn' : 'ok')) +
      stat('就绪度', m.readiness + '%', '综合门禁与证据链', m.readiness >= 85 ? 'ok' : 'warn') +
      '</div>' +
      '<div class="note ' + (m.status === 'blocked' ? '' : 'info') + ' mb-16">' +
      (m.status === 'blocked'
        ? '<b>当前不得提交。</b> 存在 P0 阻塞或红线违反，必须先跑 <code class="mono">math-hub</code> 定位最小修复项。'
        : (blockUnchecked.length ? '<b>尚未就绪。</b> 仍有 ' + blockUnchecked.length + ' 项硬门禁未通过，请逐项确认。' : '<b>硬门禁已全部通过。</b> 建议再跑 <code class="mono">math-compliance</code> 做提交包最终核对。')) +
      '</div>' +
      Object.keys(groups).map(function (g) {
        const items = groups[g];
        const done = items.filter(function (i) { return state.checklist[i.id]; }).length;
        return '<div class="card mb-16"><div class="card-head"><h3>' + esc(g) + ' <span class="sub">' + done + '/' + items.length + '</span></h3></div>' +
          '<div class="card-body tight"><div class="check-list">' + items.map(function (i) {
            return '<div class="check-item' + (state.checklist[i.id] ? ' on' : '') + (i.block ? ' block' : '') + '" data-action="toggle-final" data-id="' + i.id + '">' +
              '<span class="box">✓</span><div style="flex:1"><div class="ct">' + esc(i.text) + (i.block ? ' <span class="badge danger">硬门禁</span>' : ' <span class="badge plain">建议</span>') + '</div></div></div>';
          }).join('') + '</div></div></div>';
      }).join('') +
      '<div class="card"><div class="card-head"><h3>提交包清单 <span class="sub">final_submission_manifest</span></h3></div>' +
      '<div class="card-body"><div class="grid g-2">' +
      '<div><div class="section-title">论文类</div><div class="list-lines">' +
      ['论文 PDF（匿名，含摘要页与关键词）', '论文源文件 / LaTeX 工程', '附录代码清单'].map(function (x) { return '<div class="line-item">' + esc(x) + '</div>'; }).join('') +
      '</div></div>' +
      '<div><div class="section-title">支撑材料类</div><div class="list-lines">' +
      ['全部源码 + reproduce_all.py', '原始数据与中间结果', 'AI 使用披露记录 ai_usage_log.md', '提交清单 submission_checklist.md'].map(function (x) { return '<div class="line-item">' + esc(x) + '</div>'; }).join('') +
      '</div></div></div></div></div>';
  }

  /* ============================================================
   * 视图 9：导出 / 交付
   * ============================================================ */
  function viewExport() {
    const m = metrics();
    return '<div class="grid g-2 mb-16">' +
      '<div class="card"><div class="card-head"><h3>状态与数据</h3></div><div class="card-body">' +
      '<div class="split mb-16">' +
      '<button class="btn primary sm" data-action="export-json">导出完整状态 JSON</button>' +
      '<button class="btn sm" data-action="export-hub">导出 hub_state.json</button>' +
      '<button class="btn sm" data-action="import-json">导入状态 JSON</button>' +
      '</div>' +
      '<div class="split mb-16">' +
      '<button class="btn sm" data-action="export-all-csv">导出全部 8 张登记表 CSV</button>' +
      '<button class="btn sm" data-action="export-report">导出审查报告 Markdown</button>' +
      '<button class="btn sm" data-action="export-qc-file">导出 QC 输出 txt</button>' +
      '</div>' +
      '<div class="hr"></div>' +
      '<div class="section-title">演示与维护</div>' +
      '<div class="split">' +
      '<button class="btn sm" data-action="load-demo">载入示例数据</button>' +
      '<button class="btn sm danger-text" data-action="clear-all">清空全部数据</button>' +
      '</div>' +
      '<div class="note mt-16">导出文件保存在浏览器下载目录。面板数据存放在本机 <code class="mono">localStorage</code>，不会上传任何服务器。</div>' +
      '</div></div>' +
      '<div class="card"><div class="card-head"><h3>当前快照</h3></div><div class="card-body"><table class="kv">' +
      kvRow('项目', state.meta.projectName || '—') +
      kvRow('竞赛 / 题号', (state.meta.contest || '—') + ' / ' + (state.meta.problemId || '—')) +
      kvRow('就绪度', m.readiness + '%') +
      kvRow('登记表记录', D.REGISTRIES.map(function (r) { return r.name + ' ' + reg(r.id).length; }).join(' · ')) +
      kvRow('阻塞项', m.blockersOpen.length + '（P0 ' + m.blockersP0.length + '）') +
      kvRow('红线违反', m.redViolated.length) +
      kvRow('最终门禁', m.gateChecked + ' / ' + D.FINAL_GATE.length) +
      '</table></div></div>' +
      '</div>' +
      '<div class="card"><div class="card-head"><h3>关于本面板</h3></div><div class="card-body">' +
      '<p style="font-size:12.7px;color:var(--text-2)">本面板把 <b>My-MathModeling-skills</b>（github.com/capwitf/MY-MathModeling-skills，MIT License）的技能契约结构化为可操作的中枢：14 个 <code class="mono">math-*</code> 技能、8 张证据登记表、事件门禁与 Hub 红线、任务路由与六维评分风险。</p>' +
      '<p style="font-size:12.7px;color:var(--text-2);margin-top:10px">原则：<b>证据优先</b>、<b>数字冻结</b>、<b>路由即许可</b>、<b>违反门禁 = 阻塞项</b>。AI 负责组织证据链与可复现材料；人负责定方向、做取舍、验事实、审表达、负责任。</p>' +
      '</div></div>';
  }
  function kvRow(k, v) { return '<tr><th>' + esc(k) + '</th><td>' + esc(v) + '</td></tr>'; }

  /* ---------------- 数据动作 ---------------- */
  function loadDemo() {
    const s = D.newState();
    s.meta = { projectName: '示例：城市共享单车潮汐调度优化', contest: 'CUMCM（高教社杯）', problemId: '2026-B', team: '示例队 · 3人', startDate: '2026-09-10', deadline: '2026-09-13', createdAt: new Date().toISOString() };
    s.hub.stage = 'S6';
    s.hub.activeSubquestion = '问题二：调度方案优化';
    s.hub.deliverables = [
      { sub: '问题一', deliverable: '需求预测模型 + 误差指标', status: 'done' },
      { sub: '问题二', deliverable: '调度优化模型 + 最优方案与灵敏度', status: 'wip' },
      { sub: '问题三', deliverable: '多目标权衡与推广分析', status: 'pending' }
    ];
    s.hub.unifiedWording = ['潮汐系数', '调度成本 C', '满足率 S'];
    s.hub.paperReady = ['高峰时段需求满足率提升 12.4%'];
    s.hub.candidateOnly = ['未冻结的灵敏度扫描结果'];
    s.hub.blockers = [{ desc: '结果表与摘要数值不一致（12.4% vs 11.8%）', severity: 'P0', module: 'math-consistency', stop: '数值冻结前', resolved: false }];
    s.hub.allowedNextModule = 'math-figure';
    s.hub.compliance = 'unknown';
    s.hub.aiDisclosure = 'required-pending';
    s.hub.budget = 'on-track';
    s.registries.claim_ledger = [
      { claim_id: 'C-01', claim_text: '调度后高峰满足率提升 12.4%', claim_type: '数值结论', source_type: '结果登记', source_ref: 'R-02', verified: 'Y', tier: 'paper-ready', owner: 'math-code' },
      { claim_id: 'C-02', claim_text: '预测模型 MAPE 优于基线 3.1 个百分点', claim_type: '数值结论', source_type: '结果登记', source_ref: 'R-01', verified: 'Y', tier: 'paper-ready', owner: 'math-code' },
      { claim_id: 'C-03', claim_text: '调度方案在需求波动 ±15% 内保持稳健', claim_type: '模型结论', source_type: '图表', source_ref: 'F-03', verified: 'N', tier: 'candidate', owner: 'math-model' }
    ];
    s.registries.result_registry = [
      { result_id: 'R-01', subquestion: '问题一', metric: 'MAPE', value: '8.7', unit: '%', scenario: '工作日早高峰', script: 'src/forecast.py', run_id: 'RUN-01', verified: 'Y', freeze_ver: 'v1.2', status: 'paper-ready' },
      { result_id: 'R-02', subquestion: '问题二', metric: '满足率提升', value: '12.4', unit: '%', scenario: '基准需求', script: 'src/optimize.py', run_id: 'RUN-02', verified: 'Y', freeze_ver: 'v1.0', status: 'paper-ready' },
      { result_id: 'R-03', subquestion: '问题二', metric: '调度成本变化', value: '-4.1', unit: '%', scenario: '基准需求', script: 'src/optimize.py', run_id: 'RUN-02', verified: 'N', freeze_ver: '', status: 'candidate' }
    ];
    s.registries.poc_registry = [
      { poc_id: 'POC-01', target: '问题一 需求预测', data_source: '附件1 骑行记录(抽样2万条)', script: 'tests/poc_forecast.py', lines: '28', runtime_s: '6.4', passed: 'Y', evidence: 'outputs/poc_forecast.csv', notes: 'schema 吻合，缺 3 天数据' }
    ];
    s.registries.run_record = [
      { run_id: 'RUN-01', script: 'src/forecast.py', command: 'python src/forecast.py --seed 42', env: 'py3.11 / numpy1.26', seed: '42', start: '2026-09-11 09:12', end: '2026-09-11 09:31', status: 'success', outputs: 'outputs/forecast.csv' },
      { run_id: 'RUN-02', script: 'src/optimize.py', command: 'python src/optimize.py --seed 42', env: 'py3.11 / pulp2.8', seed: '42', start: '2026-09-11 14:02', end: '2026-09-11 14:47', status: 'success', outputs: 'outputs/dispatch.csv' }
    ];
    s.registries.numerical_diagnostics = [
      { diag_id: 'D-01', target: 'R-01 预测模型', check_type: '残差', method: 'Ljung-Box', value: 'p=0.31', threshold: 'p>0.05', passed: 'Y', action: '残差无自相关，保留' },
      { diag_id: 'D-02', target: 'R-02 调度模型', check_type: '灵敏度', method: '需求 ±15% 扫描', value: '满足率 11.1%~13.2%', threshold: '波动<20%', passed: 'Y', action: '方案稳健' },
      { diag_id: 'D-03', target: 'R-03 成本', check_type: '收敛性', method: '迭代残差', value: '1.2e-3', threshold: '<1e-4', passed: 'N', action: '增加迭代上限至 5000' }
    ];
    s.registries.figure_evidence = [
      { figure_id: 'F-01', filename: 'fig_forecast_vs_actual.png', claim_id: 'C-02', result_ref: 'R-01', fig_type: '折线+误差带', dpi: '300', visual_check: 'pass', placement: '正文', caption: '预测值与实测值对比及 95% 置信带' },
      { figure_id: 'F-02', filename: 'fig_dispatch_map.png', claim_id: 'C-01', result_ref: 'R-02', fig_type: '空间热力图', dpi: '300', visual_check: 'pass', placement: '正文', caption: '调度前后站点流量分布' },
      { figure_id: 'F-03', filename: 'fig_sensitivity.png', claim_id: 'C-03', result_ref: 'R-02', fig_type: '热力图', dpi: '300', visual_check: 'pending', placement: '待定', caption: '需求波动下的满足率灵敏度' }
    ];
    s.registries.consistency_audit = [
      { audit_id: 'A-01', artifact_a: '摘要', artifact_b: 'result_registry', field: '满足率提升', value_a: '11.8%', value_b: '12.4%', consistent: 'N', fix: '统一为冻结值 12.4%' },
      { audit_id: 'A-02', artifact_a: '表3', artifact_b: 'result_registry', field: 'MAPE 单位', value_a: '%', value_b: '%', consistent: 'Y', fix: '' }
    ];
    s.registries.review_pass_items = [
      { item_id: 'V-01', dimension: '模型建立与创新性', pass_item: '对比了 3 个基线（移动平均/ARIMA/LSTM）并给出失败原因', evidence_ref: 'R-01', judge_risk: 'P1', fixed: 'Y' },
      { item_id: 'V-02', dimension: '结果分析与灵敏度', pass_item: '给出 ±15% 需求波动下的灵敏度曲线', evidence_ref: 'F-03', judge_risk: 'P1', fixed: 'Y' },
      { item_id: 'V-03', dimension: '求解方法与算法', pass_item: '给出随机种子与复现命令', evidence_ref: 'RUN-02', judge_risk: 'P0', fixed: 'Y' },
      { item_id: 'V-04', dimension: '写作规范与图表', pass_item: '图表统一三线表与 300dpi 论文样式', evidence_ref: 'F-01', judge_risk: 'P2', fixed: 'Y' },
      { item_id: 'V-05', dimension: '摘要与问题重述', pass_item: '摘要含方法与量化结论，无未核验数字', evidence_ref: 'C-01', judge_risk: 'P0', fixed: 'Y' }
    ];
    s.stages = { S0: 'done', S1: 'done', S2: 'done', S3: 'done', S4: 'done', S5: 'done', S6: 'active', S7: 'pending', S8: 'pending' };
    s.gates = { eg1: true, eg2: true, eg3: true, eg4: true, eg5: true };
    s.redlines = { rl7: 'violated' };
    s.checklist = { fg1: true, fg2: true, fg3: true, fg9: true };
    s.scoring = { sd1: 'ok', sd2: 'P1', sd3: 'ok', sd4: 'ok', sd5: 'P2', sd6: 'P2' };
    state = migrate(s);
    save(); render();
    toast('已载入示例数据', 'ok');
  }

  function clearAll() {
    if (!confirm('确定清空全部面板数据？此操作不可撤销。')) return;
    state = D.newState();
    save(); render();
    toast('已清空', 'warn');
  }

  function markdownReport() {
    const m = metrics();
    const L = [];
    L.push('# 数学建模竞赛 · 证据链与门禁审查报告');
    L.push('');
    L.push('- 项目：' + (state.meta.projectName || '—'));
    L.push('- 竞赛/题号：' + (state.meta.contest || '—') + ' / ' + (state.meta.problemId || '—'));
    L.push('- 队伍：' + (state.meta.team || '—'));
    L.push('- 生成时间：' + new Date().toLocaleString());
    L.push('- 论文级就绪度：**' + m.readiness + '%**　提交判定：**' + (m.status === 'blocked' ? 'BLOCKED' : (m.status === 'ready' ? 'READY' : 'WIP')) + '**');
    L.push('');
    L.push('## 1. Hub 状态锁');
    L.push('| 项 | 值 |');
    L.push('| --- | --- |');
    L.push('| 当前阶段 | ' + state.hub.stage + ' |');
    L.push('| 激活子问 | ' + (state.hub.activeSubquestion || '—') + ' |');
    L.push('| 允许的下一步模块 | ' + state.hub.allowedNextModule + ' |');
    L.push('| 合规门禁 | ' + state.hub.compliance + ' |');
    L.push('| AI 披露 | ' + state.hub.aiDisclosure + ' |');
    L.push('| 预算门禁 | ' + state.hub.budget + ' |');
    L.push('');
    L.push('## 2. 证据链统计');
    L.push('| 登记表 | 记录数 | 状态 |');
    L.push('| --- | --- | --- |');
    L.push('| 声明台账 | ' + m.claims.length + ' | 已核验 ' + m.claimVerified + ' / paper-ready ' + m.claimPaper + ' |');
    L.push('| 结果登记 | ' + m.results.length + ' | 已冻结 ' + m.resFrozen + ' |');
    L.push('| PoC | ' + m.poc.length + ' | 通过 ' + m.pocPass + ' |');
    L.push('| 运行记录 | ' + m.runs.length + ' | 成功 ' + m.runOk + ' |');
    L.push('| 数值诊断 | ' + m.diag.length + ' | 未通过 ' + m.diagBad + ' |');
    L.push('| 图表证据 | ' + m.figures.length + ' | 视觉通过 ' + m.figPass + ' |');
    L.push('| 一致性审计 | ' + m.audit.length + ' | 不一致 ' + m.auditBad + ' |');
    L.push('| 审查通过项 | ' + m.review.length + ' | 已修复 ' + m.reviewOk + '（要求 ≥5）|');
    L.push('');
    L.push('## 3. 门禁与红线');
    L.push('- 事件门禁已确认：' + D.EVENT_GATES.filter(function (g) { return state.gates[g.id]; }).length + ' / ' + D.EVENT_GATES.length);
    L.push('- Hub 红线违反：' + (m.redViolated.length ? m.redViolated.map(function (r) { return r.text; }).join('；') : '无'));
    L.push('- 最终门禁通过：' + m.gateChecked + ' / ' + D.FINAL_GATE.length);
    L.push('- 未解阻塞项：' + (m.blockersOpen.length ? m.blockersOpen.map(function (b) { return '[' + b.severity + '] ' + b.desc; }).join('；') : '无'));
    L.push('');
    L.push('## 4. 自动断链检测');
    autoDetect(m).forEach(function (c) {
      L.push('- [' + (c.level === 'bad' ? '✗' : c.level === 'warn' ? '!' : '✓') + '] **' + c.name + '** — ' + c.msg.replace(/<[^>]+>/g, ''));
    });
    L.push('');
    L.push('## 5. 六维评分风险');
    D.SCORING_DIMENSIONS.forEach(function (d) { L.push('- ' + d.name + '：' + (state.scoring[d.id] || 'ok')); });
    L.push('');
    L.push('## 6. Hub QC 输出');
    L.push('```text');
    L.push(qcText());
    L.push('```');
    L.push('');
    L.push('---');
    L.push('> 本报告由数模竞赛全链路作战面板生成，方法论来源：My-MathModeling-skills（MIT License）。AI 负责组织证据链与可复现材料，人负责定方向、做取舍、验事实、审表达、负责任。');
    return L.join('\n');
  }

  /* ---------------- 事件委托 ---------------- */
  document.addEventListener('click', function (e) {
    const nav = e.target.closest('#nav .nav-item');
    if (nav) { setView(nav.dataset.view); return; }

    const el = e.target.closest('[data-action]');
    if (!el) return;
    const a = el.dataset.action;

    switch (a) {
      case 'close-modal': closeModal(); break;
      case 'prompt-ok': {
        const v = $('#pmInput') ? $('#pmInput').value.trim() : '';
        const r = modalResolve; modalResolve = null;
        closeModal();
        if (r) r(v || null);
        break;
      }
      case 'open-skill': openSkill(el.dataset.id); break;
      case 'sync-hub': syncHubArtifact(); break;
      case 'apply-hub': applyArtifactToPanel(); break;
      case 'copy-hub-snapshot': copyText(JSON.stringify(art(), null, 2)); toast('已复制工件 JSON', 'ok'); break;
      case 'copy-skill': {
        const s = D.skillById(el.dataset.id);
        copyText('使用 ' + s.slug + ' 技能：请针对当前赛题，' + s.triggers[0] + '，并输出 ' + s.outputs.join(' / ') + '。');
        break;
      }
      case 'switch-reg': currentReg = el.dataset.id; render(); break;
      case 'add-row': {
        const r = D.registryById(currentReg);
        const row = {}; r.columns.forEach(function (c) { row[c.key] = ''; });
        row[r.columns[0].key] = uid(r.id.slice(0, 3).toUpperCase());
        reg(currentReg).push(row); save(); render(); break;
      }
      case 'del-row':
        reg(el.dataset.reg).splice(+el.dataset.row, 1); save(); render(); break;
      case 'clear-reg':
        if (confirm('清空「' + D.registryById(currentReg).name + '」全部记录？')) { state.registries[currentReg] = []; save(); render(); }
        break;
      case 'import-csv': importCSV(); break;
      case 'export-csv': {
        const r = D.registryById(currentReg);
        download(r.file, toCSV(r.columns, reg(currentReg)), 'text/csv'); toast('已导出 ' + r.file, 'ok'); break;
      }
      case 'export-all-csv':
        D.REGISTRIES.forEach(function (r, i) { setTimeout(function () { download(r.file, toCSV(r.columns, reg(r.id)), 'text/csv'); }, i * 220); });
        toast('正在导出 8 张登记表', 'ok'); break;
      case 'toggle-check': {
        const gid = el.dataset.gate, rid = el.dataset.redline;
        if (gid) { state.gates[gid] = !state.gates[gid]; }
        else if (rid) { state.redlines[rid] = state.redlines[rid] === 'violated' ? 'ok' : 'violated'; }
        save(); render(); break;
      }
      case 'toggle-final':
        state.checklist[el.dataset.id] = !state.checklist[el.dataset.id]; save(); render(); break;
      case 'add-deliverable':
        state.hub.deliverables.push({ sub: '', deliverable: '', status: 'pending' }); save(); render(); break;
      case 'del-deliverable':
        state.hub.deliverables.splice(+el.dataset.i, 1); save(); render(); break;
      case 'add-blocker': {
        promptModal('新增阻塞项', '阻塞描述').then(function (v) {
          if (!v) return;
          state.hub.blockers.push({ desc: v, severity: 'P1', module: 'math-hub', stop: '', resolved: false });
          save(); render();
        });
        break;
      }
      case 'toggle-blocker': {
        const b = state.hub.blockers[+el.dataset.i];
        b.resolved = !b.resolved; save(); render(); break;
      }
      case 'del-blocker':
        state.hub.blockers.splice(+el.dataset.i, 1); save(); render(); break;
      case 'add-wording': addChip('unifiedWording', '新增统一术语', '如：潮汐系数 λ'); break;
      case 'add-paper': addChip('paperReady', '新增论文级结论', '必须是已核验结论'); break;
      case 'add-candidate': addChip('candidateOnly', '新增候选/中间内容', '尚不可写入正文'); break;
      case 'del-chip':
        state.hub[el.dataset.key].splice(+el.dataset.i, 1); save(); render(); break;
      case 'stage-done': state.stages = state.stages || {}; state.stages[el.dataset.id] = 'done'; save(); render(); break;
      case 'stage-reopen': state.stages = state.stages || {}; state.stages[el.dataset.id] = 'active'; save(); render(); break;
      case 'do-route': doRoute(); break;
      case 'clear-route': { const t = $('#routeQuery'); if (t) t.value = ''; const b = $('#routeResult'); if (b) b.textContent = '匹配结果将显示在这里。'; break; }
      case 'gen-qc': { const p = $('#qcOut'); if (p) p.textContent = qcText(); toast('已重新生成 QC 输出', 'ok'); break; }
      case 'copy-qc': copyText(qcText()); break;
      case 'goto-reg': currentReg = el.dataset.id; setView('registries'); break;
      case 'export-json': download('mm_panel_state.json', JSON.stringify(state, null, 2), 'application/json'); toast('已导出状态 JSON', 'ok'); break;
      case 'export-hub': download('hub_state.json', JSON.stringify(hubState(), null, 2), 'application/json'); toast('已导出 hub_state.json', 'ok'); break;
      case 'import-json': $('#fileInput').click(); break;
      case 'export-report': download('review_report.md', markdownReport(), 'text/markdown'); toast('已导出审查报告', 'ok'); break;
      case 'export-qc-file': download('hub_qc_output.txt', qcText(), 'text/plain'); toast('已导出 QC 输出', 'ok'); break;
      case 'load-demo': loadDemo(); break;
      case 'clear-all': clearAll(); break;
    }
  });

  document.addEventListener('input', function (e) {
    const t = e.target;

    if (t.dataset.bind !== undefined && t.dataset.bind !== '') {
      setPath(state, t.dataset.bind, t.value);
      save(); updateShell();
      if (t.dataset.bind === 'hub.stage' || t.dataset.bind === 'hub.allowedNextModule') render();
      return;
    }
    if (t.dataset.reg) {
      const row = reg(t.dataset.reg)[+t.dataset.row];
      if (row) { row[t.dataset.col] = t.value; save(); }
      return;
    }
    if (t.dataset.dl !== undefined) {
      const d = state.hub.deliverables[+t.dataset.dl];
      if (d) { d[t.dataset.k] = t.value; save(); }
      return;
    }
  });

  document.addEventListener('change', function (e) {
    const t = e.target;
    if (t.dataset.score) { state.scoring[t.dataset.score] = t.value; save(); render(); return; }
    if (t.dataset.stage) { state.stages = state.stages || {}; state.stages[t.dataset.stage] = t.value; save(); render(); return; }
    if (t.dataset.dl !== undefined && t.tagName === 'SELECT') {
      const d = state.hub.deliverables[+t.dataset.dl];
      if (d) { d[t.dataset.k] = t.value; save(); }
      return;
    }
    if (t.dataset.reg && t.tagName === 'SELECT') {
      const row = reg(t.dataset.reg)[+t.dataset.row];
      if (row) { row[t.dataset.col] = t.value; save(); }
      return;
    }
  });

  function addChip(key, title, label) {
    promptModal(title, label).then(function (v) {
      if (!v) return;
      if (!state.hub[key]) state.hub[key] = [];
      state.hub[key].push(v); save(); render();
    });
  }

  function hubState() {
    const m = metrics();
    return {
      version: 1,
      generatedAt: new Date().toISOString(),
      lock: {
        contest: state.meta.contest, problemId: state.meta.problemId, stage: state.hub.stage,
        activeSubquestion: state.hub.activeSubquestion, allowedNextModule: state.hub.allowedNextModule
      },
      deliverables: state.hub.deliverables,
      unifiedWording: state.hub.unifiedWording,
      paperReadyConclusions: state.hub.paperReady,
      candidateOnly: state.hub.candidateOnly,
      blockers: state.hub.blockers,
      gates: { compliance: state.hub.compliance, aiDisclosure: state.hub.aiDisclosure, budget: state.hub.budget },
      counts: {
        claims: m.claims.length, claimsVerified: m.claimVerified,
        results: m.results.length, resultsFrozen: m.resFrozen,
        figures: m.figures.length, figuresPassed: m.figPass,
        runs: m.runs.length, diagnosticsFailed: m.diagBad, consistencyIssues: m.auditBad,
        reviewPassItems: m.reviewOk
      },
      redLinesViolated: m.redViolated.map(function (r) { return r.id; }),
      finalGate: { passed: m.gateChecked, total: D.FINAL_GATE.length },
      readiness: m.readiness,
      verdict: m.status
    };
  }

  function importCSV() {
    const inp = document.createElement('input');
    inp.type = 'file'; inp.accept = '.csv';
    inp.onchange = function () {
      const f = inp.files[0]; if (!f) return;
      const r = new FileReader();
      r.onload = function () {
        const rows = parseCSV(String(r.result));
        if (!rows.length) { toast('CSV 为空', 'warn'); return; }
        const header = rows[0].map(function (h) { return String(h).trim(); });
        const cols = D.registryById(currentReg).columns.map(function (c) { return c.key; });
        const mapped = rows.slice(1).map(function (row) {
          const o = {};
          cols.forEach(function (k) { const idx = header.indexOf(k); o[k] = idx >= 0 ? (row[idx] || '') : ''; });
          return o;
        });
        state.registries[currentReg] = state.registries[currentReg].concat(mapped);
        save(); render();
        toast('已导入 ' + mapped.length + ' 行', 'ok');
      };
      r.readAsText(f, 'utf-8');
    };
    inp.click();
  }

  function copyText(txt) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(function () { toast('已复制到剪贴板', 'ok'); }, function () { fallbackCopy(txt); });
    } else fallbackCopy(txt);
  }
  function fallbackCopy(txt) {
    const ta = document.createElement('textarea');
    ta.value = txt; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); toast('已复制到剪贴板', 'ok'); } catch (e) { toast('复制失败，请手动选择', 'warn'); }
    document.body.removeChild(ta);
  }

  /* ---------------- 顶栏 & 文件导入 ---------------- */
  $('#btnExportJson').addEventListener('click', function () {
    download('mm_panel_state.json', JSON.stringify(state, null, 2), 'application/json');
    toast('已导出状态 JSON', 'ok');
  });
  $('#btnImport').addEventListener('click', function () { $('#fileInput').click(); });
  $('#btnReset').addEventListener('click', clearAll);
  $('#fileInput').addEventListener('change', function () {
    const f = this.files[0]; if (!f) return;
    const r = new FileReader();
    r.onload = function () {
      try {
        state = migrate(JSON.parse(String(r.result)));
        save(); render(); toast('已导入状态', 'ok');
      } catch (e) { toast('导入失败：文件格式不正确', 'danger'); }
      $('#fileInput').value = '';
    };
    r.readAsText(f, 'utf-8');
  });
  $('#modalRoot').addEventListener('click', function (e) { if (e.target === this) closeModal(); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && $('#pmInput')) { e.preventDefault(); const b = $('[data-action="prompt-ok"]'); if (b) b.click(); }
    if (e.key === 'Escape') closeModal();
  });

  /* ---------------- 启动 ---------------- */
  try { if (!localStorage.getItem(STORAGE_KEY)) save(); }
  catch (e) { console.warn('localStorage 不可用，本次会话数据不会持久化', e); }
  setView(VIEWS[(location.hash || '').slice(1)] ? location.hash.slice(1) : 'overview');
  console.log('%c数模竞赛全链路作战面板', 'color:#4f46e5;font-weight:bold', '已启动 · 方法论来源 My-MathModeling-skills');
})();
