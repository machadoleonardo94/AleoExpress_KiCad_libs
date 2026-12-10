(() => {
  "use strict";

  const deck = document.getElementById("deck");
  const slides = Array.from(deck.querySelectorAll(".slide"));
  const prev = document.getElementById("prev");
  const next = document.getElementById("next");
  const current = document.getElementById("current");
  const total = document.getElementById("total");
  const bar = document.getElementById("progressBar");
  const hint = document.getElementById("hint");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let index = 0;
  let frame = 0;

  const pad = (n) => String(n).padStart(2, "0");
  const clamp = (n) => Math.max(0, Math.min(slides.length - 1, n));

  total.textContent = pad(slides.length);

  function setUI(i) {
    index = i;
    current.textContent = pad(i + 1);
    bar.style.width = `${(i / (slides.length - 1)) * 100}%`;
    prev.disabled = i === 0;
    next.disabled = i === slides.length - 1;

    slides.forEach((slide, j) => {
      const active = j === i;
      slide.inert = !active;
      if (active) {
        slide.removeAttribute("aria-hidden");
      } else {
        slide.setAttribute("aria-hidden", "true");
      }
    });

    try {
      history.replaceState(null, "", `#slide-${i + 1}`);
    } catch (error) {
      /* file:// in some browsers blocks replaceState; navigation still works */
    }
  }

  function go(i, options = {}) {
    const target = clamp(i);
    const smooth = options.smooth !== false && !reduceMotion;
    setUI(target);
    const left = target * deck.clientWidth;
    if (smooth) {
      deck.scrollTo({ left, behavior: "smooth" });
    } else {
      deck.scrollLeft = left;
    }
    hint.classList.add("is-hidden");
  }

  function syncFromScroll() {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      if (!deck.clientWidth) return;
      const i = clamp(Math.round(deck.scrollLeft / deck.clientWidth));
      if (i !== index) {
        setUI(i);
        hint.classList.add("is-hidden");
      }
    });
  }

  prev.addEventListener("click", () => go(index - 1));
  next.addEventListener("click", () => go(index + 1));
  deck.addEventListener("scroll", syncFromScroll, { passive: true });

  document.addEventListener("keydown", (event) => {
    if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) return;
    const target = event.target instanceof Element ? event.target : null;
    if (target && target.closest("input, textarea, select, [contenteditable='true']")) return;

    switch (event.key) {
      case "ArrowRight":
      case "ArrowDown":
      case "PageDown":
        event.preventDefault();
        go(index + 1);
        break;
      case "ArrowLeft":
      case "ArrowUp":
      case "PageUp":
        event.preventDefault();
        go(index - 1);
        break;
      case "Home":
        event.preventDefault();
        go(0);
        break;
      case "End":
        event.preventDefault();
        go(slides.length - 1);
        break;
      default:
        break;
    }
  });

  window.addEventListener("hashchange", () => {
    const match = location.hash.match(/slide-(\d+)/);
    if (!match) return;
    const target = clamp(Number(match[1]) - 1);
    if (target !== index) go(target, { smooth: false });
  });

  let resizeFrame = 0;
  window.addEventListener("resize", () => {
    if (resizeFrame) return;
    resizeFrame = requestAnimationFrame(() => {
      resizeFrame = 0;
      deck.scrollLeft = index * deck.clientWidth;
    });
  });

  const initialParam = new URLSearchParams(location.search).get("slide");
  const initialMatch = location.hash.match(/slide-(\d+)/);
  const initial = initialParam
    ? clamp(Number(initialParam) - 1)
    : initialMatch
      ? clamp(Number(initialMatch[1]) - 1)
      : 0;

  setUI(initial);
  deck.scrollLeft = initial * deck.clientWidth;

  requestAnimationFrame(() => {
    deck.scrollLeft = initial * deck.clientWidth;
  });
})();
