/* Sidenotes for Distill posts.

   On wide screens, each <d-footnote> is also shown in the right margin, level with its
   marker in the text (the look of alexzhang13.github.io). Distill's hover box and the
   footnote list at the end of the post are switched off while sidenotes are showing.

   When the right margin is too narrow, Distill's default footnotes (hover box + list at
   the end) are used.

   In both cases, the stray spaces Distill renders around each footnote number are removed. */
(function () {
  var NOTE_W = 240; // preferred sidenote width, px
  var MIN_W = 150; // below this, fall back to Distill's default footnotes
  var GAP = 24; // space between the text column and the sidenote
  var EDGE = 12; // space kept free at the right edge of the window
  var STACK_GAP = 14; // vertical space between two sidenotes that would overlap

  function init() {
    var article = document.querySelector("d-article");
    if (!article) return;
    var footnotes = Array.prototype.slice.call(article.querySelectorAll("d-footnote"));
    if (!footnotes.length) return;

    var notes = footnotes.map(function (fn, i) {
      var aside = document.createElement("aside");
      aside.className = "sidenote";

      var num = document.createElement("span");
      num.className = "sidenote-num";
      num.textContent = String(i + 1);

      var body = document.createElement("span");
      body.className = "sidenote-body";
      body.innerHTML = fn.innerHTML;

      aside.appendChild(num);
      aside.appendChild(body);
      article.appendChild(aside);

      // Lets us switch off Distill's hover box for this footnote while sidenotes show.
      if (fn.shadowRoot) {
        var style = document.createElement("style");
        style.textContent = ":host([data-sidenote]) d-hover-box { display: none !important; }";
        fn.shadowRoot.appendChild(style);

        // Distill's template leaves line breaks around the marker, which render as a
        // space on each side of the footnote number. Remove them.
        [fn.shadowRoot, fn.shadowRoot.querySelector("sup")].forEach(function (parent) {
          if (!parent) return;
          Array.prototype.slice.call(parent.childNodes).forEach(function (node) {
            if (node.nodeType === Node.TEXT_NODE && !node.textContent.trim()) parent.removeChild(node);
          });
        });
      }

      fn.addEventListener("click", function () {
        if (!document.body.classList.contains("sidenotes-on")) return;
        aside.classList.add("is-active");
        setTimeout(function () {
          aside.classList.remove("is-active");
        }, 1200);
      });

      return { fn: fn, aside: aside, num: num };
    });

    // The footnote's top-level block inside the article (p, ol, div.caption, ...).
    function blockOf(fn) {
      var el = fn;
      while (el.parentElement && el.parentElement !== article) el = el.parentElement;
      return el;
    }

    function markerOf(fn) {
      return (fn.shadowRoot && fn.shadowRoot.querySelector("sup")) || fn;
    }

    function isHiddenInFold(el) {
      var cur = el;
      while (cur && cur !== article) {
        if (cur.tagName === "DETAILS" && !cur.open) return true;
        cur = cur.parentElement;
      }
      return false;
    }

    function place() {
      var rect = article.getBoundingClientRect();
      var textRight = 0;
      notes.forEach(function (n) {
        if (isHiddenInFold(n.fn)) return;
        textRight = Math.max(textRight, blockOf(n.fn).getBoundingClientRect().right);
      });

      var width = Math.min(NOTE_W, rect.right - textRight - GAP - EDGE);
      var on = width >= MIN_W;
      document.body.classList.toggle("sidenotes-on", on);
      notes.forEach(function (n) {
        if (on) n.fn.setAttribute("data-sidenote", "");
        else n.fn.removeAttribute("data-sidenote");
      });
      if (!on) return;

      // Offsets are relative to the article's padding box.
      var originTop = rect.top + article.clientTop;
      var originLeft = rect.left + article.clientLeft;
      var cursor = 0;
      notes.forEach(function (n) {
        // Footnotes inside a closed <details> stay hidden until their section is opened.
        if (isHiddenInFold(n.fn)) {
          n.aside.style.display = "none";
          return;
        }
        n.aside.style.display = "";

        // Use the number Distill gave the marker, so the two always match.
        var label = n.fn.shadowRoot && n.fn.shadowRoot.querySelector("sup span");
        if (label && label.textContent) n.num.textContent = label.textContent;

        n.aside.style.width = width + "px";
        n.aside.style.left = textRight - originLeft + GAP + "px";

        var top = Math.max(markerOf(n.fn).getBoundingClientRect().top - originTop - 2, cursor);
        // Keep the note inside the article so it never adds a scrollbar.
        top = Math.max(0, Math.min(top, article.clientHeight - n.aside.offsetHeight));
        n.aside.style.top = top + "px";
        cursor = top + n.aside.offsetHeight + STACK_GAP;
      });
    }

    var pending = false;
    function schedule() {
      if (pending) return;
      pending = true;
      requestAnimationFrame(function () {
        pending = false;
        place();
      });
    }

    place();
    window.addEventListener("load", schedule);
    window.addEventListener("resize", schedule);
    article.addEventListener("toggle", schedule, true);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(schedule);
    // Images, math and citations change the layout after load; re-place when they do.
    if (window.ResizeObserver) new ResizeObserver(schedule).observe(article);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
