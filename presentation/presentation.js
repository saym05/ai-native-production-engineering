/* Deck controller: scaling, keyboard navigation, progress, planned-time clock,
   and one explanatory motion (request packet on the infrastructure slide).
   Works offline from file://. No dependencies. */
(function () {
  "use strict";
  var slides = Array.prototype.slice.call(document.querySelectorAll(".slide"));
  var counter = document.querySelector(".counter");
  var clock = document.querySelector(".clock");
  var bar = document.querySelector(".progress span");
  var secItems = document.querySelectorAll(".sections li");
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  var total = slides.reduce(function (a, s) { return a + Number(s.dataset.seconds || 0); }, 0);
  var current = -1;
  var raf = 0;

  function fmt(sec) { return Math.floor(sec / 60) + ":" + String(sec % 60).padStart(2, "0"); }

  function fit() {
    var deck = document.querySelector(".deck").getBoundingClientRect();
    var s = Math.min(deck.width / 1920, deck.height / 1080);
    document.documentElement.style.setProperty("--s", s.toFixed(4));
  }

  function go(i, fromHash) {
    i = Math.max(0, Math.min(slides.length - 1, i));
    if (i === current) return;
    if (current >= 0) slides[current].classList.remove("is-active");
    current = i;
    var s = slides[i];
    // restart CSS entrance animations: remove, force style flush, add
    void s.offsetWidth;
    s.classList.add("is-active");
    counter.textContent = (i + 1) + " / " + slides.length;
    var used = slides.slice(0, i + 1).reduce(function (a, x) { return a + Number(x.dataset.seconds || 0); }, 0);
    clock.textContent = fmt(used) + " / " + fmt(total);
    bar.style.width = ((i + 1) / slides.length * 100) + "%";
    secItems.forEach(function (li) { li.classList.toggle("on", li.dataset.section === s.dataset.section); });
    if (!fromHash) history.replaceState(null, "", "#" + s.id);
    packet(s);
  }

  function packet(s) {
    cancelAnimationFrame(raf);
    var path = s.querySelector("#req-path");
    var dot = s.querySelector(".packet");
    if (!path || !dot || reduce.matches) return;
    var len = path.getTotalLength();
    var dur = 2600, pause = 900, start = 0;
    function step(t) {
      if (!start) start = t;
      var k = ((t - start) % (dur + pause)) / dur;
      if (k <= 1) {
        var e = k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; // ease-in-out
        var p = path.getPointAtLength(e * len);
        dot.setAttribute("transform", "translate(" + p.x + "," + p.y + ")");
        dot.style.opacity = k < 0.06 ? k / 0.06 : k > 0.94 ? (1 - k) / 0.06 : 1;
      } else {
        dot.style.opacity = 0;
      }
      raf = requestAnimationFrame(step);
    }
    raf = requestAnimationFrame(step);
  }

  function fromHash() {
    var id = location.hash.slice(1);
    var idx = slides.findIndex(function (s) { return s.id === id; });
    go(idx >= 0 ? idx : 0, true);
  }

  document.addEventListener("keydown", function (ev) {
    if (ev.altKey || ev.ctrlKey || ev.metaKey) return;
    var k = ev.key;
    if (k === "ArrowRight" || k === "PageDown" || k === " " || k === "Enter") { go(current + 1); ev.preventDefault(); }
    else if (k === "ArrowLeft" || k === "PageUp" || k === "Backspace") { go(current - 1); ev.preventDefault(); }
    else if (k === "Home") { go(0); ev.preventDefault(); }
    else if (k === "End") { go(slides.length - 1); ev.preventDefault(); }
    else if (k === "f" || k === "F") {
      if (!document.fullscreenElement) document.documentElement.requestFullscreen().catch(function () {});
      else document.exitFullscreen();
    }
  });
  document.addEventListener("fullscreenchange", function () {
    document.body.classList.toggle("fs", !!document.fullscreenElement);
    fit();
  });
  document.querySelector(".prev").addEventListener("click", function () { go(current - 1); });
  document.querySelector(".next").addEventListener("click", function () { go(current + 1); });
  window.addEventListener("resize", fit);
  window.addEventListener("hashchange", fromHash);
  reduce.addEventListener("change", function () { packet(slides[current]); });

  fit();
  fromHash();
})();
