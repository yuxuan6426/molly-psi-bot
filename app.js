const I18N = {
  zh: {
  guide: "店员手册", guideStart: "第一次用？打开店员手册",
  "nav_flow": "业务流程",
  "nav_prompt": "AI 接入",
  "nav_compare": "价值对照",
  "nav_dual": "双形态与三店",
  "btn_repo": "GitHub 仓库",
  "edition_badge": "BOT 工作台",
  "meta_left": "茶饮门店月结 · 本地桌面与 Web 工作台 · APACHE-2.0",
  "meta_pill": "2.0.0-beta.2 · Windows x64",
  "hero_h1": "茉莉奶白月结工作台",
  "hero_lead": "同一天收到两份营业日报，金额却不同。覆盖原件会丢掉依据，相加又会重复记账。工作台保留两份原件，等你选定一份生效，再带入月结草稿。",
  "cta_primary": "复制 AI 助手一键复现指令",
  "cta_flow": "查看核心流程",
  "cta_repo": "打开 GitHub 仓库",
  "s1_tag": "STEP 01",
  "s1_t": "按月归档资料",
  "s1_d": "放入订货单、盘点表、日营收与上期财务表，相同附件自动按内容去重。",
  "s2_tag": "STEP 02",
  "s2_t": "保留冲突原件",
  "s2_d": "同日多份营收不静默覆盖，由负责人对比原件后选择「采用新版」或「保留原版」。",
  "s3_tag": "STEP 03",
  "s3_t": "核对草稿并定稿",
  "s3_d": "生成月结草稿与差异报告，核对账期与八位版本号后再确认定稿。",
  "flow_k": "01 · 核心业务流程与工作台实景",
  "flow_h": "两份同日日报如何保留原件并持久记录选择",
  "flow_caption": "纯矢量瑞士蓝图流程图（自动跟随语言与深浅色主题切换）",
  "flow_open": "新窗口查看原图 ↗",
  "prompt_k": "02 · AI-NATIVE 接入舱",
  "prompt_h": "用 AI 助手复现合成案例或启动本机工作台",
  "t1": "1. AI 一键复现验证",
  "t2": "2. 启动本机 Web 工作台",
  "t3": "3. 适配其他门店格式",
  "btn_copy": "复制这段指令",
  "copied_msg": "已复制，直接粘贴给你的 AI 助手即可。",
  "cmp_k": "03 · 操作对照与关键边界",
  "cmp_h": "普通聊天或手工整理 vs 本机门店工作台",
  "before_h": "手工处理冲突与版本",
  "after_h": "使用本机月结工作台",
  "deliv_h": "公开仓库包含哪些可立即验证的能力",
  "dual_k": "04 · 同店双形态与同系列门店",
  "dual_h": "同店可切换命令行 Skill，三店独立维护",
  "sibling_tag": "AI 助手与命令行套件",
  "sibling_t": "茉莉奶白月结 Skill",
  "sibling_d": "同一门店的命令行与 AI 助手套件，无界面直接处理目录并沉淀本机规则库。",
  "sibling_btn_page": "打开产品页",
  "sibling_btn_repo": "查看仓库",
  "footer_left": "© 2026 缪雨轩 (yuxuan6426) · Apache-2.0 开源 · 通用核算方法与合成样例",
  "footer_right": "零真实门店数据 · 本机配置与账本留在本机",
  "prompts": {
    "p1": {
      "meta": "无需模型密钥，用合成单据验证同日营收冲突与持久化回查",
      "text": "请在 Windows 上复现 https://github.com/yuxuan6426/molly-psi-bot 的 main 分支，放到固定永久目录 D:/StoreLab/molly-psi-bot（保留已有本地改动）。先读 README.md 与 AGENTS.md，在独立 Python 虚拟环境运行 tools/check.py，仅用合成案例，结合 tests/conflicts.py 解释同日两份营收为何只选一份以及重启后如何核实。"
    },
    "p2": {
      "meta": "在本地启动对话工作台（http://127.0.0.1:18832/）",
      "text": "请在 D:/StoreLab/molly-psi-bot 检查 Node.js 24 与 pnpm 10.33.0，执行 pnpm --dir app install --frozen-lockfile --ignore-scripts 与 node tools/start.mjs 启动本机 Web 工作台（默认 http://127.0.0.1:18832/），不要配置任何真实门店账号或上传真实账本。"
    },
    "p3": {
      "meta": "按自有门店导出表结构梳理需要调整的映射字段",
      "text": "请阅读 https://github.com/yuxuan6426/molly-psi-bot 的 runtime/suite/molly_engine.py 与 runtime/suite/category_rules.json，帮我梳理接入自有茶饮门店导出格式需要调整哪些字段映射与分类规则，并在修改前说明如何更新 SHA-256 校验清单。"
    }
  },
  "desk_caption": "桌面版空工作区实景（Web 预览沿用同一套对话、工作文件夹与本机浏览器入口）",
  "b0": "同日重发营业日报时直接覆盖旧文件，事后审计找不到原始依据",
  "b1": "多份重复附件混在同一目录，容易重复计入营收或盘点数量",
  "b2": "已结月份发现漏单需更正时，难以追踪对后续月份期初的影响",
  "b3": "依赖云端上传敏感账本，门店财务数据隐私难以把控",
  "a0": "两份同日冲突原件完整保留，由负责人显式选定并写入本机持久化账本",
  "a1": "按文件内容自动去重附件，缺件时先展示可核实部分并清晰提示缺口",
  "a2": "每次确认绑定账期与八位版本号，已结月份修订前先展示跨期影响",
  "a3": "Web 状态与核算全程留在本机 .local/，不随公开仓库分发真实数据",
  "d0_n": "无密钥合成回归自检",
  "d0_d": "一条命令运行 tools/check.py，校验文件指纹并复现 501/502 冲突持久化案例。",
  "d1_n": "本机 Web 对话工作台",
  "d1_d": "启动 http://127.0.0.1:18832/，体验与桌面版一致的对话、工作文件夹与浏览器入口。",
  "d2_n": "完整脱敏核算引擎",
  "d2_d": "开放对话桥接、月结核算引擎与示例分类规则，便于按自有门店格式扩展。",
  "d3_n": "清晰的数据与版本边界",
  "d3_d": "本分支为 2.0.0-beta.2 源码与 Web 预览版，历史 v1.0.0 安装包早于当前架构。",
  "f0_t": "茉莉奶白月结工作台",
  "f0_d": "同一天收到两份营业日报，金额却不同。覆盖原件会丢掉依据，相加又会重复记账。工作台保留两份原件，等你选定一份生效，再带入月结草稿。",
  "f1_t": "樊登书店月结工作台",
  "f1_d": "一笔咖啡销售同时出现在收银明细与开票页，一本书的进价又恰好等于标价。工作台先去除重复销售，再把异常成本标给店员核实，财务拿到的始终是复核过的版本。",
  "f2_t": "巴黎贝甜月结工作台",
  "f2_d": "11 月 25 日进的面包与 26 日进的纸袋分属两个账期。工作台按门店结账日归集资料，分开核对食品、物耗与实盘，确保下一期从准确的结存起步。"
},
  en: {
  guide: "Staff guide", guideStart: "First shift? Open the staff guide",
  "nav_flow": "Workflow",
  "nav_prompt": "AI Prompts",
  "nav_compare": "Comparison",
  "nav_dual": "Editions & Stores",
  "btn_repo": "GitHub",
  "edition_badge": "WORKBENCH",
  "meta_left": "TEA SHOP CLOSE · LOCAL DESKTOP & WEB WORKBENCH · APACHE-2.0",
  "meta_pill": "2.0.0-beta.2 · Windows x64",
  "hero_h1": "Molly Tea Store Workbench",
  "hero_lead": "Two daily reports arrive for the same date with different totals. Overwriting loses evidence; summing inflates sales. The workbench keeps both originals and lets you pick which total enters the close draft.",
  "cta_primary": "Copy AI Agent Reproduce Prompt",
  "cta_flow": "View Core Flow",
  "cta_repo": "Open GitHub Repo",
  "s1_tag": "STEP 01",
  "s1_t": "File by calendar month",
  "s1_d": "Collect orders, stock counts, daily revenue and prior workbook; identical files deduplicate by content.",
  "s2_tag": "STEP 02",
  "s2_t": "Keep conflict originals",
  "s2_d": "Never overwrite disputed daily totals silently—inspect both originals and pick the active report.",
  "s3_tag": "STEP 03",
  "s3_t": "Review & sign off",
  "s3_d": "Inspect the close draft and discrepancy note, confirm the period and eight-character version.",
  "flow_k": "01 · CORE FLOW & WORKBENCH PREVIEW",
  "flow_h": "How disputed daily reports stay preserved across restarts",
  "flow_caption": "Pure-vector Swiss blueprint diagram (switches automatically with language and theme)",
  "flow_open": "Open Full Vector ↗",
  "prompt_k": "02 · AI-NATIVE PROMPT BAY",
  "prompt_h": "Reproduce the synthetic check or launch the local workbench",
  "t1": "1. Reproduce via AI",
  "t2": "2. Launch Web UI",
  "t3": "3. Adapt store format",
  "btn_copy": "Copy Prompt",
  "copied_msg": "Copied. Paste directly into your AI assistant.",
  "cmp_k": "03 · COMPARISON & BOUNDARIES",
  "cmp_h": "Ad-hoc spreadsheets vs. local Store Workbench",
  "before_h": "Ad-hoc conflict handling",
  "after_h": "With this local Workbench",
  "deliv_h": "What you can verify out of the box",
  "dual_k": "04 · DUAL EDITION & SIBLING STORES",
  "dual_h": "Switch to CLI Skill anytime, or explore sibling stores",
  "sibling_tag": "CLI & AI AGENT SKILL",
  "sibling_t": "Molly Tea Monthly Close Skill",
  "sibling_d": "Headless CLI and AI-agent skill edition for the same store with local rule persistence.",
  "sibling_btn_page": "Product Page",
  "sibling_btn_repo": "GitHub Repo",
  "footer_left": "© 2026 Yuxuan Miao (yuxuan6426) · Apache-2.0 · Generic methods and synthetic fixtures only",
  "footer_right": "Zero private store data · Local-only configs and ledgers",
  "prompts": {
    "p1": {
      "meta": "Zero model keys needed — replay the 501 vs. 502 conflict persistence check",
      "text": "Reproduce main from https://github.com/yuxuan6426/molly-psi-bot on Windows in D:/StoreLab/molly-psi-bot (preserve existing local work). Read README.en.md and AGENTS.md, run tools/check.py in a dedicated Python venv with synthetic cases only, and explain tests/conflicts.py."
    },
    "p2": {
      "meta": "Start the local chat workbench at http://127.0.0.1:18832/",
      "text": "In D:/StoreLab/molly-psi-bot, verify Node.js 24 and pnpm 10.33.0, run `pnpm --dir app install --frozen-lockfile --ignore-scripts` and `node tools/start.mjs` to start the local Web workbench at http://127.0.0.1:18832/. Do not connect real store accounts or upload real ledgers."
    },
    "p3": {
      "meta": "Map your own store export columns and category rules",
      "text": "Inspect runtime/suite/molly_engine.py and runtime/suite/category_rules.json in https://github.com/yuxuan6426/molly-psi-bot, list which columns and category rules must be mapped for another tea-shop export, and explain how to update the SHA-256 manifest."
    }
  },
  "desk_caption": "Empty desktop workspace screenshot (the Web preview shares the exact same chat, folder and browser entry points)",
  "b0": "Overwriting a revised daily report destroys the audit trail of the original file",
  "b1": "Repeated attachments in one folder easily double-count revenue or inventory",
  "b2": "Revising a closed month makes downstream opening impacts hard to trace",
  "b3": "Uploading real store spreadsheets to cloud tools raises privacy concerns",
  "a0": "Preserves both conflicting daily reports and persists the chosen version locally",
  "a1": "Deduplicates identical files by content and highlights missing inputs clearly",
  "a2": "Binds every sign-off to a period and eight-character version before finalizing",
  "a3": "Keeps all Web state and accounting local under .local/ with zero real data in git",
  "d0_n": "Zero-Key Synthetic Check",
  "d0_d": "Run tools/check.py to verify SHA-256 digests and replay the 501/502 conflict test.",
  "d1_n": "Local Web Workbench",
  "d1_d": "Launch http://127.0.0.1:18832/ with the same chat, folder and browser tools as desktop.",
  "d2_n": "Open Accounting Engine",
  "d2_d": "Sanitized MCP bridge, Python calculation engine and example rules ready to adapt.",
  "d3_n": "Clear Version Boundary",
  "d3_d": "This branch ships 2.0.0-beta.2 Web source and checks; the old v1.0.0 installer predates it.",
  "f0_t": "Molly Tea Store Workbench",
  "f0_d": "Two daily reports arrive for the same date with different totals. Overwriting loses evidence; summing inflates sales. The workbench keeps both originals and lets you pick which total enters the close draft.",
  "f1_t": "Fandeng Bookstore Workbench",
  "f1_d": "A coffee sale appears in both POS details and the invoice tab, while a book's recorded cost equals its list price. The workbench removes duplicate sales and flags suspect costs for staff review before finance sees the draft.",
  "f2_t": "Paris Baguette Store Workbench",
  "f2_d": "Bread delivered on November 25 and bags delivered on November 26 belong to different periods. The workbench groups records by store cutoff, reconciles food and supplies separately, and carries opening balances accurately."
}
};

