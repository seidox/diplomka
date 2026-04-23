document.addEventListener("DOMContentLoaded", () => {
  if (typeof flatpickr === "undefined") return;
  const opts = {
    dateFormat: "Y-m-d",
    altInput: true,
    altFormat: "d.m.y",
    allowInput: true,
    locale: { ...flatpickr.l10ns.en, firstDayOfWeek: 1 },
    showMonths: 1,
    disableMobile: true,
  };
  flatpickr(".date-picker", opts);
});
