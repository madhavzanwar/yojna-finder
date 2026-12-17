(() => {
  const I18N = window.YOJANA_I18N;
  let currentLang = "en";
  let lastResponse = null;
  let activeTab = "meaning";

  const el = (id) => document.getElementById(id);

  function t(key) {
    return (I18N[currentLang] && I18N[currentLang][key]) || I18N.en[key] || key;
  }

  function applyTranslations() {
    document.documentElement.lang = currentLang;
    el("brand-title").textContent = t("brand");
    el("subtitle").textContent = t("subtitle");
    el("standin-banner").textContent = t("standinBanner");
    el("lang-label").textContent = t("langLabel");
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
    el("tab-meaning").textContent = t("tabMeaning");
    el("tab-words").textContent = t("tabWords");
    el("footer-model").textContent = t("footerModel");

    // Populate example chips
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

    // Populate select options preserving values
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
      ["General", "General"],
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

  function createSchemeCard(item) {
    const card = document.createElement("article");
    card.className = "card scheme-card";

    const header = document.createElement("div");
    header.className = "scheme-header";
    const h2 = document.createElement("h2");
    h2.textContent = item.name;
    header.appendChild(h2);

    if (typeof item.score === "number") {
      const sp = document.createElement("span");
      sp.className = "score-pill";
      sp.textContent = `score ${item.score.toFixed(2)}`;
      header.appendChild(sp);
    }
    card.appendChild(header);

    const badges = document.createElement("div");
    badges.className = "badge-row";
    const stateBadge = document.createElement("span");
    stateBadge.className = "badge";
    stateBadge.textContent = item.state;
    badges.appendChild(stateBadge);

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
    benefit.textContent = item.benefit_one_liner;
    card.appendChild(benefit);

    const bodyGrid = document.createElement("div");
    bodyGrid.className = "scheme-body-grid";

    if (item.eligibility_text) {
      const eligCol = document.createElement("div");
      const elLbl = document.createElement("div");
      elLbl.className = "section-label";
      elLbl.textContent = t("eligibility");
      eligCol.appendChild(elLbl);

      const elTxt = document.createElement("p");
      elTxt.className = "elig-text";
      elTxt.textContent = item.eligibility_text.slice(0, 360) + (item.eligibility_text.length > 360 ? "…" : "");
      eligCol.appendChild(elTxt);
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
        li.textContent = d;
        ul.appendChild(li);
      });
      docsCol.appendChild(ul);
      bodyGrid.appendChild(docsCol);
    }
    if (bodyGrid.children.length > 0) {
      card.appendChild(bodyGrid);
    }

    const actions = document.createElement("div");
    actions.className = "card-actions";
    const link = document.createElement("a");
    link.className = "apply-link";
    link.href = item.apply_url || item.official_url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = t("applyBtn");
    actions.appendChild(link);

    const note = document.createElement("p");
    note.className = "outdated-note";
    note.textContent = t("outdatedNote");
    actions.appendChild(note);

    card.appendChild(actions);
    return card;
  }

  function renderResults(data) {
    lastResponse = data;
    el("results-section").classList.remove("hidden");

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
    } else {
      data.results.forEach((item) => pMeaning.appendChild(createSchemeCard(item)));
    }

    const pWords = el("panel-words");
    pWords.innerHTML = "";
    if (!data.bm25_results || data.bm25_results.length === 0) {
      const empty = document.createElement("div");
      empty.className = "card";
      empty.textContent = t("noBm25");
      pWords.appendChild(empty);
    } else {
      data.bm25_results.forEach((item) => pWords.appendChild(createSchemeCard(item)));
    }
  }

  function switchTab(tab) {
    activeTab = tab;
    const isMeaning = tab === "meaning";
    el("tab-meaning").setAttribute("aria-selected", String(isMeaning));
    el("tab-words").setAttribute("aria-selected", String(!isMeaning));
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

    // Load states & status
    try {
      const [stRes, statesRes] = await Promise.all([
        fetch("/api/status"),
        fetch("/api/states"),
      ]);
      if (stRes.ok) {
        const st = await stRes.json();
        el("standin-banner").classList.toggle("hidden", !st.standin_active);
        el("footer-stats").textContent = `${st.record_count} schemes · ${st.model} (${st.vector_backend})`;
      }
      if (statesRes.ok) {
        const sd = await statesRes.json();
        const pairs = [["", t("stateAny")]].concat(sd.states.map((s) => [s, s]));
        populateSelect("filter-state", pairs);
      }
    } catch (_) {
      // Ignore initial status error
    }

    applyTranslations();

    el("search-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const q = el("query-input").value.trim();
      if (!q) return;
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
        const data = await resp.json();
        renderResults(data);
        switchTab("meaning");
      } finally {
        btn.disabled = false;
        el("search-btn-text").textContent = t("searchBtn");
      }
    });
  }

  document.addEventListener("DOMContentLoaded", init);
})();
