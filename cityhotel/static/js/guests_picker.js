(function () {
  function clamp(n, min, max) {
    return Math.max(min, Math.min(max, n));
  }
  function guestWord(n) {
    return n === 1 ? "гость" : "гостя";
  }

  document.addEventListener("DOMContentLoaded", function () {
    const pickers = document.querySelectorAll("[data-guest-picker]");
    if (!pickers.length) return;

    pickers.forEach(function (picker) {
      const trigger = picker.querySelector("[data-guest-trigger]");
      const panel = picker.querySelector("[data-guest-panel]");
      const decBtn = picker.querySelector("[data-guest-dec]");
      const incBtn = picker.querySelector("[data-guest-inc]");
      const valueNode = picker.querySelector("[data-guest-value]");
      const triggerValue = picker.querySelector("[data-guest-trigger-value]");
      const hiddenInput = picker.querySelector('input[name="guests"]');

      if (!trigger || !panel || !decBtn || !incBtn || !valueNode || !triggerValue || !hiddenInput) return;

      let current = clamp(parseInt(hiddenInput.value || "1", 10) || 1, 1, 4);
      let closeTimer = null;

      function sync() {
        const val = String(current);
        hiddenInput.value = val;
        valueNode.textContent = val;
        triggerValue.textContent = `1 номер - ${val} ${guestWord(current)}`;
      }

      function openPanel() {
        if (closeTimer) {
          clearTimeout(closeTimer);
          closeTimer = null;
        }
        panel.hidden = false;
        requestAnimationFrame(function () {
          panel.classList.add("is-open");
        });
        trigger.setAttribute("aria-expanded", "true");
      }

      function closePanel() {
        panel.classList.remove("is-open");
        closeTimer = setTimeout(function () {
          panel.hidden = true;
        }, 200);
        trigger.setAttribute("aria-expanded", "false");
      }

      trigger.addEventListener("click", function () {
        if (panel.hidden) openPanel();
        else closePanel();
      });

      decBtn.addEventListener("click", function () {
        current = clamp(current - 1, 1, 4);
        sync();
      });

      incBtn.addEventListener("click", function () {
        current = clamp(current + 1, 1, 4);
        sync();
      });

      document.addEventListener("click", function (event) {
        if (!picker.contains(event.target)) closePanel();
      });

      sync();
    });
  });
})();
