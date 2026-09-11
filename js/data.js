/* ============================================================
 * MM_DATA —— My-MathModeling-skills 全链路 skill 元数据层
 * 来源：github.com/capwitf/MY-MathModeling-skills （MIT License）
 * 本文件把该 skill 包的「技能 / 工件 / 门禁 / 路由 / 评分」结构化为面板配置，
 * 供本地作战面板做导航、校验与证据链追踪。所有条目均可在面板中复核。
 * ============================================================ */
window.MM_DATA = (function () {
  'use strict';

  /* ---------- 1. 14 个 math-* 技能 ---------- */
  const SKILLS = [
    {
      id: 'math-hub', slug: 'math-hub', name: '质量枢纽', en: 'Quality Hub',
      kind: 'hub',
      role: '竞赛质量控制（QC）总督：锁定当前题目/分问/交付物，判定是否可进入下游论文级工作，并把守最终提交门禁。',
      triggers: ['需要竞赛级范围控制', '分问交付物锁定', 'QC 判定与状态锁', '最终提交门禁', '任务派发 / DAG'],
      outputs: ['hub_state.json', 'problem_brief.md', 'deliverable_matrix.csv', 'model_quality_review.md', 'dag.md'],
      modes: ['QC mode（默认）', 'dispatch mode', 'final gate', 'light local mode'],
      upstream: [], downstream: ['math-problem-reader', 'math-model', 'math-code', 'math-review', 'math-compliance'],
      refs: ['quality-contract.md', 'artifacts-schema.md', 'scoring.md', 'a-problem-decision-tree.md', 'forward-test-protocol.md', 'innovation-generator.md']
    },
    {
      id: 'math-problem-reader', slug: 'math-problem-reader', name: '题面解读', en: 'Problem Reader',
      kind: 'stage', stage: 'S1',
      role: '首读解析赛题、锁定交付物、清点附件、标记歧义词与依赖关系，输出评分重点。',
      triggers: ['首次阅读赛题', '附件清点', '交付物边界不清', '题面歧义词'],
      outputs: ['problem_brief.md', 'deliverable_matrix.csv'],
      upstream: [], downstream: ['math-hub', 'math-literature', 'math-model'],
      refs: []
    },
    {
      id: 'math-literature', slug: 'math-literature', name: '文献与来源', en: 'Literature',
      kind: 'support', stage: 'S2',
      role: '文献与权威来源检索、来源分级、引用 / DOI / BibTeX 核验，建立 claim → citation 映射；提供文献启发的候选路线。',
      triggers: ['需要外部方法先例', '领域机理 / 基线选择', '引用核验', '标准与政策查证'],
      outputs: ['research_brief.md', 'method_source_matrix.csv', 'idea_bank.csv'],
      upstream: ['math-problem-reader'], downstream: ['math-hub', 'math-model'],
      refs: ['source-tiers.md', 'search-workflow.md', 'citation-evidence-contract.md', 'contest-scope.md']
    },
    {
      id: 'math-model', slug: 'math-model', name: '建模设计', en: 'Modeler',
      kind: 'stage', stage: 'S3',
      role: '分问建模：变量、假设、方程、算法、验证设计与稳健性方案，产出可交接给代码的 model_handoff.md。',
      triggers: ['分问建模', '变量 / 约束 / 单位梳理', '验证与稳健性设计', '代码交接'],
      outputs: ['model_handoff.md', 'model_quality_review.md', 'assumption 清单'],
      upstream: ['math-problem-reader', 'math-literature'], downstream: ['math-verifier', 'math-code'],
      refs: ['robustness-protocol.md']
    },
    {
      id: 'math-verifier', slug: 'math-verifier', name: '数学核验', en: 'Verifier',
      kind: 'stage', stage: 'S5',
      role: '核验公式、量纲、边界情形、约束与可行性措辞，检查假设损失，产出 math_verification.csv。',
      triggers: ['公式 / 量纲核查', '边界与守恒检查', '可行性措辞核验'],
      outputs: ['math_verification.csv'],
      upstream: ['math-model'], downstream: ['math-code', 'math-hub'],
      refs: []
    },
    {
      id: 'math-code', slug: 'math-code', name: '代码复现', en: 'Coder',
      kind: 'stage', stage: 'S4',
      role: '按 model_handoff.md 复现计算：真实数据 PoC（≤30 行）、求解器日志、数值诊断、结果登记与复现脚本。',
      triggers: ['正式代码运行即将开始', '真实数据 PoC', '数值诊断', '结果登记'],
      outputs: ['poc_registry.csv', 'run_record.csv', 'numerical_diagnostics.csv', 'result_registry.csv', 'reproduce_all.py'],
      upstream: ['math-model', 'math-verifier'], downstream: ['math-figure', 'math-table', 'math-hub'],
      refs: []
    },
    {
      id: 'math-figure', slug: 'math-figure', name: '图表证据', en: 'Figure',
      kind: 'stage', stage: 'S6',
      role: '证据优先的图表选择、生成、论文级样式（paper_style.py）、视觉就绪检查与附录降级策略。',
      triggers: ['图表选择与题注', '图证据行', '视觉检查', '图表降级'],
      outputs: ['figure_evidence.csv', '论文级图表（≥300dpi）', 'chart-templates/paper_style.py'],
      upstream: ['math-code'], downstream: ['math-abstract', 'math-latex', 'math-consistency'],
      refs: ['contest-chart-selection.md', 'contest-figure-pitfalls.md', 'visual-readiness-loop.md', 'paper-figure-style.md', 'selection-guide.md'],
      scripts: ['check_contest_figure.py', 'profile_result_table.py']
    },
    {
      id: 'math-table', slug: 'math-table', name: '表格与记号', en: 'Table',
      kind: 'stage', stage: 'S6',
      role: '符号表、记号表、结果表与三线表修复，统一单位与有效数字。',
      triggers: ['符号 / 记法统一', '结果表整理', '三线表修复'],
      outputs: ['符号表', '结果表（三线表）'],
      upstream: ['math-code', 'math-model'], downstream: ['math-latex', 'math-consistency'],
      refs: []
    },
    {
      id: 'math-abstract', slug: 'math-abstract', name: '摘要与关键词', en: 'Abstract',
      kind: 'stage', stage: 'S7',
      role: '基于已验证结论撰写摘要与关键词，明确论文级 / 候选级边界，禁止写入未核验数字。',
      triggers: ['摘要撰写', '关键词', '首页高密度摘要'],
      outputs: ['摘要', '关键词', '首页声明'],
      upstream: ['math-model', 'math-code', 'math-verifier'], downstream: ['math-consistency', 'math-latex', 'math-review'],
      refs: []
    },
    {
      id: 'math-latex', slug: 'math-latex', name: '论文排版', en: 'LaTeX',
      kind: 'stage', stage: 'S7',
      role: '竞赛论文 LaTeX 排版、浮动体位置、渲染 PDF 与最终视觉检查。',
      triggers: ['论文结构 / 排版', '渲染 PDF', '图表位置', '最终视觉检查'],
      outputs: ['论文 .tex', '渲染 PDF', '最终视觉检查记录'],
      upstream: ['math-abstract', 'math-figure', 'math-table'], downstream: ['math-consistency', 'math-compliance'],
      refs: ['final-checklist.md', 'latex-patterns.md']
    },
    {
      id: 'math-consistency', slug: 'math-consistency', name: '一致性审查', en: 'Consistency',
      kind: 'gate', stage: 'S8',
      role: '跨工件对齐：摘要、正文、表图、附录与登记表之间的数值 / 单位 / 场景 / 状态一致性审计。',
      triggers: ['摘要 / 正文 / 表图 数值比对', '单位与场景对齐', '登记表状态核对'],
      outputs: ['consistency_audit.csv'],
      upstream: ['math-abstract', 'math-latex', 'math-figure', 'math-table'], downstream: ['math-hub', 'math-compliance'],
      refs: []
    },
    {
      id: 'math-review', slug: 'math-review', name: '评委视角审查', en: 'Review',
      kind: 'gate', stage: 'S8',
      role: '以评委视角审计风险：评分维度映射、扣分点、可读性、创新性、可能提问与最小修复项。',
      triggers: ['最终稿风险审查', '评分风险暴露', '模拟评委提问'],
      outputs: ['review_findings.csv', 'review_pass_items.csv（≥5 条）'],
      upstream: ['math-consistency'], downstream: ['math-hub', 'math-compliance'],
      refs: []
    },
    {
      id: 'math-compliance', slug: 'math-compliance', name: '合规与提交', en: 'Compliance',
      kind: 'gate', stage: 'S8',
      role: '官方规则、匿名性、AI 使用披露、代码可复现性、提交清单与提交包就绪度。',
      triggers: ['官方规则核验', '匿名性检查', 'AI 使用披露', '提交包就绪'],
      outputs: ['ai_usage_log.md', 'submission_checklist.md', 'final_submission_manifest.md'],
      upstream: ['math-consistency', 'math-review'], downstream: ['math-hub'],
      refs: []
    },
    {
      id: 'math-templates', slug: 'math-templates', name: '资产与脚手架', en: 'Templates',
      kind: 'support', stage: 'S0',
      role: '论文片段、句式库、代码 / 绘图脚手架、登记表资产与模板残留检查。',
      triggers: ['需要论文片段 / 句式', '代码与绘图脚手架', '登记表资产', '模板残留检查'],
      outputs: ['contest-project-template（脚手架）', 'paragraph_phrases_national.md', 'section_templates_national.md'],
      upstream: [], downstream: ['math-latex', 'math-code', 'math-figure'],
      refs: ['template-usage.md', 'national-prize-style-profile.md', 'contest-language-guardrails.md', 'prior-contest-patterns.md']
    }
  ];

  /* ---------- 2. 全链路 8 阶段 ---------- */
  const STAGES = [
    {
      id: 'S0', name: '环境与资产准备', desc: '铺设项目脚手架、登记表资产与论文片段库，检查模板残留（禁止旧竞赛数值/路径/场景）。',
      modules: ['math-templates', 'math-hub']
    },
    {
      id: 'S1', name: '题面解读与交付物锁定', desc: '首读赛题、清点附件、标记歧义词，冻结 deliverable_matrix（每个分问的必需交付物）。',
      modules: ['math-problem-reader', 'math-hub']
    },
    {
      id: 'S2', name: '文献侦察与路线候选', desc: '按来源分级检索方法与基线，形成 method_source_matrix 与候选路线，路线选择仍归 hub 判定。',
      modules: ['math-literature', 'math-hub']
    },
    {
      id: 'S3', name: '分问建模与交接', desc: '变量 / 假设 / 方程 / 约束 / 单位 / 验证设计，产出 model_handoff.md 供代码接手。',
      modules: ['math-model', 'math-hub']
    },
    {
      id: 'S4', name: '数学核验与代码复现', desc: '先核验公式量纲边界，再跑真实数据 PoC（≤30 行）与正式求解，登记 run_record 与结果。',
      modules: ['math-verifier', 'math-code']
    },
    {
      id: 'S5', name: '数值诊断与结果冻结', desc: '收敛 / 残差 / 敏感度 / 边界诊断，通过后冻结数字并写 freeze_change_log。',
      modules: ['math-code', 'math-verifier', 'math-hub']
    },
    {
      id: 'S6', name: '图表与表格产出', desc: '证据优先选图、论文级样式渲染、视觉就绪检查；符号表与三线表统一单位与有效数字。',
      modules: ['math-figure', 'math-table']
    },
    {
      id: 'S7', name: '摘要与论文排版', desc: '基于已验证结论写摘要与关键词，完成 LaTeX 排版、浮动体与 PDF 视觉检查。',
      modules: ['math-abstract', 'math-latex']
    },
    {
      id: 'S8', name: '一致性审查 / 评委审查 / 合规门禁', desc: '跨工件一致性审计、评委视角风险审查（≥5 条 pass items）、官方规则与 AI 披露合规、最终提交门禁。',
      modules: ['math-consistency', 'math-review', 'math-compliance', 'math-hub']
    }
  ];

  /* ---------- 3. 8 张证据登记表（核心工件） ---------- */
  const REGISTRIES = [
    {
      id: 'claim_ledger', file: 'claim_ledger.csv', name: '声明台账',
      desc: '论文中每一条会被写进正文/摘要的声明，必须绑定来源与核验状态。',
      owner: 'math-hub',
      columns: [
        { key: 'claim_id', label: '声明ID' },
        { key: 'claim_text', label: '声明内容', wide: true },
        { key: 'claim_type', label: '类型', options: ['数值结论', '模型结论', '创新声明', '定性判断', '假设'] },
        { key: 'source_type', label: '来源类型', options: ['结果登记', '图表', '运行记录', '文献', '推导'] },
        { key: 'source_ref', label: '来源引用' },
        { key: 'verified', label: '已核验', options: ['Y', 'N'] },
        { key: 'tier', label: '声明级别', options: ['paper-ready', 'candidate', 'diagnostic-only', 'stale'] },
        { key: 'owner', label: '负责模块' }
      ]
    },
    {
      id: 'result_registry', file: 'result_registry.csv', name: '结果登记表',
      desc: '所有进入论文的数字结果：数值、单位、场景、脚本、运行号与冻结版本。',
      owner: 'math-code',
      columns: [
        { key: 'result_id', label: '结果ID' },
        { key: 'subquestion', label: '分问' },
        { key: 'metric', label: '指标' },
        { key: 'value', label: '数值' },
        { key: 'unit', label: '单位' },
        { key: 'scenario', label: '场景/参数' },
        { key: 'script', label: '脚本' },
        { key: 'run_id', label: '运行号' },
        { key: 'verified', label: '已核验', options: ['Y', 'N'] },
        { key: 'freeze_ver', label: '冻结版本' },
        { key: 'status', label: '状态', options: ['paper-ready', 'candidate', 'stale'] }
      ]
    },
    {
      id: 'poc_registry', file: 'poc_registry.csv', name: 'PoC 登记表',
      desc: '真实数据 PoC 记录（≤30 行），用于在正式建模前暴露 schema 与可行性问题。',
      owner: 'math-code',
      columns: [
        { key: 'poc_id', label: 'PoC ID' },
        { key: 'target', label: '目标模型/分问' },
        { key: 'data_source', label: '真实数据来源' },
        { key: 'script', label: '脚本' },
        { key: 'lines', label: '行数(≤30)' },
        { key: 'runtime_s', label: '耗时(s)' },
        { key: 'passed', label: '通过', options: ['Y', 'N'] },
        { key: 'evidence', label: '证据路径' },
        { key: 'notes', label: '备注', wide: true }
      ]
    },
    {
      id: 'run_record', file: 'run_record.csv', name: '运行记录',
      desc: '正式运行的完整记录：命令、环境、随机种子、起止时间与输出路径，保证可复现。',
      owner: 'math-code',
      columns: [
        { key: 'run_id', label: '运行号' },
        { key: 'script', label: '脚本' },
        { key: 'command', label: '命令', wide: true },
        { key: 'env', label: '环境' },
        { key: 'seed', label: '随机种子' },
        { key: 'start', label: '开始时间' },
        { key: 'end', label: '结束时间' },
        { key: 'status', label: '状态', options: ['success', 'failed', 'partial'] },
        { key: 'outputs', label: '输出路径', wide: true }
      ]
    },
    {
      id: 'numerical_diagnostics', file: 'numerical_diagnostics.csv', name: '数值诊断',
      desc: '收敛、残差、灵敏度、边界与量纲诊断：每项须有阈值、实测值与处置动作。',
      owner: 'math-code',
      columns: [
        { key: 'diag_id', label: '诊断ID' },
        { key: 'target', label: '对象' },
        { key: 'check_type', label: '检查类型', options: ['收敛性', '残差', '灵敏度', '边界情形', '量纲', '稳定性'] },
        { key: 'method', label: '方法' },
        { key: 'value', label: '实测值' },
        { key: 'threshold', label: '阈值' },
        { key: 'passed', label: '通过', options: ['Y', 'N'] },
        { key: 'action', label: '处置动作', wide: true }
      ]
    },
    {
      id: 'figure_evidence', file: 'figure_evidence.csv', name: '图表证据',
      desc: '每张进正文的图必须绑定一个声明与一个结果来源，并通过视觉就绪检查。',
      owner: 'math-figure',
      columns: [
        { key: 'figure_id', label: '图ID' },
        { key: 'filename', label: '文件名' },
        { key: 'claim_id', label: '绑定声明' },
        { key: 'result_ref', label: '结果来源' },
        { key: 'fig_type', label: '图表类型' },
        { key: 'dpi', label: 'dpi' },
        { key: 'visual_check', label: '视觉检查', options: ['pass', 'fail', 'pending'] },
        { key: 'placement', label: '位置', options: ['正文', '附录', '待定'] },
        { key: 'caption', label: '题注', wide: true }
      ]
    },
    {
      id: 'consistency_audit', file: 'consistency_audit.csv', name: '一致性审计',
      desc: '跨工件字段比对：摘要 / 正文 / 表 / 图 / 附录 / 登记表之间必须一致。',
      owner: 'math-consistency',
      columns: [
        { key: 'audit_id', label: '审计ID' },
        { key: 'artifact_a', label: '工件A' },
        { key: 'artifact_b', label: '工件B' },
        { key: 'field', label: '比对字段' },
        { key: 'value_a', label: '值A' },
        { key: 'value_b', label: '值B' },
        { key: 'consistent', label: '一致', options: ['Y', 'N'] },
        { key: 'fix', label: '修复动作', wide: true }
      ]
    },
    {
      id: 'review_pass_items', file: 'review_pass_items.csv', name: '审查通过项',
      desc: '评委视角审查的通过项（最终稿要求 ≥5 条），映射到六维评分风险。',
      owner: 'math-review',
      columns: [
        { key: 'item_id', label: '条目ID' },
        { key: 'dimension', label: '评分维度' },
        { key: 'pass_item', label: '通过项', wide: true },
        { key: 'evidence_ref', label: '证据引用' },
        { key: 'judge_risk', label: '评委风险', options: ['P0', 'P1', 'P2'] },
        { key: 'fixed', label: '已修复', options: ['Y', 'N'] }
      ]
    }
  ];

  /* ---------- 4. 事件门禁（必须触发 hub QC 的事件） ---------- */
  const EVENT_GATES = [
    { id: 'eg1', text: '首次阅读题目陈述', module: 'math-problem-reader' },
    { id: 'eg2', text: '子问题或交付物发生变化', module: 'math-hub' },
    { id: 'eg3', text: '模型路线需要外部方法先例、领域机理、基线或标准', module: 'math-literature' },
    { id: 'eg4', text: '主模型路线发生改变', module: 'math-hub' },
    { id: 'eg5', text: '正式代码运行即将开始', module: 'math-code' },
    { id: 'eg6', text: '某个声明 / 结果 / 图 / 摘要句 / 结论要提升为论文级', module: 'math-hub' },
    { id: 'eg7', text: '准备最终提交包', module: 'math-compliance' },
    { id: 'eg8', text: '对话上下文变化，可能出现过期假设', module: 'math-hub' },
    { id: 'eg9', text: '图表要进入正文（图证据行 + 视觉就绪）', module: 'math-figure' }
  ];

  /* ---------- 5. Hub 红线（违反即阻塞，不得软化） ---------- */
  const RED_LINES = [
    { id: 'rl1', text: '激活子问题、交付物、官方规则或源文件含糊不清' },
    { id: 'rl2', text: '路线在结论已定之后反向引用，或文献思路未经适配直接照搬' },
    { id: 'rl3', text: '模型只有名字，没有变量、目标、约束、单位、结果 schema 或验证' },
    { id: 'rl4', text: '代码生成了数字，却没有交接、运行记录或验证状态' },
    { id: 'rl5', text: '脆弱参数、权重、容差、随机搜索或假设缺乏稳健性方案' },
    { id: 'rl6', text: '方程、单位、边界情形或可行性措辞未检查' },
    { id: 'rl7', text: '摘要 / 正文 / 表 / 图 / 附录 / 登记表数值互相矛盾' },
    { id: 'rl8', text: '图很漂亮但未绑定到某个声明和某个结果来源' },
    { id: 'rl9', text: '引用未核验，或支撑范围比正文声明更窄' },
    { id: 'rl10', text: '创新声明缺少前向测试、基线失败、被改组件或论文级证据边界' },
    { id: 'rl11', text: '复用的模板残留了旧竞赛的数值、路径、场景标签或结论' },
    { id: 'rl12', text: '最终行文使用了 candidate / relaxed / stale / unchecked / diagnostic 输出' },
    { id: 'rl13', text: '在没有明确派发请求的情况下就启动 DAG' }
  ];

  /* ---------- 6. 路由表（任务 → 模块） ---------- */
  const ROUTING = [
    { task: '首读解读、附件清点、歧义词、依赖关系、评分重点', module: 'math-problem-reader' },
    { task: '文献启发的题目分解、方法先例侦察、基线发现、候选路线比较', module: 'math-literature' },
    { task: '变量、假设、方程、算法、验证、稳健性、代码交接', module: 'math-model' },
    { task: '单位、公式、边界、守恒、可行性措辞、假设损失检查', module: 'math-verifier' },
    { task: '可复现计算、仿真、求解器日志、表格、图、诊断、登记表', module: 'math-code' },
    { task: '图表选择、题注、图证据行、附录降级、图后结论', module: 'math-figure' },
    { task: '摘要、关键词、首页声明、高密度摘要', module: 'math-abstract' },
    { task: '论文结构、LaTeX、渲染 PDF、图表位置、最终视觉检查', module: 'math-latex' },
    { task: '符号、记法、单位、结果表、表格压缩', module: 'math-table' },
    { task: '跨工件的值 / 单位 / 场景 / 状态对齐', module: 'math-consistency' },
    { task: '面向评委的风险审计、评分风险、可读性、创新性、可能提问', module: 'math-review' },
    { task: '官方规则、匿名性、AI 披露、代码可复现性、清单、包就绪', module: 'math-compliance' },
    { task: '引用核验、标准、政策、DOI / BibTeX 检查、来源分级、声明↔文献映射', module: 'math-literature' },
    { task: '论文资产、样式控制、脚手架、登记表、模板残留检查', module: 'math-templates' },
    { task: '范围、模型质量、证据充分性、措辞一致性、合规、AI 披露、提交就绪', module: 'math-hub' }
  ];

  /* ---------- 7. 六维评分风险（映射自 math-hub/references/scoring.md 思路） ---------- */
  const SCORING_DIMENSIONS = [
    { id: 'sd1', name: '摘要与问题重述', hint: '是否回答交付物、方法与结论密度' },
    { id: 'sd2', name: '模型建立与创新性', hint: '假设合理性、机理清晰度、路线适配度' },
    { id: 'sd3', name: '求解方法与算法', hint: '算法正确性、复杂度、可复现性' },
    { id: 'sd4', name: '结果分析与灵敏度', hint: '结果解释、误差分析、灵敏性与稳健性' },
    { id: 'sd5', name: '模型检验与推广', hint: '验证设计、边界情形、模型评价与推广' },
    { id: 'sd6', name: '写作规范与图表', hint: '结构、符号统一、图表可读性、引用规范' }
  ];

  /* ---------- 8. 最终提交门禁清单 ---------- */
  const FINAL_GATE = [
    { id: 'fg1', group: '交付物', text: '每个分问的必需交付物均已产出，deliverable_matrix 全绿', block: true },
    { id: 'fg2', group: '交付物', text: '正文覆盖全部题目要求，无遗漏小问', block: true },
    { id: 'fg3', group: '证据链', text: '每条论文级声明在 claim_ledger 中已核验且绑定来源', block: true },
    { id: 'fg4', group: '证据链', text: '所有引用结果在 result_registry 中为 paper-ready 且已冻结', block: true },
    { id: 'fg5', group: '证据链', text: '每张正文图在 figure_evidence 中绑定 claim_id 且视觉检查 pass', block: true },
    { id: 'fg6', group: '一致性', text: 'consistency_audit 无未修复的 N 项', block: true },
    { id: 'fg7', group: '一致性', text: '全文无 candidate / stale / diagnostic-only 措辞残留', block: true },
    { id: 'fg8', group: '可复现', text: 'reproduce_all.py 可从干净环境一键复现全部 paper-ready 结果', block: true },
    { id: 'fg9', group: '可复现', text: 'run_record 记录了环境、种子与输出路径', block: false },
    { id: 'fg10', group: '合规', text: '匿名性检查通过：正文/文件名/代码注释不含学校、姓名、队号', block: true },
    { id: 'fg11', group: '合规', text: 'AI 使用披露已按官方要求写入指定位置（不得放进摘要/正文/图表画布）', block: true },
    { id: 'fg12', group: '合规', text: '无模板残留：旧竞赛数值、路径、场景标签、结论已清除', block: true },
    { id: 'fg13', group: '合规', text: '提交包结构符合官方要求（论文 PDF + 支撑材料 + 代码）', block: true },
    { id: 'fg14', group: '审查', text: 'review_pass_items 达到 ≥5 条通过项，P0 风险全部修复', block: true },
    { id: 'fg15', group: '审查', text: '评委最可能提出的 3 个问题已有书面回应', block: false }
  ];

  /* ---------- 9. Hub 真实工件快照（同步自 artifacts/handoff/） ----------
   * 说明：这是「真实工件」的只读快照，供「Hub 作战台」视图做工件 ↔ 面板 一致性核对（rl7）。
   * 同步方式：由 index.html 通过 fetch 读取 artifacts/handoff/hub_state.json 覆盖（需本地 HTTP 服务）；
   * 无法 fetch（例如 file:// 打开）时，回落到本快照。快照本身不得手工改写为「期望值」。
   */
  var HUB_ARTIFACT = {
    syncedAt: '2026-09-10',
    source: 'artifacts/handoff/hub_state.json',
    lock: {
      contest: 'CUMCM（高教社杯）',
      problemId: '2026-B',
      stage: 'S7',
      activeSubquestion: '问题1–4（范围已锁定，23 条交付物不裁剪）',
      allowedNextModule: 'math-code',
      stageNote: 'S0–S7 已完成（8/9）：S7 排版+渲染层闭合——正文 12 节成文并渲染为 exports/CUMCM2026B-paper.pdf（44 页，0 错误/0 缺字/0 未定义引用/0 溢出），B-05 关闭；S8 两门禁主体亦已执行（consistency_audit 52 行、review_pass_items 10 行），B-06 关闭，fg6/fg14/fg15 转通过。门禁 11/15、就绪度 91%。当前瓶颈为 E1→E2 正式测试（B-03）与合规产出（B-07）。注：S8 尚未整体闭合，故 stage 仍记为最后完整闭合的 S7。'
    },
    adjudications: [
      { id: 'Q2', item: '问题1 定位区域在检测点数 >2 时的构造规则', decision: '采纳候选 A：各检测点示向度 ±1° 楔形误差带的交集 D = ∩ᵢ Wᵢ', rejected: '候选 B（全部交点构成的凸包）：凸包是交集的超集，会把物理上不可能的位置计入，系统性高估不确定度', decidedAt: '2026-09-10' },
      { id: 'Q3', item: '问题1 定位区域直径取外接多边形还是内接多边形', decision: '两者皆不采纳；采用「精确可行集」口径（Q2 的交集 D）', rejected: '外接多边形（高估区域，覆盖判定趋于乐观）；内接多边形（低估区域，覆盖判定趋于悲观）', decidedAt: '2026-09-10' },
      { id: 'Q4', item: '问题1「以直径为直径的圆能否覆盖定位区域」的判定标准', decision: '采用充要条件：覆盖成立 ⟺ R* = d/2（R* 为 D 的最小覆盖圆半径）；须附证明与明确反例', rejected: '仅给数值观察或仅答「能/不能」而不给充要条件', decidedAt: '2026-09-10' },
      { id: 'Q5', item: '问题2「较好的定位效果」的量化度量', decision: '主度量 = 定位区域直径 d；辅度量 = 定位区域面积 a；两者均须报告', rejected: '期望值聚合（需引入误差分布假设，与 Q9「误差单点固定、不可平均」矛盾）', decidedAt: '2026-09-10' },
      { id: 'Q7', item: '问题3「确保全部清除」与时间上限是否冲突、是否需分级降级', decision: '解除冲突项。严格全清除为硬约束，不降级、不放弃任何干扰源', rejected: '分级降级（保底清除数量优先）——会使「确保全部清除」沦为概率陈述', decidedAt: '2026-09-10' },
      { id: 'Q14', item: '「时间越短越好」与表 1「平均定位清除时间」指虚拟时间还是程序运行时间', decision: '一切效能指标以虚拟时间 t_v 为准；现实程序运行时间为合规硬上限（≤1200 s），表 1 按实测填写', rejected: '把现实 1200 s 当作虚拟时间预算（两条独立时钟，不可混用）', decidedAt: '2026-09-10' },
      { id: 'Q15', item: '问题2「第二检测点候选区域」的表述口径', decision: '定义为效果度量的水平集 C_ε = {B : J(B) ≤ ε}，叠加可探测约束；ε 须做灵敏度', rejected: '后验并集口径（过严，解集可能退化为空或不可解析）', decidedAt: '2026-09-10' },
      { id: 'Q16', item: '演练测试结束后界面显示的真值可否使用', decision: '仅演练阶段可用于校准与自查；正式测试不得以任何形式依赖，正文引用须标注来源', rejected: '在正式测试策略中依赖真值（违反题面约定）', decidedAt: '2026-09-10' }
    ],
    deliverables: [
      { sub: '问题1', deliverable: '交会定位法计算多边形定位区域直径的算法', status: 'done' },
      { sub: '问题1', deliverable: '定位区域多边形的构造定义与直径度量说明', status: 'done' },
      { sub: '问题1', deliverable: '以直径为直径的圆能否覆盖定位区域的判定', status: 'done' },
      { sub: '问题1', deliverable: '算法伪代码与复杂度分析', status: 'done' },
      { sub: '问题1', deliverable: '小规模算例与独立方法比对验证', status: 'done' },
      { sub: '问题2', deliverable: '定位效果度量定义', status: 'done' },
      { sub: '问题2', deliverable: '第二检测点选择策略', status: 'done' },
      { sub: '问题2', deliverable: '第二检测点候选区域', status: 'done' },
      { sub: '问题2', deliverable: '策略有效性数值验证', status: 'done' },
      { sub: '问题3', deliverable: '机器狗自动搜索定位及清除策略', status: 'done' },
      { sub: '问题3', deliverable: '搜索与清除算法及程序实现', status: 'done' },
      { sub: '问题3', deliverable: '演练测试统计值', status: 'done' },
      { sub: '问题3', deliverable: '三次正式测试结果表', status: 'pending' },
      { sub: '问题3', deliverable: '三次正式测试模拟器日志文件', status: 'pending' },
      { sub: '问题4', deliverable: '定向干扰源识别与no_signal三分支判别策略', status: 'done' },
      { sub: '问题4', deliverable: '全向与定向混合的检测与清除策略及算法', status: 'done' },
      { sub: '问题4', deliverable: '演练测试统计值', status: 'done' },
      { sub: '问题4', deliverable: '三次正式测试结果表', status: 'pending' },
      { sub: '问题4', deliverable: '三次正式测试模拟器日志文件', status: 'pending' },
      { sub: '全局', deliverable: '论文全文（摘要与模型与求解与检验与评价）', status: 'done' },
      { sub: '全局', deliverable: '支撑材料包（源程序与正式测试日志）', status: 'pending' },
      { sub: '全局', deliverable: 'AI使用披露', status: 'pending' },
      { sub: '全局', deliverable: '匿名性与模板残留自查', status: 'pending' }
    ],
    unifiedWording: [
      '示向度 φ：x 轴正向逆时针至「检测点→干扰源」向量的夹角，单位 °，范围 [0,360)',
      '定位区域 D：各检测点示向度 ±1° 楔形误差带的交集（Q2），非交点凸包',
      '定位区域直径 d = diam(D)：D 内任意两点距离的最大值，单位 m',
      '最小覆盖圆半径 R*：包含 D 的最小圆的半径；覆盖性判定用 R* = d/2（Q4）',
      '定位效果度量 J：主度量 = 定位区域直径 d；辅度量 = 定位区域面积 a（Q5）',
      '有效接收半径 R：干扰源最大可被有效接收距离，1000–1500 m，接口不返回',
      '覆盖角 Ω：定向源有效方向两侧各 90°（含边界），全向源 Ω=360°',
      '测向机当前频道 c_m 与清除目标频道 c_t：两者独立，/clear 不改变 c_m',
      '移动耗时 τ_move：直线距离 / 5，单位 s',
      '检测耗时 τ_meas：5 + 1·[本次 channel ≠ c_m]，单位 s',
      '清除耗时 τ_clr：未发现 3 s；成功清除 5 s（精确定位 3 s + 清除 2 s）',
      '虚拟时间 t_v：仅由 /measure 与 /clear 的虚拟耗时累加，上限 360000 s；一切效能指标以其为准（Q14）',
      '现实程序运行时间：/enter 起的真实墙钟时间，上限取「25 分钟窗口截止」与「/enter 后 1200 s」较早者；虚拟耗时不在现实中等待',
      '候选区域 C_ε：第二检测点效果度量的水平集 {B : J(B) ≤ ε}（Q15）',
      'LSC 局部环绕判据：若 ∀p ∈ 目标区域均有 p ∈ int(conv(S ∩ B(p, R_min)))，R_min = 1000 m，则任一方向任意未知的定向源必被探测；其为充要条件，且已由 21601 点网格校验通过率 = 1.000000（B-01′ 已关闭）'
    ],
    candidateOnly: [
      'research_brief.md §4.3–4.5 的文献巡游长度/耗时量级估算：仅作方法先例参考，不得进正文（rl4/rl9）',
      '问题3 的 7 站位环方案与问题4 的 LSC 三环 46 站位方案均为本文提出的设计（题面未规定站位数与站位）；其覆盖率/LSC 通过率为本文数值结果，若正文声称「确保全部清除」须同时给出该设计假设（R_min = 1000 m 最坏情形、巡游遍历全部站位）与漏检率对照（7 站位 0.1950 vs 三环 0.0000），不得把设计前提隐去'
    ],
    paperReadyConclusions: [
      { id: 'PR-01', sub: '问题1', text: '两站交会定位区域直径 d = 7986.178952 m、最小覆盖圆半径 R* = 3993.089476 m、判据量 2R*/d = 1.000000（覆盖成立）', evidence: 'result_registry RES001–RES003 · R01_q1_diameter' },
      { id: 'PR-02', sub: '问题1', text: '覆盖性充要条件 R* = d/2 在 5000 个随机凸多边形上复算不一致数为 0；等边三角形成最小反例（R*/d = 1/√3 ≈ 0.5774）', evidence: 'D004 · V80' },
      { id: 'PR-03', sub: '问题1', text: '几何内核三重互校：半平面交↔解析、旋转卡壳↔暴力、Welzl↔暴力，偏差分别为 0 / 0 / 0；面积低差异采样相对误差 1.429e-06（阈值 1e-3）', evidence: 'D001–D003 · POC-03' },
      { id: 'PR-04', sub: '问题2', text: '三种偏好的最优第二检测点互不相同：精度优先 (θ*=132°, r*=1550 m, J_diam = 78.363546 m)；行走优先 (24°, 425 m, 360.146076 m)；有约束 (49°, 1075 m, 112.393097 m)', evidence: 'RES010–RES013 · D015' },
      { id: 'PR-05', sub: '问题2', text: '候选区域阈值标定 ε₀ = 112.564806 m，对应 C_ε 面积 3.235333×10⁶ m²；±40% 扰动下 C_ε 面积随 ε 单调不减（0 / 3.235333×10⁶ / 8.687889×10⁶ m²）', evidence: 'RES014–RES015 · D013/D014' },
      { id: 'PR-06', sub: '问题2', text: '移动代价与目标函数等价形：τ_move = r / 5（实测 425 m→85 s、1075 m→215 s）；obj = J_diam + 5·τ_move = 785.146076 m（量纲齐次性已核验）', evidence: 'V76/V84/V85 · R02_q2_second_point' },
      { id: 'PR-07', sub: '问题3', text: '7 站位环方案：环半径闭式解 ρ* = 1122.9558 m（相切临界）；对半径 1800 m 圆域按 R_min = 1000 m 的覆盖率为 1.000000（1×10⁵ 采样、未覆盖 0 点、最远点距 997.206 m）', evidence: 'RES020/RES021 · D020/D021' },
      { id: 'PR-08', sub: '问题3', text: '16 源演练：单次 t_v = 6879.9 s、清除率 1.0000；30 次蒙特卡洛 t_v 均值 7952.4 ± 1088.4 s、P95 = 9340.7 s、清除率 1.0000；t_v 逐项审计偏差 0', evidence: 'RES022–RES026 · D022/D024/D026' },
      { id: 'PR-09', sub: '问题3', text: '清除门限经订正为 R* ≤ r_clr（精确）/ d ≤ √3·r_clr = 34.6410 m（充分）；两站 β=90° 在 ρ=1500 m 下 R* = 37.039 m 不达标，环绕 4 站 r=600 m 时 R* = 14.557 m 达标 ⇒ 须 ≥3 站；旧式 d ≤ 2r_clr = 40 m 已弃用', evidence: 'RES050–RES052 · D050–D053 · V86' },
      { id: 'PR-10', sub: '问题4', text: 'LSC 判据数值校验：推荐三环 46 站位设计在 21601 点（Δr = 10 m, Δθ = 3°）上通过率 1.000000、未通过 0 点；基线两环 12 站位通过率 0.461830（未通过 11625 点）被否证', evidence: 'RES030/RES031 · D030/D031/D044 · POC-05' },
      { id: 'PR-11', sub: '问题4', text: '定向源漏检率对照：7 站位设计 0.1950（200 次蒙特卡洛、确定性漏检）vs LSC 三环设计 0.0000；混合源演练 t_v = 12853.0 s、清除率 1.0000、漏检 0、复访次数 0', evidence: 'RES033–RES036 · D034/D035/D038/D039' },
      { id: 'PR-12', sub: '问题4', text: '可辨识性条件：两观测点夹角 ψ = 180° 时相容解集占比 0（完全可辨识）；ψ = 150° 残余歧义 0.0806（< 0.10）；实测一致率满足解析式 (180°−ψ)/360°，最大偏差 2.8e-3 ⇒ 正式复访建议取 ψ ≥ 170°', evidence: 'RES032 · D032/D033/D036/D037 · V87' }
    ],
    blockers: [
      { id: 'B-03', severity: 'P1', module: 'math-code', desc: '模拟器正式测试机会未使用：问题3 与问题4 各 3 次正式测试（E2）尚未启动，且「中止测试」同样消耗次数；exports/ 仍缺正式测试结果表与日志，叠加 2026-09-13 17:30 硬截止', stop: '策略在演练测试中达标（同类场景连续 N 次成功率 100%）之前，不得启动正式测试；启动后不得中途放弃', evidence: '附件1 §2.5；run_record.csv（无 E1/E2 记录）', resolved: false },
      { id: 'B-05（v6 关闭）', severity: 'P1', module: 'math-latex + math-abstract', desc: '论文段落层零落地（v4 时 11 节全为 TODO 骨架）；v6 已关闭：01–10 全部章节以本题素材落笔并渲染为 44 页 PDF', stop: '不得用 candidateOnly 内容充当结论（rl12）', evidence: 'paper/sections/*.tex；exports/CUMCM2026B-paper.pdf', resolved: true },
      { id: 'B-06（v7 关闭）', severity: 'P1', module: 'math-consistency + math-review', desc: '证据链台账残余空缺：consistency_audit.csv 与 review_pass_items.csv 曾为 0 行；v7 已关闭：分别填充为 52 行与 10 行，其中 3 处正文不一致已就地修复', stop: '跨工件数值比对须逐项可复算、无未修复项；review_pass_items 须 ≥5 条通过项', evidence: 'consistency_audit.csv（52 行）· review_pass_items.csv（10 行）', resolved: true },
      { id: 'B-07', severity: 'P2', module: 'math-compliance + math-hub', desc: '合规类交付物可立即产出却未启动 + 可复现路径不可移植：G-03/G-04 仍 pending；run_record.csv 的 command/env 含本机绝对路径与用户名，使 fg8 不可执行且可能泄露个人信息', stop: 'G-03/G-04 立即产出并置于官方指定位置；run_record 命令串改用可移植形式后重生成', evidence: 'deliverable_matrix G-03/G-04；run_record.csv command 列', resolved: false },
      { id: 'B-08', severity: 'P2', module: 'math-hub', desc: '面板快照二次断链风险：js/data.js 的 HUB_ARTIFACT/DAG_NODES 仍为 hub_state.json 的手工副本；本轮已同步至 v7，但多副本结构未消除', stop: '确立 hub_state.json 为唯一权威；面板应读取导出的状态 JSON 或删除硬编码快照并标注只读', evidence: 'js/data.js HUB_ARTIFACT；hub_state.json v7', resolved: false }
    ],
    resolvedBlockers: [
      { id: 'B-00（已撤回）', desc: '原 P0：时间预算可行性未论证（「总路径长度须 ≤ 5 km」）', resolution: '前提错误，整条撤回。确认题目存在两条独立时钟，现实 1200 s 不构成虚拟时间预算；原「5 km 上界」已跨工件同步删除（rl7）', replacedBy: 'Q14（已裁定）+ B-02（已关闭）' },
      { id: 'B-01（原 P1）', desc: '问题1 定位区域在检测点 >2 时的构造规则未裁定', resolution: '已裁定，见 adjudications Q2 / Q3' },
      { id: 'B-01′（P0→P1，已关闭）', desc: '问题4 定向源「不漏源」LSC 判据缺数值校验', resolution: '已关闭：推荐三环 46 站位在 21601 点通过率 1.000000、未通过 0 点；基线两环 12 站位 0.461830 被否证' },
      { id: 'B-02（原 P1，已关闭）', desc: '现实程序运行时间守卫缺失', resolution: '已关闭：guard.py 提供 min(预算, 1200) 截断判据并由 q3/q4 主循环调用，POC-04 14/14 通过' },
      { id: 'B-04（原 P1，已关闭）', desc: 'S3 验证设计全部未执行，推论数值均为纸面估算', resolution: '已关闭：run_record 9 条 success、诊断 38 项、结果 26 条 frozen、核验 91 项；纸面估算全部被可复现值替代' },
      { id: 'G-01（原 —）', desc: 'MQ-01…MQ-20 全部未满足（无模型实体）', resolution: '已解除：MQ-01…MQ-20 全部判定满足（MQ-20 数值校验已完成）' }
    ],
    gates: {
      compliance: 'unknown', aiDisclosure: 'required-pending', budget: 'at-risk',
      budgetNote: '本门禁指赛程与正式测试机会预算（距硬截止 2026-09-13 17:30 约 3 天，E1/E2 均未启动）。经复核，虚拟时间预算与程序计算预算均宽松：实测演练虚拟耗用 6879.9 s（问题3）/ 12853.0 s（问题4 混合源），占虚拟上限 360000 s 的约 2%–4%。不得把本门禁与时间口径混为一谈。'
    },
    counts: { claims: 12, claimsVerified: 12, results: 26, resultsFrozen: 26, figures: 11, figuresPassed: 11, runs: 9, pocPassed: 5, verifications: 91, diagnostics: 38, diagnosticsFailed: 0, consistencyIssues: 0, reviewPassItems: 17, reviewFindings: 14 },
    redLinesViolated: [],
    finalGate: { passed: 11, total: 15 },
    readinessFormula: '20% × (已完成阶段数 / 9) + 25% × (fg 通过数 / 15) + 20% × (已核验声明 / 声明) + 20% × (已冻结结果 / 结果) + 15% × (已通过图 / 图)；空分母项计 0；存在未解 P0 时取计算值与 5% 的较小值',
    readiness: 91,
    verdict: 'conditional',
    verdictNote: '阶段 S0–S7 已完成（8/9 ⇒ 17.8%）；门禁 11/15（73.3% ⇒ 18.3%）、已核验声明 12/12（20%）、结果冻结 26/26（20%）、图 11/11（15%）⇒ 合计 91.1% ≈ 91%。未解 P0 已清零，故不受 5% 上限约束。判定 conditional：仍有未解项（B-03 正式测试未启动压制 fg13 / B-07 合规与可复现路径 / B-08 面板快照结构风险）；fg1/fg8/fg11/fg13 仍未通过，故不得判 pass。'
  };

  /* ---------- 9b. DAG 节点状态快照（同步自 artifacts/handoff/dag.md） ---------- */
  var DAG_NODES = [
    { id: 'N0', module: 'math-templates', task: '铺设脚手架、登记表资产、论文骨架', status: 'done' },
    { id: 'N1', module: 'math-problem-reader', task: '首读题面、清点附件、标记歧义', status: 'done' },
    { id: 'N2', module: 'math-hub', task: 'QC 锁：范围 / 交付物 / 术语 / 阻塞项', status: 'done' },
    { id: 'N3', module: 'math-hub', task: '裁定 Q2/Q3/Q4/Q5/Q7/Q14/Q15/Q16', status: 'done' },
    { id: 'N4', module: 'math-literature', task: '方法先例侦察（research_brief / method_source_matrix / idea_bank）', status: 'done' },
    { id: 'N5', module: 'math-hub', task: '主模型路线选定（冻结）', status: 'done' },
    { id: 'N6', module: 'math-model', task: '问题1 建模：楔形交集 + 直径算法 + 覆盖性充要条件', status: 'done' },
    { id: 'N7', module: 'math-model', task: '问题2 建模：度量 + 第二检测点策略 + 候选区域水平集', status: 'done' },
    { id: 'N8', module: 'math-model', task: '问题3/4 建模：三段式框架 + 覆盖角判别 + 虚拟时间代价 + 完备性判据', status: 'done' },
    { id: 'N9', module: 'math-verifier', task: '公式 / 量纲 / 边界 / 措辞核验', status: 'done' },
    { id: 'N10', module: 'math-code', task: '真实数据 PoC（≤30 行）：跑通模拟器 4 条指令', status: 'done' },
    { id: 'N11', module: 'math-code', task: '正式实现：定位算法 + 搜索策略 + 时间守卫 + LSC 校验', status: 'done' },
    { id: 'E1', module: '外部：模拟器', task: '演练测试（不限次）——参数调优与成功率验证', status: 'ready' },
    { id: 'N12', module: 'math-verifier+math-code', task: '数值诊断与结果冻结', status: 'done' },
    { id: 'E2', module: '外部：模拟器', task: '正式测试：问题3 三次 + 问题4 三次（中止亦消耗）', status: 'blocked' },
    { id: 'N13', module: 'math-figure+math-table', task: '图表产出（11 张，≥300dpi，绑定 claim_id）', status: 'done' },
    { id: 'N14', module: 'math-abstract+math-latex', task: '正文与摘要成文、渲染 PDF（44 页）；E2 结果表待填', status: 'partial' },
    { id: 'N15', module: 'math-consistency+math-review', task: '一致性审计（consistency_audit 61 行）+ 评委视角审查（review_findings 14 条 · review_pass_items 17 条）', status: 'done' },
    { id: 'N16', module: 'math-compliance+math-hub', task: '合规 / 匿名 / AI 披露 / 最终提交门禁', status: 'ready' }
  ];

  /* ---------- 9c. S3 已产出工件清单（供 Hub 作战台核对） ---------- */
  var S3_ARTIFACTS = [
    { path: 'artifacts/handoff/model_handoff.md', kind: '模型交接（S3 主产物）', note: '问题1–4 模型/算法/schema/验证设计 + 6 个命题与证明' },
    { path: 'artifacts/handoff/assumptions.md', kind: '假设清单', note: 'A01–A22，含脆弱参数汇总与裁定可追溯表' },
    { path: 'artifacts/handoff/hub_state.json', kind: 'Hub 状态锁', note: 'v8 · 阶段 S7 · 8 项裁定 · 门禁 11/15 · 一致性审计 61 行（7 处已修复）· 未解 B-03/B-07/B-08 · readiness 91%' },
    { path: 'artifacts/handoff/dag.md', kind: '派发依赖图', note: 'N0–N8 done；N9/N10 放行；§9 为 math-code 派发指令' },
    { path: 'artifacts/reports/model_quality_review.md', kind: '模型质量审查', note: '§9 为 S3 实体初审：MQ-01…MQ-20 逐条判定' },
    { path: 'artifacts/registries/deliverable_matrix.csv', kind: '交付物矩阵', note: '模型级条目 → wip；证据引用已登记' },
    { path: 'artifacts/handoff/research_brief.md', kind: '文献侦察（S2）', note: '方法先例；§4.2 已附 hub 复核回执' },
    { path: 'artifacts/handoff/problem_brief.md', kind: '题面解读（S1）', note: '范围锁定与歧义清单' }
  ];

  /* ---------- 10. 默认状态（含示例种子行，可一键清空） ---------- */
  function newState() {
    return {
      version: 1,
      meta: {
        projectName: '', contest: 'CUMCM（高教社杯）', problemId: '', team: '',
        startDate: '', deadline: '', createdAt: new Date().toISOString()
      },
      hub: {
        stage: 'S0',
        activeSubquestion: '',
        deliverables: [],
        unifiedWording: [],
        paperReady: [],
        candidateOnly: [],
        blockers: [],
        allowedNextModule: 'math-problem-reader',
        compliance: 'unknown',
        aiDisclosure: 'unknown',
        budget: 'unknown'
      },
      stages: {},       // { [stageId]: 'pending' | 'active' | 'done' }
      gates: {},        // { [gateId]: boolean }
      redlines: {},     // { [redlineId]: 'ok' | 'violated' }
      checklist: {},    // { [fgId]: boolean }
      scoring: {},      // { [sdId]: 'P0'|'P1'|'P2'|'ok' }
      registries: {}    // { [regId]: Row[] }
    };
  }

  return {
    SKILLS, STAGES, REGISTRIES, EVENT_GATES, RED_LINES, ROUTING,
    SCORING_DIMENSIONS, FINAL_GATE, newState,
    HUB_ARTIFACT, DAG_NODES, S3_ARTIFACTS,
    skillById: function (id) { return SKILLS.find(function (s) { return s.id === id; }); },
    registryById: function (id) { return REGISTRIES.find(function (r) { return r.id === id; }); }
  };
})();
