(function () {
  const data = window.CRYPTO_EXCHANGE_DATA;
  if (!data || !Array.isArray(data.records)) return;

  const LANGS = ["en", "zh", "ja", "ko", "vi", "es", "ru"];
  const EXCHANGES = ["all", "binance", "okx", "bybit", "bitget", "gate", "mexc", "kucoin", "htx", "bitmart"];
  const EXCHANGE_LABELS = {
    all: "All",
    binance: "Binance",
    okx: "OKX",
    bybit: "ByBit",
    bitget: "BitGet",
    gate: "Gate",
    mexc: "MEXC",
    kucoin: "KuCoin",
    htx: "HTX",
    bitmart: "BitMart"
  };
  const EXCHANGE_DOMAINS = {
    binance: "binance.com",
    okx: "okx.com",
    bybit: "bybit.com",
    bitget: "bitget.com",
    gate: "gate.io",
    mexc: "mexc.com",
    kucoin: "kucoin.com",
    htx: "htx.com",
    bitmart: "bitmart.com"
  };
  const REFERRALS = {
    binance: "https://www.binance.com/activity/referral/offers/claim?ref=CPA_00Q4YLRX2V",
    okx: "https://www.okx.com/join/80743280",
    bybit: "https://www.bybit.com/invite?ref=QP3K4NP",
    bitget: "https://www.bitget.com/register?clacCode=FWDPYXPL",
    gate: "https://www.gateport.business/share/OVJDGJLR",
    mexc: "https://promote.mexc.com/r/SJsEdPIKzb",
    kucoin: "https://www.kucoin.com/r/rf/VHP8B426",
    htx: "https://www.htx.com/invite/en-us/1f?invite_code=3n3ee223",
    bitmart: "https://www.bitmart.com/zh-CN/invite/cMDN5J"
  };
  const LOCALE_LABELS = {
    en: "English",
    zh: "中文",
    ja: "日本語",
    ko: "한국어",
    vi: "Tiếng Việt",
    es: "Español",
    ru: "Русский"
  };
  const LANGUAGE_NATIVE_NAMES = {
    en: "English",
    zh: "中文",
    ja: "日本語",
    ko: "한국어",
    vi: "Tiếng Việt",
    es: "Español",
    ru: "Русский"
  };
  const COPY = {
    en: {
      kicker: "Activity intelligence board",
      heroDescription: "Track multilingual activity announcements from major crypto exchanges in one compact archive.",
      inviteTitle: "Referral links",
      inviteAction: "claim rewards",
      dateTitle: "Activity date",
      dateAll: "All",
      dateCount: "activities",
      resultsTitle: "Activity briefs",
      resultsHint: "Default filter: selected exchange + selected date.",
      languageBadge: "Content language",
      empty: "No activities are available for the current filter.",
      openDetail: "Open detail",
      fallbackNotice: "Shown in fallback content language",
      detailBack: "Back to homepage",
      detailMissing: "This activity could not be found.",
      detailReferralAction: "Click to claim activity rewards",
      detailOriginal: "Original announcement"
    },
    zh: {
      kicker: "活动情报看板",
      heroDescription: "聚合主流加密交易所多语言活动公告，快速查看活动入口与详情。",
      inviteTitle: "邀请链接",
      inviteAction: "领取奖励",
      dateTitle: "活动日期",
      dateAll: "All",
      dateCount: "条活动",
      resultsTitle: "活动简介",
      resultsHint: "默认筛选：当前交易所 + 当前日期。",
      languageBadge: "公告语言",
      empty: "当前筛选条件下没有可展示的活动。",
      openDetail: "查看详情",
      fallbackNotice: "当前为回退语言内容",
      detailBack: "返回首页",
      detailMissing: "未找到该活动公告。",
      detailReferralAction: "点击领取活动奖励",
      detailOriginal: "原始公告"
    },
    ja: {
      kicker: "アクティビティ情報ボード",
      heroDescription: "主要取引所の多言語アクティビティ告知を、ひとつの画面で素早く確認できます。",
      inviteTitle: "招待リンク",
      inviteAction: "報酬を受け取る",
      dateTitle: "告知日付",
      dateAll: "All",
      dateCount: "件のアクティビティ",
      resultsTitle: "アクティビティ概要",
      resultsHint: "既定の絞り込み: 選択中の取引所 + 選択日付。",
      languageBadge: "本文言語",
      empty: "現在の条件に一致するアクティビティはありません。",
      openDetail: "詳細を見る",
      fallbackNotice: "代替言語の内容を表示中",
      detailBack: "ホームへ戻る",
      detailMissing: "このアクティビティは見つかりませんでした。",
      detailReferralAction: "報酬を受け取る",
      detailOriginal: "元の告知"
    },
    ko: {
      kicker: "활동 인텔리전스 보드",
      heroDescription: "주요 거래소의 다국어 활동 공지를 한 화면에서 빠르게 확인할 수 있습니다.",
      inviteTitle: "초대 링크",
      inviteAction: "보상 받기",
      dateTitle: "활동 날짜",
      dateAll: "All",
      dateCount: "개 활동",
      resultsTitle: "활동 요약",
      resultsHint: "기본 필터: 선택한 거래소 + 선택한 날짜.",
      languageBadge: "본문 언어",
      empty: "현재 조건에 맞는 활동이 없습니다.",
      openDetail: "상세 보기",
      fallbackNotice: "대체 언어 콘텐츠 표시 중",
      detailBack: "홈으로 돌아가기",
      detailMissing: "해당 활동 공지를 찾을 수 없습니다.",
      detailReferralAction: "활동 보상 받기",
      detailOriginal: "원문 공지"
    },
    vi: {
      kicker: "Bảng tín hiệu hoạt động",
      heroDescription: "Tổng hợp thông báo hoạt động đa ngôn ngữ từ các sàn lớn trong một giao diện gọn hơn.",
      inviteTitle: "Liên kết mời",
      inviteAction: "Nhận thưởng",
      dateTitle: "Ngày hoạt động",
      dateAll: "All",
      dateCount: "hoạt động",
      resultsTitle: "Tóm tắt hoạt động",
      resultsHint: "Bộ lọc mặc định: sàn đang chọn + ngày đang chọn.",
      languageBadge: "Ngôn ngữ nội dung",
      empty: "Không có hoạt động phù hợp với bộ lọc hiện tại.",
      openDetail: "Xem chi tiết",
      fallbackNotice: "Đang hiển thị nội dung bằng ngôn ngữ thay thế",
      detailBack: "Quay lại trang chủ",
      detailMissing: "Không tìm thấy thông báo hoạt động này.",
      detailReferralAction: "Nhấn để nhận thưởng hoạt động",
      detailOriginal: "Thông báo gốc"
    },
    es: {
      kicker: "Panel de actividades",
      heroDescription: "Reúne anuncios multilingües de actividades de los principales exchanges en una vista más compacta.",
      inviteTitle: "Enlaces de invitación",
      inviteAction: "Reclamar",
      dateTitle: "Fecha de actividad",
      dateAll: "All",
      dateCount: "actividades",
      resultsTitle: "Resumen de actividades",
      resultsHint: "Filtro predeterminado: exchange seleccionado + fecha seleccionada.",
      languageBadge: "Idioma del contenido",
      empty: "No hay actividades para el filtro actual.",
      openDetail: "Abrir detalle",
      fallbackNotice: "Contenido mostrado en idioma alternativo",
      detailBack: "Volver al inicio",
      detailMissing: "No se pudo encontrar esta actividad.",
      detailReferralAction: "Haz clic para reclamar recompensas",
      detailOriginal: "Anuncio original"
    },
    ru: {
      kicker: "Панель активности",
      heroDescription: "Собирает многоязычные анонсы активностей крупных бирж в более компактном интерфейсе.",
      inviteTitle: "Реферальные ссылки",
      inviteAction: "Получить",
      dateTitle: "Дата активности",
      dateAll: "All",
      dateCount: "активностей",
      resultsTitle: "Краткие описания",
      resultsHint: "Фильтр по умолчанию: выбранная биржа + выбранная дата.",
      languageBadge: "Язык контента",
      empty: "Для текущего фильтра активностей нет.",
      openDetail: "Открыть детали",
      fallbackNotice: "Показан резервный язык контента",
      detailBack: "Назад на главную",
      detailMissing: "Эта активность не найдена.",
      detailReferralAction: "Нажмите, чтобы получить награды",
      detailOriginal: "Оригинальный анонс"
    }
  };

  function getCopy(lang) {
    return COPY[lang] || COPY.en;
  }

  function exchangeLabel(exchange) {
    return EXCHANGE_LABELS[exchange] || exchange;
  }

  function getQueryLang() {
    const value = new URLSearchParams(window.location.search).get("lang");
    return LANGS.includes(value) ? value : "en";
  }

  function createEl(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (typeof text === "string") el.textContent = text;
    return el;
  }

  function pickRecords(records, lang) {
    const grouped = new Map();
    records.forEach((record) => {
      if (!grouped.has(record.id)) grouped.set(record.id, []);
      grouped.get(record.id).push(record);
    });
    return Array.from(grouped.values())
      .map((variants) => variants.find((item) => item.language_code === lang))
      .filter(Boolean);
  }

  function exchangeLogoUrl(exchange) {
    const domain = EXCHANGE_DOMAINS[exchange];
    return domain ? `https://www.google.com/s2/favicons?domain=${encodeURIComponent(domain)}&sz=64` : "";
  }

  function buildIndexPage() {
    const app = document.getElementById("app");
    if (!app) return;

    const state = {
      lang: getQueryLang(),
      exchange: "all",
      date: "all"
    };

    app.innerHTML = `
      <div class="page-shell fade-in">
        <section class="hero hero-compact">
          <div class="hero-top">
            <div class="hero-copy">
              <span class="hero-kicker" id="hero-kicker"></span>
              <h1>Crypto Exchange Activities</h1>
              <p id="hero-description"></p>
            </div>
            <select id="language-select" class="language-select" aria-label="Language"></select>
          </div>
        </section>
        <nav id="exchange-nav" class="exchange-nav" aria-label="Exchanges"></nav>
        <section class="dashboard dashboard-tight">
          <div class="stack stack-narrow">
            <article class="panel">
              <div class="panel-inner">
                <div class="panel-title">
                  <h2 id="invite-title"></h2>
                </div>
                <div id="invite-list" class="invite-list"></div>
              </div>
            </article>
            <article class="panel">
              <div class="panel-inner">
                <div class="panel-title">
                  <h3 id="date-title"></h3>
                </div>
                <select id="date-select" class="date-select"></select>
              </div>
            </article>
          </div>
          <article class="panel">
            <div class="panel-inner">
              <div class="results-head">
                <div>
                  <h2 id="results-title"></h2>
                  <p id="results-hint"></p>
                </div>
              </div>
              <div id="card-grid" class="card-grid"></div>
            </div>
          </article>
        </section>
      </div>
    `;

    const languageSelect = document.getElementById("language-select");
    const exchangeNav = document.getElementById("exchange-nav");
    const dateSelect = document.getElementById("date-select");
    const inviteList = document.getElementById("invite-list");
    const cardGrid = document.getElementById("card-grid");

    function getScopeRecords() {
      const filtered = state.exchange === "all"
        ? data.records
        : data.records.filter((item) => item.exchange === state.exchange);
      return pickRecords(filtered, state.lang);
    }

    function getAvailableDates() {
      const dates = Array.from(new Set(getScopeRecords().map((item) => item.date))).sort().reverse();
      return ["all"].concat(dates);
    }

    function getFilteredRecords() {
      return getScopeRecords()
        .filter((item) => state.date === "all" || item.date === state.date)
        .sort((a, b) => (b.date + b.title).localeCompare(a.date + a.title));
    }

    function syncDateSelection() {
      const dates = getAvailableDates();
      if (!dates.includes(state.date)) state.date = "all";
    }

    function renderCopy() {
      const copy = getCopy(state.lang);
      document.getElementById("hero-kicker").textContent = copy.kicker;
      document.getElementById("hero-description").textContent = copy.heroDescription;
      document.getElementById("invite-title").textContent = copy.inviteTitle;
      document.getElementById("date-title").textContent = copy.dateTitle;
      document.getElementById("results-title").textContent = copy.resultsTitle;
      document.getElementById("results-hint").textContent = copy.resultsHint;
    }

    function renderLanguages() {
      languageSelect.innerHTML = "";
      LANGS.forEach((lang) => {
        const option = document.createElement("option");
        option.value = lang;
        option.textContent = LOCALE_LABELS[lang];
        option.selected = lang === state.lang;
        languageSelect.appendChild(option);
      });
    }

    function renderExchanges() {
      exchangeNav.innerHTML = "";
      EXCHANGES.forEach((exchange) => {
        const button = createEl("button", `exchange-pill${state.exchange === exchange ? " is-active" : ""}`, exchangeLabel(exchange));
        button.type = "button";
        button.addEventListener("click", function () {
          state.exchange = exchange;
          syncDateSelection();
          renderExchanges();
          renderDates();
          renderCards();
        });
        exchangeNav.appendChild(button);
      });
    }

    function renderInviteLinks() {
      const copy = getCopy(state.lang);
      inviteList.innerHTML = "";
      Object.keys(REFERRALS).forEach((exchange) => {
        const item = createEl("div", "invite-item invite-row");
        const left = createEl("div", "invite-brand");
        const logo = createEl("img", "exchange-logo");
        logo.src = exchangeLogoUrl(exchange);
        logo.alt = exchangeLabel(exchange);
        left.appendChild(logo);
        const name = createEl("strong", null, exchangeLabel(exchange));
        left.appendChild(name);
        const link = createEl("a", "invite-cta", copy.inviteAction);
        link.href = REFERRALS[exchange];
        link.target = "_blank";
        link.rel = "noreferrer";
        item.appendChild(left);
        item.appendChild(link);
        inviteList.appendChild(item);
      });
    }

    function renderDates() {
      const copy = getCopy(state.lang);
      const dates = getAvailableDates();
      dateSelect.innerHTML = "";
      dates.forEach((date) => {
        const option = document.createElement("option");
        option.value = date;
        option.textContent = date === "all" ? copy.dateAll : date;
        option.selected = date === state.date;
        dateSelect.appendChild(option);
      });
    }

    function renderCards() {
      const copy = getCopy(state.lang);
      const records = getFilteredRecords();
      cardGrid.innerHTML = "";
      if (!records.length) {
        cardGrid.appendChild(createEl("div", "empty-state", copy.empty));
        return;
      }
      records.forEach((record) => {
        const href = `./activity_detail.html?id=${encodeURIComponent(record.id)}&lang=${encodeURIComponent(state.lang)}`;
        const card = createEl("a", "activity-card fade-in");
        card.href = href;
        const fallback = record.language_code !== state.lang;
        card.innerHTML = `
          <div class="card-top">
            <div class="tag-row">
              <span class="tag">${exchangeLabel(record.exchange)}</span>
              <span class="tag is-language">${copy.languageBadge}: ${LANGUAGE_NATIVE_NAMES[record.language_code] || record.language}</span>
              <span class="tag is-date">${record.date}</span>
            </div>
            <span class="inline-link">${copy.openDetail}</span>
          </div>
          <h3>${record.title}</h3>
          <p>${record.excerpt}</p>
          ${fallback ? `<div class="date-meta">${copy.fallbackNotice}</div>` : ""}
        `;
        cardGrid.appendChild(card);
      });
    }

    languageSelect.addEventListener("change", function (event) {
      state.lang = event.target.value;
      const url = new URL(window.location.href);
      url.searchParams.set("lang", state.lang);
      window.history.replaceState({}, "", url);
      syncDateSelection();
      renderCopy();
      renderLanguages();
      renderInviteLinks();
      renderDates();
      renderCards();
    });

    dateSelect.addEventListener("change", function (event) {
      state.date = event.target.value;
      renderDates();
      renderCards();
    });

    renderCopy();
    renderLanguages();
    renderInviteLinks();
    renderExchanges();
    renderDates();
    renderCards();
  }

  function buildDetailPage() {
    const app = document.getElementById("detail-app");
    if (!app) return;

    const params = new URLSearchParams(window.location.search);
    const lang = LANGS.includes(params.get("lang")) ? params.get("lang") : "en";
    const id = params.get("id");
    const copy = getCopy(lang);
    const candidates = data.records.filter((item) => item.id === id);
    const record = candidates.find((item) => item.language_code === lang);

    if (!record) {
      app.innerHTML = `<div class="detail-shell"><div class="empty-state">${copy.detailMissing}</div></div>`;
      return;
    }

    app.innerHTML = `
      <div class="detail-shell fade-in">
        <div class="detail-topbar">
          <a class="back-link" href="./index.html?lang=${encodeURIComponent(lang)}">${copy.detailBack}</a>
          <select id="detail-language-select" class="date-select detail-language-select" aria-label="Language"></select>
        </div>
        <article class="detail-card">
          <header class="detail-head">
            <div class="detail-meta">
              <span class="tag">${exchangeLabel(record.exchange)}</span>
              <span class="tag is-language">${LANGUAGE_NATIVE_NAMES[record.language_code] || record.language}</span>
              <span class="tag is-date">${record.date}</span>
            </div>
            <h1>${record.title}</h1>
            <div class="invite-banner">
              <a class="action-link action-link-primary" href="${REFERRALS[record.exchange]}" target="_blank" rel="noreferrer">${copy.detailReferralAction}</a>
              <a class="action-link action-link-secondary" href="${record.detail_url}" target="_blank" rel="noreferrer">${copy.detailOriginal}</a>
            </div>
          </header>
          <section class="detail-body">${record.body_html}</section>
        </article>
      </div>
    `;

    const detailLanguageSelect = document.getElementById("detail-language-select");
    LANGS.forEach((value) => {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = LOCALE_LABELS[value];
      option.selected = value === lang;
      detailLanguageSelect.appendChild(option);
    });
    detailLanguageSelect.addEventListener("change", function (event) {
      const url = new URL(window.location.href);
      url.searchParams.set("lang", event.target.value);
      window.location.href = url.toString();
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    buildIndexPage();
    buildDetailPage();
  });
})();
