/*
 * Cmd+K search filter chips. Adds one chip per docs section above the results and hides
 * results from other sections with a data attribute (CSS does the hiding; Mintlify's result
 * nodes are never moved or wrapped). The section of a result comes from the build-time path
 * map in reader/sections.js, falling back to the first label of the result's breadcrumb.
 * The choice lasts for the browser session.
 */
(function () {
  var KEY = "druid-search-section";
  var SECTIONS = ["All", "Getting started", "Design", "Ingestion", "Querying", "API reference", "Configuration", "Operations", "Release info"];

  function selected() {
    try { return sessionStorage.getItem(KEY) || "All"; } catch (e) { return "All"; }
  }

  function sectionOf(a) {
    var href = (a.getAttribute("href") || "").split("#")[0].split("?")[0].replace(/\/$/, "") || "/";
    var map = (window.__DRUID_SECTIONS__ || {}).pages || {};
    if (map[href]) return map[href];
    if (href.indexOf("/api-reference/") === 0) return "API reference";
    var label = a.querySelector("[data-component-item=command-item-path-label]");
    return label ? label.textContent.trim() : "";
  }

  function apply(dialog) {
    var sel = selected();
    var results = dialog.querySelectorAll("a[data-layout-item=search-result]");
    var shown = 0;
    for (var i = 0; i < results.length; i++) {
      var hide = sel !== "All" && sectionOf(results[i]) !== sel;
      if (hide !== results[i].hasAttribute("data-druid-hidden")) {
        if (hide) results[i].setAttribute("data-druid-hidden", "");
        else results[i].removeAttribute("data-druid-hidden");
      }
      if (!hide) shown++;
    }
    var row = dialog.querySelector(".druid-search-chips");
    if (!row) return;
    var chips = row.querySelectorAll("button[data-section]");
    for (var c = 0; c < chips.length; c++) {
      var on = chips[c].getAttribute("data-section") === sel;
      if (chips[c].getAttribute("aria-pressed") !== String(on)) chips[c].setAttribute("aria-pressed", String(on));
    }
    var empty = row.querySelector(".druid-search-empty");
    var showEmpty = sel !== "All" && results.length > 0 && shown === 0;
    if (empty.hidden === showEmpty) {
      empty.hidden = !showEmpty;
      empty.querySelector("span").textContent = "No results in " + sel + ".";
    }
  }

  function build(dialog) {
    var input = dialog.querySelector("[data-layout-item=search-input]");
    if (!input) return null;
    var row = document.createElement("div");
    row.className = "druid-search-chips";
    row.setAttribute("role", "group");
    row.setAttribute("aria-label", "Filter results by section");
    SECTIONS.forEach(function (name) {
      var b = document.createElement("button");
      b.type = "button";
      b.textContent = name;
      b.setAttribute("data-section", name);
      b.setAttribute("aria-pressed", "false");
      b.addEventListener("mousedown", function (e) { e.preventDefault(); });
      b.addEventListener("click", function () {
        try { sessionStorage.setItem(KEY, name); } catch (e) {}
        apply(dialog);
        input.focus();
      });
      row.appendChild(b);
    });
    var empty = document.createElement("p");
    empty.className = "druid-search-empty";
    empty.hidden = true;
    var text = document.createElement("span");
    var all = document.createElement("button");
    all.type = "button";
    all.textContent = "Show all sections";
    all.addEventListener("mousedown", function (e) { e.preventDefault(); });
    all.addEventListener("click", function () {
      try { sessionStorage.setItem(KEY, "All"); } catch (e) {}
      apply(dialog);
      input.focus();
    });
    empty.appendChild(text);
    empty.appendChild(all);
    row.appendChild(empty);
    input.insertAdjacentElement("afterend", row);
    new MutationObserver(function () { apply(dialog); }).observe(dialog, { childList: true, subtree: true });
    keyboard(dialog, input);
    return row;
  }

  function active(dialog, input) {
    var id = input.getAttribute("aria-activedescendant");
    return id ? dialog.querySelector('[id="' + id + '"]') : null;
  }

  // Arrow keys and Enter skip results hidden by the filter.
  function keyboard(dialog, input) {
    var stepping = 0;
    input.addEventListener("keydown", function (e) {
      if (e.key !== "Enter" || selected() === "All") return;
      var current = active(dialog, input);
      if (current && current.hasAttribute("data-druid-hidden")) {
        var first = dialog.querySelector("a[data-layout-item=search-result]:not([data-druid-hidden])");
        e.preventDefault();
        e.stopImmediatePropagation();
        if (first) first.click();
      }
    }, true);
    input.addEventListener("keyup", function (e) {
      if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
      var current = active(dialog, input);
      var anyVisible = dialog.querySelector("a[data-layout-item=search-result]:not([data-druid-hidden])");
      if (current && anyVisible && current.hasAttribute("data-druid-hidden") && stepping < 40) {
        stepping++;
        input.dispatchEvent(new KeyboardEvent("keydown", { key: e.key, code: e.key, bubbles: true }));
        input.dispatchEvent(new KeyboardEvent("keyup", { key: e.key, code: e.key, bubbles: true }));
      } else {
        stepping = 0;
      }
    });
  }

  function mount() {
    var dialog = document.querySelector("[role=dialog][data-layout-item=search]");
    if (!dialog) return;
    if (!dialog.querySelector(".druid-search-chips") && !build(dialog)) return;
    apply(dialog);
  }

  (window.__druidQueue = window.__druidQueue || []).push(mount);
})();
