// Plotly's toolbar can switch between drag tools but not turn one off. This makes clicking the
// active tool again return to the default, zoom, and clears anything that was selected.
document.addEventListener(
  "click",
  (event) => {
    const button = event.target.closest("#chart .modebar-btn[data-attr='dragmode']");
    if (!button || !button.classList.contains("active") || button.dataset.val === "zoom") {
      return;
    }
    event.stopPropagation(); // Otherwise Plotly selects the tool again.
    const chart = button.closest(".js-plotly-plot");
    if (button.dataset.val === "pan") {
      window.Plotly.relayout(chart, { dragmode: "zoom" });
    } else {
      window.Plotly.update(chart, { selectedpoints: null }, { dragmode: "zoom", selections: [] });
    }
  },
  true,
);
