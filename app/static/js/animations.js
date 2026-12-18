/* Animations: scroll reveal, animated counters, hero bars, navbar shadow,
   back-to-top button. No dependencies; safe if elements are absent. */
(function () {
  "use strict";
  var prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---- scroll reveal ---- */
  var revealEls = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window && revealEls.length && !prefersReduced) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("visible"); io.unobserve(e.target); }
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    revealEls.forEach(function (el) { io.observe(el); });
  } else {
    revealEls.forEach(function (el) { el.classList.add("visible"); });
  }

  /* ---- animated counters [data-count] ---- */
  var counters = document.querySelectorAll("[data-count]");
  function animateCount(el) {
    var target = parseFloat(el.getAttribute("data-count")) || 0;
    var suffix = el.getAttribute("data-suffix") || "";
    if (prefersReduced) { el.textContent = target + suffix; return; }
    var start = null, dur = 1500;
    function step(ts) {
      if (!start) start = ts;
      var p = Math.min((ts - start) / dur, 1);
      var eased = 1 - Math.pow(1 - p, 3);
      el.textContent = Math.round(target * eased) + suffix;
      if (p < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }
  if ("IntersectionObserver" in window && counters.length) {
    var cio = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { animateCount(e.target); cio.unobserve(e.target); }
      });
    }, { threshold: 0.4 });
    counters.forEach(function (el) { cio.observe(el); });
  } else { counters.forEach(animateCount); }

  /* ---- hero progress bars: animate from 0 to inline width ---- */
  document.querySelectorAll(".hero-bar > span").forEach(function (span) {
    var target = span.style.width || "0%";
    span.style.width = "0%";
    requestAnimationFrame(function () {
      requestAnimationFrame(function () { span.style.width = target; });
    });
  });

  /* ---- navbar / topbar shadow on scroll ---- */
  var bar = document.querySelector(".public-nav, .topbar");
  function onScrollBar() {
    if (!bar) return;
    if (window.scrollY > 10) bar.classList.add("scrolled"); else bar.classList.remove("scrolled");
  }
  window.addEventListener("scroll", onScrollBar, { passive: true });
  onScrollBar();

  /* ---- back-to-top button ---- */
  var btn = document.getElementById("backToTop");
  if (!btn) {
    btn = document.createElement("button");
    btn.id = "backToTop";
    btn.type = "button";
    btn.setAttribute("aria-label", "Back to top");
    btn.innerHTML = '<i class="bi bi-arrow-up"></i>';
    document.body.appendChild(btn);
  }
  function onScrollBtn() {
    if (window.scrollY > 450) btn.classList.add("show"); else btn.classList.remove("show");
  }
  window.addEventListener("scroll", onScrollBtn, { passive: true });
  onScrollBtn();
  btn.addEventListener("click", function () {
    window.scrollTo({ top: 0, behavior: prefersReduced ? "auto" : "smooth" });
  });

  /* ---- light / dark mode toggle (.theme-toggle buttons) ---- */
  var themeBtns = document.querySelectorAll(".theme-toggle");
  function currentTheme() {
    return document.documentElement.getAttribute("data-bs-theme") === "dark" ? "dark" : "light";
  }
  function syncThemeIcons() {
    var dark = currentTheme() === "dark";
    themeBtns.forEach(function (b) {
      var icon = b.querySelector("i");
      if (icon) icon.className = dark ? "bi bi-sun-fill" : "bi bi-moon-stars-fill";
      b.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
    });
  }
  themeBtns.forEach(function (b) {
    b.addEventListener("click", function () {
      var next = currentTheme() === "dark" ? "light" : "dark";
      if (next === "dark") document.documentElement.setAttribute("data-bs-theme", "dark");
      else document.documentElement.removeAttribute("data-bs-theme");
      try { localStorage.setItem("theme", next); } catch (e) {}
      syncThemeIcons();
    });
  });
  syncThemeIcons();

  /* ---- dashboard stat numbers: count up on page load ---- */
  document.querySelectorAll(".stat-card .value").forEach(function (el) {
    var raw = el.textContent.trim();
    var m = raw.match(/^([^\d\-]*)([\d,]*\.?\d+)(.*)$/);
    if (!m) return;
    var target = parseFloat(m[2].replace(/,/g, ""));
    if (isNaN(target)) return;
    var decimals = (m[2].split(".")[1] || "").length;
    var prefix = m[1], suffix = m[3];
    if (prefersReduced) { el.textContent = raw; return; }
    var start = null, dur = 1300;
    function step(ts) {
      if (!start) start = ts;
      var p = Math.min((ts - start) / dur, 1);
      var eased = 1 - Math.pow(1 - p, 3);
      var val = target * eased;
      el.textContent = prefix + val.toLocaleString("en-IN", { minimumFractionDigits: decimals, maximumFractionDigits: decimals }) + suffix;
      if (p < 1) requestAnimationFrame(step);
      else el.textContent = raw;
    }
    requestAnimationFrame(step);
  });

  /* ---- show / hide password toggle on every password field ---- */
  document.querySelectorAll('input[type="password"]').forEach(function (inp) {
    if (inp.dataset.pwToggle === "1") return;
    inp.dataset.pwToggle = "1";
    var wrap = document.createElement("div");
    wrap.className = "pw-field";
    inp.parentNode.insertBefore(wrap, inp);
    wrap.appendChild(inp);
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "pw-toggle";
    btn.setAttribute("aria-label", "Show password");
    btn.setAttribute("title", "Show password");
    btn.innerHTML = '<i class="bi bi-eye"></i>';
    wrap.appendChild(btn);
    btn.addEventListener("click", function () {
      var show = inp.type === "password";
      inp.type = show ? "text" : "password";
      btn.innerHTML = '<i class="bi bi-' + (show ? "eye-slash" : "eye") + '"></i>';
      var label = show ? "Hide password" : "Show password";
      btn.setAttribute("aria-label", label);
      btn.setAttribute("title", label);
      btn.classList.toggle("showing", show);
      inp.focus();
    });
  });

  /* ---- app sidebar: smooth inner scrolling (brand stays pinned, page never scrolls behind) ---- */
  document.querySelectorAll(".sidebar").forEach(function (sb) {
    var nav = sb.querySelector("nav");
    if (!nav) return;
    var key = sb.closest(".offcanvas") ? "sbScroll-m" : "sbScroll-d";
    var read = 0;
    try { read = parseInt(sessionStorage.getItem(key) || "0", 10) || 0; } catch (e) {}
    if (read > 0) nav.scrollTop = read;
    var active = nav.querySelector("a.nav-link.active");
    if (active) {
      var nR = nav.getBoundingClientRect(), aR = active.getBoundingClientRect();
      if (aR.top < nR.top + 4 || aR.bottom > nR.bottom - 4) {
        nav.scrollTop += (aR.top - nR.top) - (nav.clientHeight - aR.height) / 2;
      }
    }
    var save = function () { try { sessionStorage.setItem(key, String(nav.scrollTop)); } catch (e) {} };
    var timer = null;
    nav.addEventListener("scroll", function () {
      window.clearTimeout(timer);
      timer = window.setTimeout(save, 90);
    }, { passive: true });
    window.addEventListener("pagehide", save);
    sb.addEventListener("wheel", function (e) {
      if (e.ctrlKey || e.deltaY === 0) return;
      var max = nav.scrollHeight - nav.clientHeight;
      if (max > 0) nav.scrollTop = Math.max(0, Math.min(max, nav.scrollTop + e.deltaY));
      e.preventDefault();
    }, { passive: false });
  });

  /* ---- gentle 3D tilt on hoverable cards (mouse only) ---- */
  if (!prefersReduced && window.matchMedia("(pointer: fine)").matches) {
    document.querySelectorAll(".role-card, .showcase-card, .feature-box").forEach(function (card) {
      card.classList.add("tilt");
      card.addEventListener("mousemove", function (e) {
        var r = card.getBoundingClientRect();
        var px = (e.clientX - r.left) / r.width - 0.5;
        var py = (e.clientY - r.top) / r.height - 0.5;
        card.style.transform = "perspective(900px) rotateY(" + (px * 7) + "deg) rotateX(" + (-py * 7) + "deg) translateY(-5px)";
      });
      card.addEventListener("mouseleave", function () { card.style.transform = ""; });
    });
  }
})();
