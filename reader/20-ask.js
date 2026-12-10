/*
 * "Ask the docs" prompts on the home page. Each prompt is a link to /?assistant=<question>,
 * marked with data-dx-ask="<question>". A plain click opens the assistant panel in place and
 * puts the question in its composer, ready to send; an empty data-dx-ask just opens the panel.
 * Modified clicks (new tab, etc.) and sites without the assistant follow the link as usual.
 */
(function () {
  if (window.__druidAsk) return;
  window.__druidAsk = true;

  var SHEET = '[data-layout-item="assistant-sheet"]';
  var INPUT = SHEET + ' [data-layout-item="assistant-input"]';

  function setValue(input, text) {
    var desc = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(input), "value");
    if (desc && desc.set) desc.set.call(input, text);
    else input.value = text;
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }

  // A closed panel stays in the DOM with `hidden` and `data-closed`.
  function openSheet() {
    var sheet = document.querySelector(SHEET);
    return sheet && !sheet.hasAttribute("hidden") && !sheet.hasAttribute("data-closed") ? sheet : null;
  }

  function whenInput(done, tries) {
    var input = openSheet() && document.querySelector(INPUT);
    if (input) return done(input);
    if (tries < 60) setTimeout(function () { whenInput(done, tries + 1); }, 25);
  }

  document.addEventListener("click", function (e) {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var link = e.target && e.target.closest ? e.target.closest("[data-dx-ask]") : null;
    if (!link) return;
    var entry = document.querySelector('[data-layout-item="assistant-entry"]');
    if (!entry) return;
    e.preventDefault();
    e.stopPropagation();
    var question = link.getAttribute("data-dx-ask") || "";
    if (entry.getAttribute("aria-expanded") !== "true" || !openSheet()) entry.click();
    whenInput(function (input) {
      if (question) setValue(input, question);
      input.focus();
      try { input.setSelectionRange(input.value.length, input.value.length); } catch (err) {}
    }, 0);
  }, true);
})();
