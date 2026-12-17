(() => {
  const I18N = window.YOJANA_I18N;
  let currentLang = "en";
  let lastResponse = null;
  let lastStatus = null;
  let activeTab = "meaning";

  const el = (id) => document.getElementById(id);

  function t(key) {
    return (I18N[currentLang] && I18N[currentLang][key]) || I18N.en[key] || key;
  }

  function safeHttpUrl(raw) {
    if (!raw || typeof raw !== "string") return "";
    try {
      const u = new URL(raw.trim());
      if (u.protocol === "http:" || u.protocol === "https:") {
        return u.toString();
      }
    } catch (_) {
      return "";
    }
    return "";
  }

  function cleanDisplay(text) {
    if (!text) return "";
    return String(text).replace(/\*\*(.+?)\*\*/g, "$1").replace(/__(.+?)__/g, "$1").trim();
  }

  function wordTrim(text, maxLen) {
    if (!text || text.length <= maxLen) return text;
    const cut = text.slice(0, maxLen);
    const lastSpace = cut.lastIndexOf(" ");
    return (lastSpace > maxLen * 0.6 ? cut.slice(0, lastSpace) : cut).trimEnd() + "…";
  }

  function updateStatusLabels() {
    if (!lastStatus) return;
    const countStr = Number(lastStatus.record_count || 0).toLocaleString();
    el("nav-corpus-pill").textContent = `Param 2 · ${countStr} ${t("schemesWord")}`;
    el("footer-stats").textContent = `${countStr} ${t("schemesWord")} · ${lastStatus.model} (${lastStatus.vector_backend})`;
  }

  const CATEGORY_SVGS = {
    farmer: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 22V12M12 12C12 7 7 4 3 4c0 4 3 8 9 8zm0 0c0-5 5-8 9-8 0 4-3 8-9 8z"/></svg>',
    women: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 21s-7-4.35-7-10a4 4 0 0 1 7-2.65A4 4 0 0 1 19 11c0 5.65-7 10-7 10z"/></svg>',
    student: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M22 10l-10-5-10 5 10 5 10-5z"/><path d="M6 12v5c0 1.66 2.69 3 6 3s6-1.34 6-3v-5"/></svg>',
    health: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/><path d="M12 8v6M9 11h6"/></svg>',
    vendor: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 9l2-4h14l2 4v2a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V9z"/><path d="M5 13v7h14v-7"/></svg>',
    housing: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 10.5L12 3l9 7.5V21H3V10.5z"/><path d="M9 21v-6h6v6"/></svg>',
  };

  function renderBrowseCards() {
    el("browse-heading").textContent = t("browseHeading");
    el("browse-sub").textContent = t("browseSub");
    const grid = el("browse-grid");
    grid.innerHTML = "";
    (t("browseCards") || []).forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "category-card";

      const iconWrap = document.createElement("span");
      iconWrap.className = "cat-icon-wrap";
      iconWrap.innerHTML = CATEGORY_SVGS[item.icon] || "";

      const textWrap = document.createElement("span");
      const title = document.createElement("span");
      title.className = "cat-title";
      title.textContent = item.title;
      const desc = document.createElement("span");
      desc.className = "cat-desc";
      desc.textContent = item.desc;
      textWrap.append(title, desc);

      btn.append(iconWrap, textWrap);
      btn.addEventListener("click", () => {
        el("query-input").value = item.query;
        el("search-form").requestSubmit();
      });
      grid.appendChild(btn);
    });
  }

  function applyTranslations() {
    document.documentElement.lang = currentLang;
    document.title = t("pageTitle");
    el("skip-link").textContent = t("skipLink");
    el("brand-title").textContent = t("brand");
    el("nav-cta").textContent = t("navAsk");
    el("eyebrow-text").textContent = t("eyebrow");
    el("hero-heading").textContent = t("heroHeading");
    el("subtitle").textContent = t("subtitle");
    el("trust-timeline").setAttribute("aria-label", t("trustLabel"));
    el("trust1-title").textContent = t("trust1Title");
    el("trust1-desc").textContent = t("trust1Desc");
    el("trust2-title").textContent = t("trust2Title");
    el("trust2-desc").textContent = t("trust2Desc");
    el("trust3-title").textContent = t("trust3Title");
    el("trust3-desc").textContent = t("trust3Desc");

    el("standin-banner").textContent = t("standinBanner");
    el("lang-label").textContent = t("langLabel");
    el("lang-select").setAttribute("aria-label", t("langLabel"));
    el("ask-label").textContent = t("askLabel");
    el("query-input").placeholder = t("askPlaceholder");
    el("examples-title").textContent = t("examplesTitle");
    el("filters-toggle").textContent = t("filtersToggle");
    el("state-label").textContent = t("stateLabel");
    el("age-label").textContent = t("ageLabel");
    el("filter-age").placeholder = t("agePlaceholder");
    el("gender-label").textContent = t("genderLabel");
    el("category-label").textContent = t("categoryLabel");
    el("income-label").textContent = t("incomeLabel");
    el("occupation-label").textContent = t("occupationLabel");
    el("search-btn-text").textContent = t("searchBtn");
    el("results-tablist").setAttribute("aria-label", t("tabsLabel"));
    el("tab-meaning").textContent = t("tabMeaning");
    el("tab-words").textContent = t("tabWords");
    el("footer-model").textContent = t("footerModel");

    updateStatusLabels();
    renderBrowseCards();

    const exList = el("examples-list");
    exList.innerHTML = "";
    t("examples").forEach((exText) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip-btn";
      btn.textContent = exText;
      btn.addEventListener("click", () => {
        el("query-input").value = exText;
        el("query-input").focus();
      });
      exList.appendChild(btn);
    });

    populateSelect("filter-gender", [
      ["", t("genderAny")],
      ["female", t("genderFemale")],
      ["male", t("genderMale")],
    ]);
    populateSelect("filter-category", [
      ["", t("categoryAny")],
      ["SC", "SC"],
      ["ST", "ST"],
      ["OBC", "OBC"],
      ["General", t("catGeneral")],
    ]);
    populateSelect("filter-income", [
      ["", t("incomeAny")],
      ["100000", t("income1L")],
      ["250000", t("income25L")],
      ["500000", t("income5L")],
      ["800000", t("income8L")],
    ]);
    populateSelect("filter-occupation", [
      ["", t("occupationAny")],
      ["farmer", t("occFarmer")],
      ["student", t("occStudent")],
      ["artisan", t("occArtisan")],
      ["fisher", t("occFisher")],
      ["construction_worker", t("occConstruction")],
    ]);
    const stateSel = el("filter-state");
    if (stateSel.options.length > 0) {
      stateSel.options[0].textContent = t("stateAny");
    }

    if (lastResponse) {
      renderResults(lastResponse);
    }
    renderActiveFilters();
  }

  function populateSelect(id, pairs) {
    const sel = el(id);
    const prev = sel.value;
    sel.innerHTML = "";
    pairs.forEach(([val, label]) => {
      const opt = document.createElement("option");
      opt.value = val;
      opt.textContent = label;
      sel.appendChild(opt);
    });
    sel.value = prev;
  }

  function formatSchemeSummary(item, safeUrl) {
    const lines = [
      cleanDisplay(item.name),
      `State: ${item.state || "Central"}` + (item.ministry && item.ministry !== "unknown" ? ` | Ministry: ${item.ministry}` : ""),
      `Benefit: ${cleanDisplay(item.benefit_one_liner)}`,
    ];
    if (item.eligibility_text) {
      lines.push(`Eligibility: ${cleanDisplay(item.eligibility_text)}`);
    }
    if (item.documents && item.documents.length > 0) {
      lines.push(`Documents: ${item.documents.map(cleanDisplay).join(", ")}`);
    }
    if (safeUrl) {
      lines.push(`Official link: ${safeUrl}`);
    }
    lines.push(t("outdatedNote"));
    return lines.join("\n");
  }

  async function copyTextSafe(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      try {
        await navigator.clipboard.writeText(text);
        return true;
      } catch (_) {
        // Fallback below
      }
    }
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.left = "-9999px";
    document.body.appendChild(ta);
    ta.select();
    try {
      return document.execCommand("copy");
    } finally {
      document.body.removeChild(ta);
    }
  }

  function createSchemeCard(item, isBm25 = false) {
    const card = document.createElement("article");
    card.className = "card scheme-card";

    const header = document.createElement("div");
    header.className = "scheme-header";
    const h2 = document.createElement("h2");
    h2.textContent = cleanDisplay(item.name);
    header.appendChild(h2);

    if (typeof item.score === "number") {
      const sp = document.createElement("span");
      sp.className = "score-pill";
      const lbl = isBm25 ? t("keywordScoreLabel") : t("scoreLabel");
      sp.textContent = `${lbl} ${item.score.toFixed(2)}`;
      header.appendChild(sp);
    }
    card.appendChild(header);

    const badges = document.createElement("div");
    badges.className = "badge-row";
    if (item.state && item.state !== "unknown") {
      const stateBadge = document.createElement("span");
      stateBadge.className = "badge";
      stateBadge.textContent = item.state;
      badges.appendChild(stateBadge);
    }

    if (item.ministry && item.ministry !== "unknown") {
      const minBadge = document.createElement("span");
      minBadge.className = "badge";
      minBadge.textContent = item.ministry;
      badges.appendChild(minBadge);
    }
    (item.why_matched || []).forEach((w) => {
      const wb = document.createElement("span");
      wb.className = "badge badge-why";
      wb.textContent = w;
      badges.appendChild(wb);
    });
    card.appendChild(badges);

    const benefit = document.createElement("p");
    benefit.className = "benefit-line";
    benefit.textContent = cleanDisplay(item.benefit_one_liner);
    card.appendChild(benefit);

    const bodyGrid = document.createElement("div");
    bodyGrid.className = "scheme-body-grid";

    const cleanElig = cleanDisplay(item.eligibility_text);
    if (cleanElig) {
      const eligCol = document.createElement("div");
      const elLbl = document.createElement("div");
      elLbl.className = "section-label";
      elLbl.textContent = t("eligibility");
      eligCol.appendChild(elLbl);

      const elTxt = document.createElement("p");
      elTxt.className = "elig-text";
      const shortElig = wordTrim(cleanElig, 320);
      elTxt.textContent = shortElig;
      eligCol.appendChild(elTxt);

      if (cleanElig.length > 320) {
        let expanded = false;
        const toggleBtn = document.createElement("button");
        toggleBtn.type = "button";
        toggleBtn.className = "expand-btn";
        toggleBtn.textContent = t("showMore");
        toggleBtn.addEventListener("click", () => {
          expanded = !expanded;
          elTxt.textContent = expanded ? cleanElig : shortElig;
          toggleBtn.textContent = expanded ? t("showLess") : t("showMore");
        });
        eligCol.appendChild(toggleBtn);
      }
      bodyGrid.appendChild(eligCol);
    }

    if (item.documents && item.documents.length > 0) {
      const docsCol = document.createElement("div");
      const docLbl = document.createElement("div");
      docLbl.className = "section-label";
      docLbl.textContent = t("documents");
      docsCol.appendChild(docLbl);

      const ul = document.createElement("ul");
      ul.className = "docs-list";
      item.documents.slice(0, 5).forEach((d) => {
        const li = document.createElement("li");
        li.textContent = cleanDisplay(d);
        ul.appendChild(li);
      });
      if (item.documents.length > 5) {
        const moreLi = document.createElement("li");
        moreLi.textContent = `+${item.documents.length - 5} ${t("moreDocs")}`;
        ul.appendChild(moreLi);
      }
      docsCol.appendChild(ul);
      bodyGrid.appendChild(docsCol);
    }
    if (bodyGrid.children.length > 0) {
      card.appendChild(bodyGrid);
    }

    const actions = document.createElement("div");
    actions.className = "card-actions";
    const safeUrl = safeHttpUrl(item.apply_url) || safeHttpUrl(item.official_url);

    const btnGroup = document.createElement("div");
    btnGroup.className = "action-btns-group";

    if (safeUrl) {
      const link = document.createElement("a");
      link.className = "apply-link";
      link.href = safeUrl;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = t("applyBtn");
      btnGroup.appendChild(link);
    }

    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "secondary-action-btn copy-btn";
    copyBtn.textContent = t("copyBtn");
    copyBtn.addEventListener("click", async () => {
      const ok = await copyTextSafe(formatSchemeSummary(item, safeUrl));
      if (ok) {
        copyBtn.textContent = t("copiedBtn");
        setTimeout(() => {
          copyBtn.textContent = t("copyBtn");
        }, 2000);
      }
    });
    btnGroup.appendChild(copyBtn);

    const printBtn = document.createElement("button");
    printBtn.type = "button";
    printBtn.className = "secondary-action-btn print-btn";
    printBtn.textContent = t("printBtn");
    printBtn.addEventListener("click", () => window.print());
    btnGroup.appendChild(printBtn);

    actions.appendChild(btnGroup);

    const note = document.createElement("p");
    note.className = "outdated-note";
    note.textContent = t("outdatedNote");
    actions.appendChild(note);

    card.appendChild(actions);
    return card;
  }

  function renderError(message) {
    lastResponse = null;
    el("results-section").classList.remove("hidden");
    el("status-pill").classList.add("hidden");
    const pMeaning = el("panel-meaning");
    pMeaning.innerHTML = "";
    const box = document.createElement("div");
    box.className = "card error-card";
    box.setAttribute("role", "alert");
    box.textContent = message;
    pMeaning.appendChild(box);
    el("panel-words").innerHTML = "";
    el("results-live").textContent = message;
    switchTab("meaning");
  }

  function getActiveFilterEntries() {
    const entries = [];
    const checkSelect = (id, labelKey) => {
      const sel = el(id);
      if (sel && sel.value) {
        const optText = sel.options[sel.selectedIndex] ? sel.options[sel.selectedIndex].textContent : sel.value;
        entries.push({ id, label: `${t(labelKey)}: ${optText}` });
      }
    };
    checkSelect("filter-state", "stateLabel");
    const ageVal = el("filter-age") ? el("filter-age").value.trim() : "";
    if (ageVal) {
      entries.push({ id: "filter-age", label: `${t("ageLabel")}: ${ageVal}` });
    }
    checkSelect("filter-gender", "genderLabel");
    checkSelect("filter-category", "categoryLabel");
    checkSelect("filter-income", "incomeLabel");
    checkSelect("filter-occupation", "occupationLabel");
    return entries;
  }

  function renderActiveFilters() {
    const bar = el("active-filters");
    if (!bar) return;
    const entries = getActiveFilterEntries();
    bar.innerHTML = "";
    if (entries.length === 0) {
      bar.classList.add("hidden");
      return;
    }
    bar.classList.remove("hidden");

    const lbl = document.createElement("span");
    lbl.className = "active-filters-label";
    lbl.textContent = t("activeFiltersLabel");
    bar.appendChild(lbl);

    entries.forEach((entry) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "filter-chip";
      chip.setAttribute("aria-label", `${t("removeFilterPrefix")} ${entry.label}`);
      chip.textContent = `${entry.label} ×`;
      chip.addEventListener("click", () => {
        el(entry.id).value = "";
        if (el("query-input").value.trim()) {
          el("search-form").requestSubmit();
        } else {
          renderActiveFilters();
        }
      });
      bar.appendChild(chip);
    });

    const clearBtn = document.createElement("button");
    clearBtn.type = "button";
    clearBtn.className = "clear-filters-btn";
    clearBtn.textContent = t("clearAll");
    clearBtn.addEventListener("click", () => {
      ["filter-state", "filter-age", "filter-gender", "filter-category", "filter-income", "filter-occupation"].forEach((fid) => {
        el(fid).value = "";
      });
      if (el("query-input").value.trim()) {
        el("search-form").requestSubmit();
      } else {
        renderActiveFilters();
      }
    });
    bar.appendChild(clearBtn);
  }

  function renderResults(data) {
    lastResponse = data;
    el("results-section").classList.remove("hidden");
    renderActiveFilters();

    const pill = el("status-pill");
    if (data.fallback_bm25_only) {
      pill.textContent = t("fallbackBadge");
      pill.classList.remove("hidden");
    } else if (data.cache_hit) {
      pill.textContent = t("cacheBadge");
      pill.classList.remove("hidden");
    } else {
      pill.classList.add("hidden");
    }

    const pMeaning = el("panel-meaning");
    pMeaning.innerHTML = "";
    if (data.not_sure || !data.results || data.results.length === 0) {
      const box = document.createElement("div");
      box.className = "card not-sure-card";
      const h2 = document.createElement("h2");
      h2.textContent = t("notSureTitle");
      const p1 = document.createElement("p");
      p1.textContent = t("notSureBody");
      const p2 = document.createElement("p");
      p2.textContent = t("notSureTip");
      box.append(h2, p1, p2);
      pMeaning.appendChild(box);
      el("results-live").textContent = t("notSureAnnounce");
    } else {
      data.results.forEach((item) => pMeaning.appendChild(createSchemeCard(item, false)));
      el("results-live").textContent = t("resultsAnnounce").replace("{n}", String(data.results.length));
    }

    const pWords = el("panel-words");
    pWords.innerHTML = "";
    if (!data.bm25_results || data.bm25_results.length === 0) {
      const empty = document.createElement("div");
      empty.className = "card";
      empty.textContent = t("noBm25");
      pWords.appendChild(empty);
    } else {
      data.bm25_results.forEach((item) => pWords.appendChild(createSchemeCard(item, true)));
    }
  }

  function switchTab(tab) {
    activeTab = tab;
    const isMeaning = tab === "meaning";
    el("tab-meaning").setAttribute("aria-selected", String(isMeaning));
    el("tab-meaning").setAttribute("tabindex", isMeaning ? "0" : "-1");
    el("tab-words").setAttribute("aria-selected", String(!isMeaning));
    el("tab-words").setAttribute("tabindex", !isMeaning ? "0" : "-1");
    el("panel-meaning").classList.toggle("hidden", !isMeaning);
    el("panel-words").classList.toggle("hidden", isMeaning);
  }

  async function init() {
    el("lang-select").addEventListener("change", (e) => {
      currentLang = e.target.value;
      applyTranslations();
    });

    el("tab-meaning").addEventListener("click", () => switchTab("meaning"));
    el("tab-words").addEventListener("click", () => switchTab("words"));
    el("results-tablist").addEventListener("keydown", (e) => {
      if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
        e.preventDefault();
        const next = activeTab === "meaning" ? "words" : "meaning";
        switchTab(next);
        el(next === "meaning" ? "tab-meaning" : "tab-words").focus();
      }
    });

    // Always initialize state dropdown with default option before fetching
    populateSelect("filter-state", [["", t("stateAny")]]);

    try {
      const [stRes, statesRes] = await Promise.all([
        fetch("/api/status"),
        fetch("/api/states"),
      ]);
      if (stRes.ok) {
        lastStatus = await stRes.json();
        el("standin-banner").classList.toggle("hidden", !lastStatus.standin_active);
        updateStatusLabels();
    renderBrowseCards();
      }
      if (statesRes.ok) {
        const sd = await statesRes.json();
        const pairs = [["", t("stateAny")]].concat((sd.states || []).map((s) => [s, s]));
        populateSelect("filter-state", pairs);
      }
    } catch (_) {
      // Keep default state option and continue
    }

    applyTranslations();

    el("search-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const q = el("query-input").value.trim();
      if (!q) {
        el("query-input").value = "";
        el("query-input").focus();
        return;
      }
      const btn = el("search-btn");
      btn.disabled = true;
      el("search-btn-text").textContent = t("searching");
      try {
        const payload = {
          query: q,
          lang: currentLang,
          state: el("filter-state").value || null,
          age: el("filter-age").value ? Number(el("filter-age").value) : null,
          gender: el("filter-gender").value || null,
          category: el("filter-category").value || null,
          income: el("filter-income").value ? Number(el("filter-income").value) : null,
          occupation: el("filter-occupation").value || null,
        };
        const resp = await fetch("/api/search", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        if (!resp.ok) {
          if (resp.status === 429) {
            renderError(t("rateLimitError"));
          } else {
            renderError(t("serverError"));
          }
          return;
        }
        const data = await resp.json();
        renderResults(data);
        switchTab("meaning");
        el("results-section").scrollIntoView({ behavior: "smooth", block: "start" });
      } catch (_) {
        renderError(t("networkError"));
      } finally {
        btn.disabled = false;
        el("search-btn-text").textContent = t("searchBtn");
      }
    });
  }

  document.addEventListener("DOMContentLoaded", init);
})();
