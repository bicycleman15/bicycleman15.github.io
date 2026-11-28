/* Citation extras for Distill posts.

   1. In each citation's hover box, links like "[PDF]" use the text color and turn the
      link color on hover (as in al-folio's distill overrides).
   2. The Copy button on a BibTeX card (.bibtex) copies the entry to the clipboard. */
(function () {
  var CITE_STYLE =
    "ul li a { color: var(--global-text-color) !important; text-decoration: none; }" +
    "ul li a:hover { color: var(--global-theme-color) !important; }";

  function styleCites() {
    Array.prototype.slice.call(document.querySelectorAll("d-cite")).forEach(function (cite) {
      if (!cite.shadowRoot) return;
      var style = document.createElement("style");
      style.textContent = CITE_STYLE;
      cite.shadowRoot.appendChild(style);
    });
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    // navigator.clipboard is unavailable on plain-http pages.
    return new Promise(function (resolve, reject) {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      var ok = document.execCommand("copy");
      document.body.removeChild(area);
      ok ? resolve() : reject();
    });
  }

  function initCopy() {
    Array.prototype.slice.call(document.querySelectorAll(".bibtex")).forEach(function (card) {
      var button = card.querySelector(".bibtex-copy");
      var pre = card.querySelector("pre");
      if (!button || !pre) return;
      var timer;
      button.addEventListener("click", function () {
        copyText(pre.textContent.replace(/^\n+|\s+$/g, "") + "\n").then(
          function () {
            button.textContent = "Copied";
            button.classList.add("ok");
            clearTimeout(timer);
            timer = setTimeout(function () {
              button.textContent = "Copy";
              button.classList.remove("ok");
            }, 1500);
          },
          function () {
            var range = document.createRange();
            range.selectNodeContents(pre);
            var sel = window.getSelection();
            sel.removeAllRanges();
            sel.addRange(range);
            button.textContent = "Press ⌘C";
          }
        );
      });
    });
  }

  function init() {
    initCopy();
    if (window.customElements && customElements.whenDefined) {
      customElements.whenDefined("d-cite").then(styleCites);
    } else {
      styleCites();
    }
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