(function initStoreBlueprintSite() {
  const html = document.documentElement;
  const params = new URLSearchParams(window.location.search);
  let lang = params.get('lang') === 'en' ? 'en' : 'zh';
  let theme = params.get('theme') === 'dark' ? 'dark' : 'light';
  let activeTab = 'p1';

  const langBtn = document.getElementById('lang-toggle');
  const themeBtn = document.getElementById('theme-toggle');
  const coverImg = document.getElementById('cover-img');
  const flowImg = document.getElementById('flow-img');
  const flowLink = document.getElementById('flow-link');
  const sibPageLink = document.getElementById('sibling-page-link');
  const promptMeta = document.getElementById('prompt-meta');
  const promptText = document.getElementById('prompt-text');
  const copyBtn = document.getElementById('copy-prompt');
  const copyStatus = document.getElementById('copy-status');
  const tabBtns = Array.from(document.querySelectorAll('[data-prompt-tab]'));

  function updateVisuals() {
    const coverSrc = `assets/cover-${lang}-${theme}.svg`;
    const flowSrc = `assets/flow-${lang}-${theme}.svg`;
    if (coverImg) coverImg.setAttribute('src', coverSrc);
    if (flowImg) flowImg.setAttribute('src', flowSrc);
    if (flowLink) flowLink.setAttribute('href', flowSrc);
    if (sibPageLink) {
      sibPageLink.setAttribute('href', `https://yuxuan6426.github.io/molly-store-psi/${lang === 'en' ? '?lang=en' : ''}`);
    }
  }

  function updatePrompt() {
    const item = I18N[lang].prompts[activeTab];
    if (promptMeta) promptMeta.textContent = item.meta;
    if (promptText) promptText.textContent = item.text;
    tabBtns.forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.promptTab === activeTab);
    });
    if (copyStatus) copyStatus.textContent = '';
  }

  function applyState() {
    const dict = I18N[lang];
    html.setAttribute('lang', lang === 'en' ? 'en' : 'zh-CN');
    html.setAttribute('data-theme', theme);
    document.querySelectorAll('[data-i18n]').forEach((el) => {
      const key = el.getAttribute('data-i18n');
      if (key && key in dict) el.textContent = dict[key];
    });
    if (langBtn) langBtn.textContent = lang === 'zh' ? 'EN' : '中文';
    if (themeBtn) themeBtn.textContent = theme === 'light' ? 'DARK' : 'LIGHT';
    document.querySelectorAll('.guide-entry').forEach(a => a.href = 'guide.html?lang=' + lang + '&theme=' + theme);
    updateVisuals();
    updatePrompt();
  }

  if (langBtn) {
    langBtn.addEventListener('click', () => {
      lang = lang === 'zh' ? 'en' : 'zh';
      applyState();
    });
  }

  if (themeBtn) {
    themeBtn.addEventListener('click', () => {
      theme = theme === 'light' ? 'dark' : 'light';
      applyState();
    });
  }

  tabBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      activeTab = btn.dataset.promptTab || 'p1';
      updatePrompt();
    });
  });

  if (copyBtn) {
    copyBtn.addEventListener('click', async () => {
      const text = I18N[lang].prompts[activeTab].text;
      try {
        await navigator.clipboard.writeText(text);
      } catch {
        const ta = document.createElement('textarea');
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        ta.remove();
      }
      if (copyStatus) copyStatus.textContent = I18N[lang].copied_msg;
    });
  }

  applyState();
})();
