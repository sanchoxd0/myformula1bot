(() => {
  const tg = window.Telegram?.WebApp;
  if (tg) {
    tg.ready();
    tg.expand();
  }

  const params = new URLSearchParams(window.location.search);
  const state = {
    tab: "hq",
    chatId: params.get("chat") || "",
    bootstrap: null,
    season: null,
    hasSeason: false,
    cards: [],
    market: [],
    top: [],
    admin: null,
    rdMode: "normal",
    selectedDiff: "mid",
    selectedTeamIdx: 0,
    simAnimating: false,
    liveLap: null,
    liveEvents: [],
    liveRaceMeta: null,
  };

  const $ = (id) => document.getElementById(id);

  function esc(val) {
    return String(val ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function setProgress(pct) {
    const bar = $("progressBar");
    bar.style.opacity = pct > 0 ? "1" : "0";
    bar.style.width = `${pct}%`;
    if (pct >= 100) {
      setTimeout(() => {
        bar.style.opacity = "0";
        bar.style.width = "0";
      }, 280);
    }
  }

  let toastTimer = null;
  function showToast(msg, isError = false) {
    const el = $("toast");
    el.textContent = msg;
    el.style.borderColor = isError ? "#ef4444" : "#4ea4f6";
    el.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.add("hidden"), 3000);
    if (tg?.HapticFeedback) {
      tg.HapticFeedback.notificationOccurred(isError ? "error" : "success");
    }
  }

  function openModal(title, html) {
    $("modalTitle").textContent = title;
    $("modalBody").innerHTML = html;
    $("modalOverlay").classList.remove("hidden");
  }

  function closeModal() {
    $("modalOverlay").classList.add("hidden");
  }

  async function api(path, options = {}) {
    setProgress(35);
    const headers = {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    };
    if (tg?.initData) {
      headers["X-Telegram-Init-Data"] = tg.initData;
    }
    const res = await fetch(path, { ...options, headers });
    setProgress(90);
    const data = await res.json().catch(() => ({}));
    setProgress(100);
    if (!res.ok) {
      throw new Error(data.error || data.message || `Ошибка ${res.status}`);
    }
    return data;
  }

  function updateHeader() {
    const u = state.bootstrap?.user;
    if (!u) return;
    $("headerCoins").textContent = `💰 ${u.coins}`;
    $("headerSub").textContent = state.season?.my_team
      ? `${state.season.my_team.name} · Этап ${Math.min(state.season.round + 1, state.season.total_rounds)}/${state.season.total_rounds}`
      : `${u.name} · ${u.points} очк.`;
    if (u.is_admin) {
      $("navAdmin").classList.remove("hidden");
    }
  }

  async function loadInitial() {
    try {
      state.bootstrap = await api("/api/bootstrap");
      const q = state.chatId ? `?chat=${encodeURIComponent(state.chatId)}` : "";
      const career = await api(`/api/career${q}`);
      state.hasSeason = career.has_season;
      state.season = career.season || null;
      updateHeader();
      render();
    } catch (err) {
      $("content").innerHTML = `
        <div class="card">
          <div class="card-title">⚠️ Не удалось войти</div>
          <p class="muted">${esc(err.message)}</p>
        </div>`;
    }
  }

  function renderOnboarding() {
    const diffs = state.bootstrap?.difficulties || [];
    const teams = state.bootstrap?.teams || [];
    const diffHtml = diffs
      .map(
        (d) => `
      <button class="seg-btn ${state.selectedDiff === d.code ? "active" : ""}" data-pick-diff="${d.code}">
        ${esc(d.label)}<br><small>${d.budget}м</small>
      </button>`
      )
      .join("");

    const activeDiff = diffs.find((d) => d.code === state.selectedDiff) || diffs[1];
    const teamHtml = teams
      .map((t) => {
        const avg = (t.engine * 0.3 + t.aero * 0.3 + t.chassis * 0.25 + t.rel * 0.15).toFixed(1);
        return `
      <button class="team-pick ${state.selectedTeamIdx === t.idx ? "selected" : ""}" style="--team-color:${t.color}" data-pick-team="${t.idx}">
        <div class="dept-head">
          <span class="dept-name">${esc(t.name)}</span>
          <span class="tag">${avg}</span>
        </div>
        <div class="muted">⚡ ${t.engine} · 🌬 ${t.aero} · 🛞 ${t.chassis} · 🛡 ${t.rel}</div>
      </button>`;
      })
      .join("");

    return `
      <div class="card card-hero">
        <div class="card-title">🏎 Добро пожаловать в карьеру Ф1</div>
        <p class="muted">Выберите сложность и команду. Встроенный ИИ будет управлять соперниками, симулировать гонки и давать аналитические советы.</p>
      </div>
      <div class="card">
        <div class="card-title">1. Сложность сезона</div>
        <div class="seg">${diffHtml}</div>
        <p class="muted" style="margin-top:8px">${esc(activeDiff?.description || "")}</p>
      </div>
      <div class="card">
        <div class="card-title">2. Выберите команду</div>
        <div class="team-grid">${teamHtml}</div>
      </div>
      <button class="btn btn-racing" id="btnCreateSeason">🚀 Начать сезон</button>
    `;
  }

  function renderJoinExisting() {
    const s = state.season;
    const free = s.standings_teams.filter((t) => !t.is_human);
    return `
      <div class="card card-hero">
        <div class="card-title">🏆 Идёт общий сезон (${esc(s.diff_label)})</div>
        <p class="muted">Выберите свободную команду, чтобы присоединиться к сезону этого чата:</p>
      </div>
      <div class="card">
        <div class="team-grid">
          ${free
            .map(
              (t) => `
            <button class="team-pick" style="--team-color:${t.color}" data-join-team="${t.idx}">
              <div class="dept-head">
                <span class="dept-name">${esc(t.name)}</span>
                <span class="tag">${t.rating}</span>
              </div>
              <div class="muted">⚡ ${t.engine} · 🌬 ${t.aero} · 🛞 ${t.chassis} · 🛡 ${t.rel}</div>
            </button>`
            )
            .join("")}
        </div>
      </div>
    `;
  }

  function statRow(label, value, max = 100) {
    const pct = Math.max(0, Math.min(100, (value / max) * 100));
    return `
      <div class="stat-row">
        <div class="stat-name">${esc(label)}</div>
        <div class="stat-bar"><div class="stat-fill" style="width:${pct}%"></div></div>
        <div class="stat-num">${value}</div>
      </div>`;
  }

  function renderHQ() {
    if (!state.hasSeason || !state.season) return renderOnboarding();
    if (!state.season.my_team) return renderJoinExisting();
    const s = state.season;
    const t = s.my_team;
    const advice = t.ai_advice;
    const tires = state.bootstrap.tires || {};
    const styles = state.bootstrap.styles || {};

    return `
      <div class="card card-hero" style="--team-color:${t.color}">
        <div class="card-title">
          <span>${esc(t.name)}</span>
          <span class="tag tag-gold">Рейт. ${t.car_rating}</span>
        </div>
        <div class="muted">Руководитель: ${esc(t.boss)} · Сложность: ${esc(s.diff_label)} · ${s.solo ? "Соло vs ИИ" : "Чат-сезон"}</div>
        <div class="kpi-grid">
          <div class="kpi">
            <div class="kpi-val" style="color:var(--gold)">${Number(t.money).toFixed(1)}м</div>
            <div class="kpi-lbl">Бюджет</div>
          </div>
          <div class="kpi">
            <div class="kpi-val">${t.fans}к</div>
            <div class="kpi-lbl">Фанаты</div>
          </div>
          <div class="kpi">
            <div class="kpi-val" style="color:var(--green)">${t.morale}%</div>
            <div class="kpi-lbl">Мораль</div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-title">
          <span>Характеристики болида</span>
          <span class="muted">${s.next_track ? `${esc(s.next_track.name)} (${esc(s.next_track.kind_label)})` : "Финиш"}</span>
        </div>
        ${statRow("Мотор", t.engine)}
        ${statRow("Аэродинамика", t.aero)}
        ${statRow("Шасси", t.chassis)}
        ${statRow("Надёжность", t.rel)}
        ${statRow("Пит-команда", t.pit)}
        <div class="btn-row" style="margin-top:8px">
          <span class="tag">🏭 Завод ур.${t.factory}</span>
          <span class="tag">🧠 ИИ-лаб ур.${t.sim_lab}</span>
          <span class="tag">📣 Маркет. ур.${t.marketing}</span>
          <span class="tag">👥 PR ур.${t.pr}</span>
        </div>
      </div>

      ${
        advice
          ? `
      <div class="card ai-box">
        <div class="card-title">
          <span>🤖 Главный инженер ИИ</span>
          <span class="tag">${esc(advice.weakest_area)}</span>
        </div>
        <p style="font-size:12px;margin-bottom:6px">${esc(advice.headline)}</p>
        <p class="muted" style="margin-bottom:8px">${esc(advice.strategy_tip)}</p>
        ${(advice.recommendations || [])
          .map(
            (r) => `
          <div class="list-row">
            <div class="row-main">
              <div class="row-title">${esc(r.action)}</div>
              <div class="row-sub">${esc(r.reason)}</div>
            </div>
            <button class="btn btn-sm ${r.affordable ? "" : "btn-secondary"}" data-upgrade="${r.dept}" ${r.affordable ? "" : "disabled"}>
              ${r.cost}м
            </button>
          </div>`
          )
          .join("")}
      </div>`
          : ""
      }

      <div class="card">
        <div class="card-title">🎯 Стратегия на следующий этап</div>
        <div class="muted" style="margin-bottom:6px">Комплект шин:</div>
        <div class="seg" style="margin-bottom:8px">
          ${Object.entries(tires)
            .map(
              ([k, meta]) =>
                `<button class="seg-btn ${t.tire === k ? "active" : ""}" data-tire="${k}">${esc(meta.label.split(" ")[0])}</button>`
            )
            .join("")}
        </div>
        <div class="muted" style="margin-bottom:6px">Темп пилотов:</div>
        <div class="seg">
          ${Object.entries(styles)
            .map(
              ([k, meta]) =>
                `<button class="seg-btn ${t.style === k ? "active" : ""}" data-style="${k}">${esc(meta.label)}</button>`
            )
            .join("")}
        </div>
      </div>

      ${
        s.finished
          ? `<button class="btn btn-racing" id="btnResetNewSeason">🔄 Начать новый сезон</button>`
          : `<button class="btn btn-racing" data-goto="race">🏁 Перейти к симуляции этапа</button>`
      }
    `;
  }

  function renderDepts() {
    if (!state.season?.my_team) return renderHQ();
    const t = state.season.my_team;
    const grouped = {};
    for (const d of t.departments) {
      if (!grouped[d.category_label]) grouped[d.category_label] = [];
      grouped[d.category_label].push(d);
    }

    return `
      <div class="card">
        <div class="card-title">
          <span>Бюджет команды</span>
          <span class="tag tag-gold">💰 ${Number(t.money).toFixed(1)} млн</span>
        </div>
        <div class="muted" style="margin-bottom:6px">Режим R&D для улучшений болида:</div>
        <div class="seg">
          <button class="seg-btn ${state.rdMode === "safe" ? "active" : ""}" data-rdmode="safe">Осторожно</button>
          <button class="seg-btn ${state.rdMode === "normal" ? "active" : ""}" data-rdmode="normal">Стандарт</button>
          <button class="seg-btn ${state.rdMode === "risky" ? "active" : ""}" data-rdmode="risky">Агрессивно</button>
        </div>
      </div>
      ${Object.entries(grouped)
        .map(
          ([cat, items]) => `
        <div class="card">
          <div class="card-title">${esc(cat)}</div>
          ${items
            .map(
              (d) => `
            <div class="dept-item">
              <div class="dept-head">
                <span class="dept-name">${d.icon} ${esc(d.name)}</span>
                <span class="tag ${d.pending ? "tag-gold" : ""}">${d.pending ? "В работе ⏳" : `Ур./Рейт. ${d.level}`}</span>
              </div>
              <div class="dept-desc">${esc(d.desc)}</div>
              <div class="dept-foot">
                <span class="muted">Успех: <b>${d.chance}%</b> · Цена: <b>${d.cost}м</b></span>
                <div class="btn-row" style="flex:0 0 auto">
                  <button class="btn btn-secondary btn-sm" data-research="${d.key}">🔬 ИИ</button>
                  <button class="btn btn-sm" data-upgrade="${d.key}" ${d.pending || t.money < d.cost ? "disabled" : ""}>
                    ${d.pending ? "Ждёт гонки" : "Улучшить"}
                  </button>
                </div>
              </div>
            </div>`
            )
            .join("")}
        </div>`
        )
        .join("")}
    `;
  }

  function renderRace() {
    if (!state.season?.my_team) return renderHQ();
    const s = state.season;
    const forecast = s.forecast;
    const last = s.last_race;

    const liveHtml = state.liveLap
      ? `
      <div class="card card-hero">
        <div class="race-board-lap">
          <strong>${state.liveRaceMeta?.rain ? "🌧" : "☀️"} ${esc(state.liveRaceMeta?.track || "")} · Круг ${state.liveLap.lap}/10</strong>
          ${state.liveLap.safety_car ? `<span class="tag tag-gold">SAFETY CAR</span>` : `<span class="tag tag-green">LIVE</span>`}
        </div>
        ${state.liveLap.standings
          .slice(0, 12)
          .map(
            (r) => `
          <div class="list-row ${r.is_human ? "mine" : ""}">
            <span class="pos-badge ${r.pos <= 3 && !r.out ? `pos-${r.pos}` : ""}">${r.out ? "✕" : r.pos}</span>
            <span class="color-stripe" style="background:${r.color}"></span>
            <div class="row-main">
              <div class="row-title">${esc(r.driver)}</div>
              <div class="row-sub">${esc(r.team)}</div>
            </div>
            <span class="muted">${esc(r.gap)}</span>
          </div>`
          )
          .join("")}
        ${
          state.liveEvents.length
            ? `<div class="events-log">${state.liveEvents.map((e) => `<div>${esc(e)}</div>`).join("")}</div>`
            : ""
        }
      </div>`
      : "";

    return `
      ${
        !s.finished && s.next_track
          ? `
      <div class="card card-hero">
        <div class="card-title">
          <span>Этап ${s.next_track.round}/${s.total_rounds}: ${esc(s.next_track.name)}</span>
          <span class="tag">${esc(s.next_track.kind_label)}</span>
        </div>
        <p class="muted" style="margin-bottom:10px">Встроенный ИИ проведёт квалификацию, пит-стопы, погоду, Safety Car и покруговую симуляцию гонки.</p>
        <div class="btn-row">
          <button class="btn btn-racing" id="btnSimRace" ${state.simAnimating ? "disabled" : ""}>
            ${state.simAnimating ? "Симуляция..." : s.solo ? "🏁 Запустить Гран-при" : "✅ Готов / Старт"}
          </button>
          ${!s.solo && s.owner === state.bootstrap.user.id ? `<button class="btn btn-secondary btn-sm" id="btnForceRace">Форс-старт</button>` : ""}
        </div>
      </div>`
          : `<div class="card"><div class="card-title">🏁 Сезон завершён!</div><button class="btn btn-racing" id="btnResetNewSeason">Начать новый сезон</button></div>`
      }

      ${liveHtml}

      ${
        !state.liveLap && forecast
          ? `
      <div class="card ai-box">
        <div class="card-title">🤖 Прогноз ИИ на победу</div>
        ${forecast.top
          .slice(0, 6)
          .map(
            (p, idx) => `
          <div class="list-row ${p.is_human ? "mine" : ""}">
            <span class="pos-badge">${idx + 1}</span>
            <div class="row-main">
              <div class="row-title">${esc(p.driver)}</div>
              <div class="row-sub">${esc(p.team)} · болид ${p.car}</div>
            </div>
            <span class="tag">${p.win_prob}%</span>
          </div>`
          )
          .join("")}
      </div>`
          : ""
      }

      ${
        last
          ? `
      <div class="card">
        <div class="card-title">
          <span>Итоги: ${esc(last.track)} (${last.rain ? "🌧" : "☀️"})</span>
          <button class="btn btn-secondary btn-sm" id="btnShareRace">📢 В чат</button>
        </div>
        ${last.fastest ? `<div class="muted" style="margin-bottom:6px">⚡ Быстрый круг: ${esc(last.fastest)}</div>` : ""}
        ${last.results
          .slice(0, 10)
          .map(
            (r) => `
          <div class="list-row ${r.is_human ? "mine" : ""}">
            <span class="pos-badge ${r.pos <= 3 && !r.out ? `pos-${r.pos}` : ""}">${r.out ? "💥" : r.pos}</span>
            <span class="color-stripe" style="background:${r.color}"></span>
            <div class="row-main">
              <div class="row-title">${esc(r.driver)} ${r.fastest_lap ? "⚡" : ""}</div>
              <div class="row-sub">${esc(r.team)}${r.out ? ` · ${esc(r.dnf_reason)}` : ""}</div>
            </div>
            <span class="tag ${r.points ? "tag-green" : ""}">${r.points ? `+${r.points}` : "0"}</span>
          </div>`
          )
          .join("")}
      </div>`
          : ""
      }
    `;
  }

  function renderDrivers() {
    const t = state.season?.my_team;
    const packPrice = state.bootstrap?.pack_price || 300;
    return `
      ${
        t
          ? `
      <div class="card">
        <div class="card-title">🏎 Состав ${esc(t.name)}</div>
        ${t.driver_objects
          .map(
            (d) => `
          <div class="list-row mine">
            <div class="row-main">
              <div class="row-title">${esc(d.name)}</div>
              <div class="row-sub">Очков в сезоне: ${d.points}</div>
            </div>
            <span class="tag tag-gold">Рейт. ${d.rating}</span>
          </div>`
          )
          .join("")}
      </div>
      <div class="card">
        <div class="card-title">
          <span>🔁 Рынок пилотов</span>
          <span class="muted">Бюджет ${Number(t.money).toFixed(1)}м</span>
        </div>
        ${
          state.market.length
            ? state.market
                .slice(0, 8)
                .map(
                  (c) => `
              <div class="list-row">
                <div class="row-main">
                  <div class="row-title">${esc(c.name)} <span class="tag">${c.rating}</span></div>
                  <div class="row-sub">${esc(c.from_team)}</div>
                </div>
                <button class="btn btn-sm" data-sign="${c.driver_id}" ${t.money < c.price ? "disabled" : ""}>${c.price}м</button>
              </div>`
                )
                .join("")
            : `<p class="muted">Нажмите обновить для загрузки рынка...</p>`
        }
      </div>`
          : ""
      }

      <div class="card">
        <div class="card-title">
          <span>🎴 Коллекция карт (для быстрых гонок)</span>
          <button class="btn btn-sm" id="btnOpenPack">Пак ${packPrice}🪙</button>
        </div>
        ${state.cards
          .map(
            (c) => `
          <div class="list-row ${c.active ? "mine" : ""}">
            <div class="row-main">
              <div class="row-title">${esc(c.name)} ${c.active ? "✅" : ""}</div>
              <div class="row-sub">${esc(c.rarity)} · ${esc(c.team)} · ×${c.count}</div>
            </div>
            <button class="btn btn-secondary btn-sm" data-use-card="${c.driver_id}" ${c.active ? "disabled" : ""}>
              ${c.active ? "Активен" : `${c.rating}`}
            </button>
          </div>`
          )
          .join("")}
      </div>
    `;
  }

  function renderTable() {
    const s = state.season;
    return `
      ${
        s
          ? `
      <div class="card">
        <div class="card-title">🏆 Кубок конструкторов</div>
        ${s.standings_teams
          .map(
            (t, i) => `
          <div class="list-row ${t.is_mine ? "mine" : ""}">
            <span class="pos-badge ${i < 3 ? `pos-${i + 1}` : ""}">${i + 1}</span>
            <span class="color-stripe" style="background:${t.color}"></span>
            <div class="row-main">
              <div class="row-title">${esc(t.name)}</div>
              <div class="row-sub">${t.is_human ? `👤 ${esc(t.boss)}` : "🤖 ИИ"} · болид ${t.rating}</div>
            </div>
            <span class="tag">${t.points} очк.</span>
          </div>`
          )
          .join("")}
      </div>
      <div class="card">
        <div class="card-title">🧑‍✈️ Личный зачёт (Топ-10)</div>
        ${s.standings_drivers
          .slice(0, 10)
          .map(
            (d, i) => `
          <div class="list-row">
            <span class="pos-badge ${i < 3 ? `pos-${i + 1}` : ""}">${i + 1}</span>
            <div class="row-main">
              <div class="row-title">${esc(d.name)}</div>
              <div class="row-sub">${esc(d.team)} · рейт. ${d.rating}</div>
            </div>
            <span class="tag">${d.points}</span>
          </div>`
          )
          .join("")}
      </div>`
          : ""
      }
      <div class="card">
        <div class="card-title">🌍 Глобальный топ (быстрые гонки)</div>
        ${
          state.top.length
            ? state.top
                .map(
                  (u, i) => `
              <div class="list-row">
                <span class="pos-badge ${i < 3 ? `pos-${i + 1}` : ""}">${i + 1}</span>
                <div class="row-main">
                  <div class="row-title">${esc(u.name)}</div>
                  <div class="row-sub">Побед: ${u.wins} · Гонок: ${u.races}</div>
                </div>
                <span class="tag tag-gold">${u.points} очк.</span>
              </div>`
                )
                .join("")
            : `<p class="muted">Пока пусто</p>`
        }
      </div>
    `;
  }

  function renderAdmin() {
    if (!state.bootstrap?.user?.is_admin) return `<div class="card">⛔ Нет доступа</div>`;
    if (!state.admin) return `<div class="loader-card"><div class="spinner"></div><p>Загрузка админ-панели...</p></div>`;
    const a = state.admin;
    return `
      <div class="card card-hero">
        <div class="card-title">🛠 Админ-панель</div>
        <div class="kpi-grid">
          <div class="kpi"><div class="kpi-val">${a.stats.total}</div><div class="kpi-lbl">Игроков</div></div>
          <div class="kpi"><div class="kpi-val">${a.stats.seasons}</div><div class="kpi-lbl">Сезонов</div></div>
          <div class="kpi"><div class="kpi-val">${a.stats.total_coins}</div><div class="kpi-lbl">Монет</div></div>
        </div>
        <div class="btn-row" style="margin-top:10px">
          <button class="btn btn-secondary btn-sm" id="btnAdmBackup">💾 Бэкап БД</button>
          <button class="btn btn-danger btn-sm" id="btnAdmResetCfg">♻️ Сброс настроек</button>
        </div>
      </div>

      <div class="card">
        <div class="card-title">📢 Рассылка всем игрокам</div>
        <textarea class="textarea" id="admBroadcastText" rows="2" placeholder="Текст объявления..."></textarea>
        <button class="btn" id="btnAdmBroadcast" style="margin-top:8px">Отправить рассылку</button>
      </div>

      <div class="card">
        <div class="card-title">⚙️ Настройки бота и симуляции</div>
        ${a.settings
          .map(
            (st) => `
          <div class="setting-row">
            <div>
              <div style="font-size:12px;font-weight:600">${esc(st.label)}</div>
              <div class="muted">${esc(st.key)} (${st.min}..${st.max})</div>
            </div>
            <div style="display:flex;gap:4px;align-items:center">
              <input class="input" type="number" step="${st.kind === "float" ? "0.01" : "1"}" id="cfg_${st.key}" value="${st.value}" />
              <button class="btn btn-sm" data-save-cfg="${st.key}">✓</button>
            </div>
          </div>`
          )
          .join("")}
      </div>

      <div class="card">
        <div class="card-title">🏆 Активные сезоны</div>
        ${
          a.seasons.length
            ? a.seasons
                .map(
                  (se) => `
              <div class="list-row">
                <div class="row-main">
                  <div class="row-title">chat ${se.chat} (${esc(se.mode)})</div>
                  <div class="row-sub">Этап ${se.round}/${se.total_rounds} · ${esc(se.diff)} · Игроков: ${se.players}</div>
                </div>
                <button class="btn btn-secondary btn-sm" data-adm-forcegp="${se.chat}">▶</button>
                <button class="btn btn-danger btn-sm" data-adm-delseason="${se.chat}">✕</button>
              </div>`
                )
                .join("")
            : `<p class="muted">Нет активных сезонов</p>`
        }
      </div>

      <div class="card">
        <div class="card-title">👥 Игроки</div>
        ${a.users
          .slice(0, 20)
          .map(
            (u) => `
          <div class="list-row">
            <div class="row-main">
              <div class="row-title">${esc(u.name)} ${u.banned ? "⛔" : ""}</div>
              <div class="row-sub">ID ${u.id} · ${u.coins}🪙 · ${u.points} очк.</div>
            </div>
            <button class="btn btn-secondary btn-sm" data-adm-give="${u.id}">+500</button>
            <button class="btn btn-danger btn-sm" data-adm-ban="${u.id}" data-banned="${u.banned ? 1 : 0}">
              ${u.banned ? "Разбан" : "Бан"}
            </button>
          </div>`
          )
          .join("")}
      </div>
    `;
  }

  function render() {
    updateHeader();
    document.querySelectorAll(".nav-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.tab === state.tab);
    });
    const el = $("content");
    if (state.tab === "hq") el.innerHTML = renderHQ();
    else if (state.tab === "depts") el.innerHTML = renderDepts();
    else if (state.tab === "race") el.innerHTML = renderRace();
    else if (state.tab === "drivers") el.innerHTML = renderDrivers();
    else if (state.tab === "table") el.innerHTML = renderTable();
    else if (state.tab === "admin") el.innerHTML = renderAdmin();
    bindEvents();
  }

  async function animateRaceLaps(race) {
    state.simAnimating = true;
    state.liveRaceMeta = { track: race.track, rain: race.rain };
    state.liveEvents = [];
    for (const frame of race.laps || []) {
      state.liveLap = frame;
      if (frame.events?.length) {
        state.liveEvents = [...frame.events, ...state.liveEvents].slice(0, 8);
      }
      render();
      await new Promise((r) => setTimeout(r, 650));
    }
    state.simAnimating = false;
    state.liveLap = null;
    render();
    showToast(`Финиш! Победил ${race.results?.[0]?.driver || "—"}`);
  }

  async function switchTab(tab) {
    state.tab = tab;
    render();
    try {
      if (tab === "drivers") {
        const q = state.chatId ? `?chat=${encodeURIComponent(state.chatId)}` : "";
        const [cardsRes, mktRes] = await Promise.all([
          api("/api/cards"),
          state.season?.my_team ? api(`/api/career/market${q}`) : Promise.resolve({ candidates: [] }),
        ]);
        state.cards = cardsRes.cards || [];
        state.market = mktRes.candidates || [];
        render();
      } else if (tab === "table") {
        const topRes = await api("/api/top");
        state.top = topRes.top || [];
        render();
      } else if (tab === "admin" && state.bootstrap?.user?.is_admin) {
        state.admin = await api("/api/admin/overview");
        render();
      }
    } catch (err) {
      showToast(err.message, true);
    }
  }

  function bindEvents() {
    document.querySelectorAll("[data-pick-diff]").forEach((btn) => {
      btn.onclick = () => {
        state.selectedDiff = btn.dataset.pickDiff;
        render();
      };
    });
    document.querySelectorAll("[data-pick-team]").forEach((btn) => {
      btn.onclick = () => {
        state.selectedTeamIdx = Number(btn.dataset.pickTeam);
        render();
      };
    });
    document.querySelectorAll("[data-goto]").forEach((btn) => {
      btn.onclick = () => switchTab(btn.dataset.goto);
    });
    document.querySelectorAll("[data-rdmode]").forEach((btn) => {
      btn.onclick = () => {
        state.rdMode = btn.dataset.rdmode;
        render();
      };
    });

    const createBtn = $("btnCreateSeason");
    if (createBtn) {
      createBtn.onclick = async () => {
        try {
          const res = await api("/api/career/create", {
            method: "POST",
            body: JSON.stringify({
              chat_id: state.chatId || undefined,
              diff: state.selectedDiff,
              team_idx: state.selectedTeamIdx,
              solo: !state.chatId,
            }),
          });
          state.hasSeason = true;
          state.season = res.season;
          showToast("Сезон создан! Удачи в чемпионате!");
          render();
        } catch (err) {
          showToast(err.message, true);
        }
      };
    }

    const resetNewBtn = $("btnResetNewSeason");
    if (resetNewBtn) {
      resetNewBtn.onclick = () => {
        state.hasSeason = false;
        state.season = null;
        switchTab("hq");
      };
    }

    document.querySelectorAll("[data-join-team]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          const res = await api("/api/career/join", {
            method: "POST",
            body: JSON.stringify({ chat_id: state.chatId || undefined, team_idx: Number(btn.dataset.joinTeam) }),
          });
          state.season = res.season;
          showToast(res.message);
          render();
        } catch (err) {
          showToast(err.message, true);
        }
      };
    });

    document.querySelectorAll("[data-upgrade]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          const res = await api("/api/career/upgrade", {
            method: "POST",
            body: JSON.stringify({
              chat_id: state.chatId || undefined,
              dept: btn.dataset.upgrade,
              rd_mode: state.rdMode,
            }),
          });
          state.season = res.season;
          showToast(res.message);
          render();
        } catch (err) {
          showToast(err.message, true);
        }
      };
    });

    document.querySelectorAll("[data-research]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          const res = await api("/api/career/research", {
            method: "POST",
            body: JSON.stringify({ chat_id: state.chatId || undefined, dept: btn.dataset.research }),
          });
          const r = res.research;
          openModal(
            `🔬 ИИ-анализ: ${r.name}`,
            `<p style="margin-bottom:8px"><b>Стоимость:</b> ${r.cost} млн</p>
             <p style="margin-bottom:8px"><b>Шанс успеха:</b> ${r.success_chance}%</p>
             <p style="margin-bottom:10px">${esc(r.effect)}</p>
             <div class="tag ${r.verdict === "Рекомендуется" ? "tag-green" : "tag-gold"}">${esc(r.verdict)}</div>`
          );
        } catch (err) {
          showToast(err.message, true);
        }
      };
    });

    document.querySelectorAll("[data-tire]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          const res = await api("/api/career/strategy", {
            method: "POST",
            body: JSON.stringify({ chat_id: state.chatId || undefined, tire: btn.dataset.tire }),
          });
          state.season = res.season;
          showToast("Шины обновлены");
          render();
        } catch (err) {
          showToast(err.message, true);
        }
      };
    });

    document.querySelectorAll("[data-style]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          const res = await api("/api/career/strategy", {
            method: "POST",
            body: JSON.stringify({ chat_id: state.chatId || undefined, style: btn.dataset.style }),
          });
          state.season = res.season;
          showToast("Темп обновлён");
          render();
        } catch (err) {
          showToast(err.message, true);
        }
      };
    });

    const simHandler = async (force = false) => {
      try {
        const res = await api("/api/career/simulate", {
          method: "POST",
          body: JSON.stringify({ chat_id: state.chatId || undefined, force }),
        });
        state.season = res.season;
        if (res.status === "waiting") {
          showToast(`Ждём: ${res.waiting.join(", ")}`);
          render();
          return;
        }
        if (res.race) {
          await animateRaceLaps(res.race);
        }
      } catch (err) {
        showToast(err.message, true);
      }
    };
    if ($("btnSimRace")) $("btnSimRace").onclick = () => simHandler(false);
    if ($("btnForceRace")) $("btnForceRace").onclick = () => simHandler(true);

    if ($("btnShareRace")) {
      $("btnShareRace").onclick = async () => {
        try {
          const res = await api("/api/career/share", {
            method: "POST",
            body: JSON.stringify({ chat_id: state.chatId || undefined }),
          });
          showToast(res.message);
        } catch (err) {
          showToast(err.message, true);
        }
      };
    }

    document.querySelectorAll("[data-sign]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          const res = await api("/api/career/market/sign", {
            method: "POST",
            body: JSON.stringify({ chat_id: state.chatId || undefined, driver_id: Number(btn.dataset.sign) }),
          });
          state.season = res.season;
          showToast(res.message);
          switchTab("drivers");
        } catch (err) {
          showToast(err.message, true);
        }
      };
    });

    if ($("btnOpenPack")) {
      $("btnOpenPack").onclick = async () => {
        try {
          const res = await api("/api/pack", { method: "POST" });
          state.bootstrap.user.coins = res.coins;
          const c = res.card;
          openModal(
            "🎴 Новый пилот!",
            `<div style="text-align:center;padding:8px 0">
               <div class="tag tag-gold" style="margin-bottom:8px">${esc(c.rarity)}</div>
               <div style="font-size:18px;font-weight:800">${esc(c.name)}</div>
               <div class="muted" style="margin:4px 0 8px">${esc(c.team)}</div>
               <div style="font-size:15px">Рейтинг <b>${c.rating}</b> · в коллекции ×${c.count}</div>
             </div>`
          );
          switchTab("drivers");
        } catch (err) {
          showToast(err.message, true);
        }
      };
    }

    document.querySelectorAll("[data-use-card]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          const res = await api("/api/cards/use", {
            method: "POST",
            body: JSON.stringify({ driver_id: Number(btn.dataset.useCard) }),
          });
          showToast(`Выбран: ${res.name}`);
          switchTab("drivers");
        } catch (err) {
          showToast(err.message, true);
        }
      };
    });

    // Admin actions
    document.querySelectorAll("[data-save-cfg]").forEach((btn) => {
      btn.onclick = async () => {
        const key = btn.dataset.saveCfg;
        const val = $(`cfg_${key}`).value;
        try {
          await api("/api/admin/setting", { method: "POST", body: JSON.stringify({ key, value: val }) });
          showToast(`Сохранено: ${key} = ${val}`);
        } catch (err) {
          showToast(err.message, true);
        }
      };
    });
    if ($("btnAdmBackup")) {
      $("btnAdmBackup").onclick = async () => {
        try {
          const res = await api("/api/admin/backup", { method: "POST" });
          showToast(res.message);
        } catch (err) {
          showToast(err.message, true);
        }
      };
    }
    if ($("btnAdmResetCfg")) {
      $("btnAdmResetCfg").onclick = async () => {
        try {
          await api("/api/admin/settings/reset", { method: "POST" });
          showToast("Настройки сброшены");
          switchTab("admin");
        } catch (err) {
          showToast(err.message, true);
        }
      };
    }
    if ($("btnAdmBroadcast")) {
      $("btnAdmBroadcast").onclick = async () => {
        const text = $("admBroadcastText").value.trim();
        if (!text) return showToast("Введите текст рассылки", true);
        try {
          const res = await api("/api/admin/broadcast", { method: "POST", body: JSON.stringify({ text }) });
          showToast(`Доставлено: ${res.sent}, ошибок: ${res.failed}`);
          $("admBroadcastText").value = "";
        } catch (err) {
          showToast(err.message, true);
        }
      };
    }
    document.querySelectorAll("[data-adm-give]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          await api("/api/admin/user", {
            method: "POST",
            body: JSON.stringify({ user_id: Number(btn.dataset.admGive), action: "add_coins", amount: 500 }),
          });
          showToast("+500 монет начислено");
          switchTab("admin");
        } catch (err) {
          showToast(err.message, true);
        }
      };
    });
    document.querySelectorAll("[data-adm-ban]").forEach((btn) => {
      btn.onclick = async () => {
        const isBanned = btn.dataset.banned === "1";
        try {
          await api("/api/admin/user", {
            method: "POST",
            body: JSON.stringify({ user_id: Number(btn.dataset.admBan), action: isBanned ? "unban" : "ban" }),
          });
          showToast(isBanned ? "Разблокирован" : "Заблокирован");
          switchTab("admin");
        } catch (err) {
          showToast(err.message, true);
        }
      };
    });
    document.querySelectorAll("[data-adm-forcegp]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          const res = await api("/api/admin/season", {
            method: "POST",
            body: JSON.stringify({ chat_id: Number(btn.dataset.admForcegp), action: "force_gp" }),
          });
          showToast(res.message);
          switchTab("admin");
        } catch (err) {
          showToast(err.message, true);
        }
      };
    });
    document.querySelectorAll("[data-adm-delseason]").forEach((btn) => {
      btn.onclick = async () => {
        try {
          const res = await api("/api/admin/season", {
            method: "POST",
            body: JSON.stringify({ chat_id: Number(btn.dataset.admDelseason), action: "delete" }),
          });
          showToast(res.message);
          switchTab("admin");
        } catch (err) {
          showToast(err.message, true);
        }
      };
    });
  }

  // Global controls
  document.querySelectorAll(".nav-btn").forEach((b) => {
    b.onclick = () => switchTab(b.dataset.tab);
  });
  $("btnRefresh").onclick = loadInitial;
  $("modalClose").onclick = closeModal;
  $("modalOverlay").onclick = (e) => {
    if (e.target === $("modalOverlay")) closeModal();
  };
  $("btnDaily").onclick = async () => {
    try {
      const res = await api("/api/daily", { method: "POST" });
      if (state.bootstrap?.user) state.bootstrap.user.coins = res.coins;
      updateHeader();
      showToast(res.message, !res.ok);
    } catch (err) {
      showToast(err.message, true);
    }
  };

  loadInitial();
})();
