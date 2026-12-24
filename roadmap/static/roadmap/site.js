(() => {
  const STORAGE_KEY = "datlas-progress-v2";

  const readProgress = () => {
    try {
      const value = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
      return new Set(Array.isArray(value) ? value : []);
    } catch {
      return new Set();
    }
  };

  let progress = readProgress();

  const saveProgress = () => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify([...progress]));
    } catch {
      // Progress remains available for this page when storage is unavailable.
    }
  };

  const updateRoadmapSummary = () => {
    const cards = [...document.querySelectorAll("[data-phase-card]")];
    if (!cards.length) return;
    const complete = cards.filter((card) => progress.has(card.dataset.chapterId)).length;
    const text = document.querySelector("[data-roadmap-progress]");
    const bar = document.querySelector("[data-roadmap-progress-bar]");
    if (text) text.textContent = `${complete} of ${cards.length} chapters`;
    if (bar) bar.style.width = `${(complete / cards.length) * 100}%`;
  };

  const updateChapterSummary = () => {
    const panel = document.querySelector("[data-chapter-progress]");
    if (!panel) return;
    const topics = [...document.querySelectorAll("[data-topic-id]")];
    const complete = topics.filter((topic) => progress.has(topic.dataset.topicId)).length;
    const total = topics.length;
    const chapterComplete = total > 0 && complete === total;
    const chapterId = panel.dataset.chapterId;
    const progressChanged = progress.has(chapterId) !== chapterComplete;
    chapterComplete ? progress.add(chapterId) : progress.delete(chapterId);
    if (progressChanged) saveProgress();
    const text = panel.querySelector("[data-chapter-progress-text]");
    const bar = panel.querySelector("[data-chapter-progress-bar]");
    const state = panel.querySelector("[data-chapter-state]");
    if (text) text.textContent = `${complete} of ${total} topics done`;
    if (bar) bar.style.width = `${total ? (complete / total) * 100 : 0}%`;
    if (state) {
      state.classList.toggle("is-complete", chapterComplete);
      state.innerHTML = chapterComplete ? "<span>✓</span>Chapter completed" : "<span>○</span>In progress";
    }
  };

  const renderProgress = () => {
    document.querySelectorAll("[data-phase-card]").forEach((card) => {
      const complete = progress.has(card.dataset.chapterId);
      card.classList.toggle("is-complete", complete);
      const status = card.querySelector("[data-phase-status]");
      if (status) status.innerHTML = complete ? "<span>✓</span>Completed" : "<span>○</span>Watch lessons";
    });
    document.querySelectorAll("[data-topic-id]").forEach((status) => {
      const complete = progress.has(status.dataset.topicId);
      status.classList.toggle("is-complete", complete);
      status.setAttribute("aria-pressed", String(complete));
      const title = status.closest(".topic-row")?.querySelector("h2")?.firstChild?.textContent?.trim() || "topic";
      status.setAttribute("aria-label", complete ? `${title}: done. Mark as not done` : `Mark ${title} as done`);
      const row = status.closest(".topic-row");
      if (row) row.classList.toggle("is-complete", complete);
      const watch = row?.querySelector("[data-watch-topic]");
      if (watch) {
        watch.classList.toggle("is-watched", complete);
        const label = watch.querySelector("[data-watch-label]");
        if (label) label.textContent = complete ? "WATCHED" : "WATCH LESSON";
      }
    });
    updateChapterSummary();
    updateRoadmapSummary();
  };

  document.addEventListener("click", (event) => {
    const watch = event.target.closest("a[data-watch-topic]");
    const toggle = event.target.closest("button[data-topic-id]");
    if (watch) {
      progress.add(watch.dataset.watchTopic);
    } else if (toggle) {
      const id = toggle.dataset.topicId;
      progress.has(id) ? progress.delete(id) : progress.add(id);
    } else {
      return;
    }
    saveProgress();
    renderProgress();
    document.dispatchEvent(new CustomEvent("datlas:progress"));
  });

  // "/" jumps to search from anywhere except a text field.
  document.addEventListener("keydown", (event) => {
    if (event.key !== "/" || event.metaKey || event.ctrlKey || event.altKey) return;
    const target = event.target;
    if (target.closest?.("input, textarea, select, [contenteditable='true']")) return;
    const field = document.querySelector("[data-search-query]")
      || [...document.querySelectorAll("[data-header-search]")].find((input) => input.offsetParent !== null);
    if (!field) return;
    event.preventDefault();
    field.focus();
    field.select();
  });

  // Typeset $…$ and $$…$$ on guide pages.
  document.querySelectorAll("[data-math]").forEach((element) => {
    if (typeof window.renderMathInElement !== "function") return;
    window.renderMathInElement(element, {
      delimiters: [
        { left: "$$", right: "$$", display: true },
        { left: "$", right: "$", display: false },
      ],
      throwOnError: false,
    });
  });

  // Highlight the guide section being read.
  const sectionLinks = [...document.querySelectorAll(".guide-aside nav a[href^='#']")];
  if (sectionLinks.length && "IntersectionObserver" in window) {
    const byId = new Map(sectionLinks.map((link) => [decodeURIComponent(link.hash.slice(1)), link]));
    const observer = new IntersectionObserver((entries) => {
      entries.filter((entry) => entry.isIntersecting).forEach((entry) => {
        sectionLinks.forEach((link) => link.classList.remove("is-current"));
        byId.get(entry.target.id)?.classList.add("is-current");
      });
    }, { rootMargin: "-90px 0px -70% 0px" });
    byId.forEach((_, id) => {
      const heading = document.getElementById(id);
      if (heading) observer.observe(heading);
    });
  }

  const roadmapSearch = document.querySelector("[data-roadmap-search]");
  const roadmapFilters = [...document.querySelectorAll("[data-roadmap-filter]")];
  const phaseCards = [...document.querySelectorAll("[data-phase-card]")];
  let activeFilter = "all";

  const filterRoadmap = () => {
    if (!phaseCards.length) return;
    const terms = (roadmapSearch?.value || "").toLocaleLowerCase().split(/\s+/).filter(Boolean);
    let visibleCount = 0;
    phaseCards.forEach((card) => {
      const complete = progress.has(card.dataset.chapterId);
      const haystack = card.dataset.search.toLocaleLowerCase();
      const matchesText = terms.every((term) => haystack.includes(term));
      const matchesStatus = activeFilter === "all" || (activeFilter === "complete" ? complete : !complete);
      card.hidden = !(matchesText && matchesStatus);
      if (!card.hidden) visibleCount += 1;
    });
    document.querySelectorAll(".stage").forEach((stage) => {
      stage.hidden = !stage.querySelector("[data-phase-card]:not([hidden])");
    });
    const empty = document.querySelector("[data-roadmap-empty]");
    if (empty) empty.hidden = visibleCount !== 0;
  };

  roadmapSearch?.addEventListener("input", filterRoadmap);
  roadmapFilters.forEach((button) => button.addEventListener("click", () => {
    activeFilter = button.dataset.roadmapFilter;
    roadmapFilters.forEach((item) => {
      const active = item === button;
      item.classList.toggle("is-active", active);
      item.setAttribute("aria-pressed", String(active));
    });
    filterRoadmap();
  }));
  document.addEventListener("datlas:progress", filterRoadmap);

  document.querySelector("[data-progress-reset]")?.addEventListener("click", () => {
    if (progress.size && !window.confirm("Reset all saved Datlas progress on this device?")) return;
    progress = new Set();
    saveProgress();
    renderProgress();
    filterRoadmap();
  });

  const projectSearch = document.querySelector("[data-project-search]");
  const projectCards = [...document.querySelectorAll("[data-project-card]")];
  const filterProjects = () => {
    const terms = (projectSearch?.value || "").toLocaleLowerCase().split(/\s+/).filter(Boolean);
    let visibleCount = 0;
    projectCards.forEach((card) => {
      const haystack = card.dataset.search.toLocaleLowerCase();
      card.hidden = !terms.every((term) => haystack.includes(term));
      if (!card.hidden) visibleCount += 1;
    });
    const count = document.querySelector("[data-project-count]");
    const empty = document.querySelector("[data-project-empty]");
    if (count) count.textContent = String(visibleCount);
    if (empty) empty.hidden = visibleCount !== 0;
  };
  projectSearch?.addEventListener("input", filterProjects);

  const searchForm = document.querySelector("[data-search-form]");
  const searchInput = document.querySelector("[data-search-query]");
  const searchResults = document.querySelector("[data-search-results]");
  const searchCount = document.querySelector("[data-search-count]");
  const searchCatalogElement = document.querySelector("#datlas-search-catalog");

  if (searchForm && searchInput && searchResults && searchCount && searchCatalogElement) {
    let searchCatalog = [];
    try {
      searchCatalog = JSON.parse(searchCatalogElement.textContent);
    } catch {
      searchCatalog = [];
    }

    const homeUrl = document.querySelector(".brand")?.href || `${window.location.origin}/`;
    const resultUrl = (item) => item.external
      ? item.url
      : new URL(item.url.replace(/^\/+/, ""), homeUrl).toString();

    const renderSearch = (value, updateAddress = false) => {
      const query = value.trim();
      const terms = query.toLocaleLowerCase().split(/\s+/).filter(Boolean);
      const kindRank = { Chapter: 0, Guide: 1, Project: 2 };
      const rank = (item) => {
        const title = item.title.toLocaleLowerCase();
        return (terms.every((term) => title.includes(term)) ? 0 : 10) + (kindRank[item.kind] ?? 3);
      };
      const matches = terms.length
        ? searchCatalog
          .filter((item) => {
            const haystack = item.search.toLocaleLowerCase();
            return terms.every((term) => haystack.includes(term));
          })
          .sort((a, b) => rank(a) - rank(b))
          .slice(0, 60)
        : [];

      searchResults.replaceChildren();
      searchCount.hidden = !query;
      searchCount.textContent = query ? `${matches.length} results for “${query}”` : "";

      if (query && !matches.length) {
        const empty = document.createElement("div");
        empty.className = "empty";
        empty.textContent = "No match yet. Try a shorter or broader term.";
        searchResults.append(empty);
      }

      matches.forEach((item) => {
        const link = document.createElement("a");
        link.href = resultUrl(item);
        if (item.external) {
          link.target = "_blank";
          link.rel = "noreferrer";
        }
        const kind = document.createElement("span");
        kind.textContent = item.kind;
        const title = document.createElement("strong");
        title.textContent = item.title;
        const arrow = document.createElement("b");
        arrow.textContent = item.external ? "↗" : "→";
        link.append(kind, title, arrow);
        searchResults.append(link);
      });

      if (updateAddress) {
        const url = new URL(window.location.href);
        query ? url.searchParams.set("q", query) : url.searchParams.delete("q");
        window.history.replaceState({}, "", url);
      }
    };

    const initialQuery = new URLSearchParams(window.location.search).get("q") || searchInput.value;
    searchInput.value = initialQuery;
    renderSearch(initialQuery);
    searchForm.addEventListener("submit", (event) => {
      event.preventDefault();
      renderSearch(searchInput.value, true);
    });
    searchInput.addEventListener("input", () => renderSearch(searchInput.value, true));
  }

  renderProgress();
  filterRoadmap();
  filterProjects();
})();
