/* Folded sections for Distill posts (build.py's `collapsed` front-matter key).

   A folded section is a <details> that starts closed, so an in-page link to anything inside
   it (from the contents, a footnote, a sidenote or the text) would land on nothing. Before
   such a link is followed, every <details> around its target is opened, the target's own
   section included. The same happens for a #... URL when the page loads. */
(function () {
  function idOf(hash) {
    try {
      return decodeURIComponent(hash.slice(1));
    } catch (e) {
      return hash.slice(1);
    }
  }

  // Opens the <details> around the element with this id. Returns the element, if there was any to open.
  function reveal(id) {
    var el = id && document.getElementById(id);
    if (!el) return null;
    var opened = false;
    for (var d = el.closest("details"); d; d = d.parentElement && d.parentElement.closest("details")) {
      if (!d.open) {
        d.open = true;
        opened = true;
      }
    }
    return opened ? el : null;
  }

  // Capture, so the sections are open before the browser scrolls to the link's target.
  // composedPath finds links inside Distill's hover boxes, which live in shadow roots.
  document.addEventListener(
    "click",
    function (e) {
      var path = e.composedPath ? e.composedPath() : [e.target];
      for (var i = 0; i < path.length; i++) {
        var href = path[i].getAttribute && path[i].tagName === "A" && path[i].getAttribute("href");
        if (href && href.charAt(0) === "#") return void reveal(idOf(href));
      }
    },
    true
  );

  window.addEventListener("hashchange", function () {
    var el = reveal(idOf(location.hash));
    if (el) el.scrollIntoView();
  });

  // On load, the browser may have scrolled before the sections were opened, and Distill and
  // KaTeX keep moving things until the load event.
  if (location.hash && reveal(idOf(location.hash))) {
    window.addEventListener("load", function () {
      var el = document.getElementById(idOf(location.hash));
      if (el) el.scrollIntoView();
    });
  }
})();
