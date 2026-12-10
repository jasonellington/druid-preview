/*
 * Navigation bridge. Mintlify swaps pages client-side, so anything a script adds to the page
 * disappears after the first click. Features register a mount function with
 * `(window.__druidQueue = window.__druidQueue || []).push(fn)`; the bridge calls it on load, on
 * every route change (title/content mutations, popstate, and a pathname poll as a fallback) and
 * after Mintlify re-renders the page. Mount functions must be idempotent.
 * Every route change also fires a `druid:route` event on document.
 */
(function () {
  if (window.DruidReader) return;

  var mounts = [];
  var lastPath = null;
  var pending = null;

  function runAll() {
    pending = null;
    for (var i = 0; i < mounts.length; i++) {
      try {
        mounts[i](location.pathname);
      } catch (err) {
        if (window.console) console.warn("[druid-reader]", err);
      }
    }
  }

  function schedule(delay) {
    if (pending) clearTimeout(pending);
    pending = setTimeout(runAll, delay);
  }

  function checkRoute() {
    if (location.pathname !== lastPath) {
      lastPath = location.pathname;
      document.dispatchEvent(new CustomEvent("druid:route", { detail: { path: lastPath } }));
      schedule(30);
      return true;
    }
    return false;
  }

  function register(fn) {
    if (typeof fn !== "function") return;
    mounts.push(fn);
    try {
      fn(location.pathname);
    } catch (err) {
      if (window.console) console.warn("[druid-reader]", err);
    }
  }

  var queued = window.__druidQueue || [];
  window.__druidQueue = { push: register };
  window.DruidReader = { onRoute: register, refresh: runAll };
  for (var q = 0; q < queued.length; q++) register(queued[q]);

  function start() {
    lastPath = location.pathname;
    runAll();
    new MutationObserver(function () {
      if (!checkRoute()) schedule(150);
    }).observe(document.body, { childList: true, subtree: true });
    var title = document.querySelector("title");
    if (title) new MutationObserver(checkRoute).observe(title, { childList: true });
    window.addEventListener("popstate", function () { checkRoute(); });
    setInterval(checkRoute, 500);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
