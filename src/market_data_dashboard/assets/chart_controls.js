// Chart controls that Plotly has no settings for.
//
// Dash keeps its own copy of the chart and redraws from it, undoing any change it has not heard
// about. It hears Plotly.relayout. Changes to the data need dash_clientside.set_props.
(() => {
  const button = (target, type) => target.closest?.(`#chart .modebar-btn[data-attr='${type}']`);
  const isZoomOut = (element) => element?.dataset.val === "out";
  const full = new WeakMap(); // chart -> the [low, high] of each axis when all data is showing

  const axes = (chart) => ({ xaxis: chart._fullLayout.xaxis, yaxis: chart._fullLayout.yaxis });
  const limits = (axis) => axis.range.map((value) => axis.r2l(value));
  const span = ([low, high]) => high - low;

  // Clicking the active drag tool again returns to the default, zoom, and clears any selection.
  function cancelTool(event) {
    const tool = button(event.target, "dragmode");
    if (!tool || !tool.classList.contains("active") || tool.dataset.val === "zoom") {
      return;
    }
    event.stopPropagation(); // Otherwise Plotly selects the tool again.
    const chart = tool.closest(".js-plotly-plot");
    if (tool.dataset.val === "pan") {
      window.Plotly.relayout(chart, { dragmode: "zoom" });
    } else {
      // Without this, Plotly still thinks the selection is being edited and ignores later drags.
      chart._fullLayout._deactivateSelection?.(chart);
      const data = chart.data.map(({ selectedpoints, ...trace }) => trace);
      const layout = { ...chart.layout, dragmode: "zoom", selections: [] };
      window.dash_clientside.set_props("chart", { figure: { data, layout } });
    }
  }

  // Doubles the visible range, like Plotly, but never beyond the full view.
  function zoomOut(event) {
    const target = button(event.target, "zoom");
    const chart = target?.closest(".js-plotly-plot");
    if (!isZoomOut(target) || !full.has(chart)) {
      return;
    }
    event.stopPropagation();
    const change = {};
    for (const [name, axis] of Object.entries(axes(chart))) {
      const home = full.get(chart)[name];
      const now = limits(axis);
      const width = span(now) * 2;
      if (width >= span(home) * 0.999) {
        change[`${name}.autorange`] = true;
      } else {
        const centred = now[0] - span(now) / 2;
        const low = Math.min(Math.max(centred, home[0]), home[1] - width);
        change[`${name}.range`] = [axis.l2r(low), axis.l2r(low + width)];
      }
    }
    window.Plotly.relayout(chart, change);
  }

  // Zoom out only works when there is something to zoom out to.
  function updateZoomOut(chart) {
    const current = axes(chart);
    if (!current.xaxis?.range || !current.yaxis?.range) {
      return; // The 3D surface has its own controls.
    }
    if (current.xaxis.autorange && current.yaxis.autorange) {
      full.set(chart, { xaxis: limits(current.xaxis), yaxis: limits(current.yaxis) });
    }
    const home = full.get(chart);
    const zoomOutButton = chart.querySelector(".modebar-btn[data-attr='zoom'][data-val='out']");
    if (home && zoomOutButton) {
      zoomOutButton.disabled = !Object.entries(current).some(
        ([name, axis]) => span(limits(axis)) < span(home[name]) * 0.999,
      );
    }
  }

  // Dragging the price axis stretches or shrinks the prices around the middle, as trading apps do.
  const priceAxis = (target) =>
    target.closest?.("#chart .xy > :is(.nsdrag, .ndrag, .sdrag)")?.closest(".js-plotly-plot");

  function dragPriceAxis(event) {
    const chart = priceAxis(event.target);
    if (!chart || event.button !== 0) {
      return;
    }
    event.preventDefault();
    const axis = chart._fullLayout.yaxis;
    const start = limits(axis);
    const middle = (start[0] + start[1]) / 2;
    const widest = span(full.get(chart)?.yaxis ?? start) * 10;
    let range = null;
    let drawing = false;

    const draw = () => {
      if (drawing || !range) {
        return;
      }
      drawing = true;
      const drawn = range;
      // Not relayout: telling Dash about every frame would make the drag jerky.
      window.Plotly.update(chart, {}, { "yaxis.range": drawn }).then(() => {
        drawing = false;
        if (range !== drawn) {
          draw();
        }
      });
    };
    const move = (moved) => {
      // Dragging the full height of the axis changes the scale about seven times.
      const scale = Math.exp(((moved.clientY - event.clientY) / axis._length) * 2);
      const half = Math.min(Math.max(span(start) * scale, 1), widest) / 2;
      range = [middle - half, middle + half];
      draw();
    };
    const stop = () => {
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", stop);
      window.removeEventListener("pointercancel", stop);
      if (range) {
        window.Plotly.relayout(chart, { "yaxis.range": range });
      }
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", stop);
    window.addEventListener("pointercancel", stop);
  }

  function resetPriceAxis(event) {
    const chart = priceAxis(event.target);
    if (chart) {
      window.Plotly.relayout(chart, { "yaxis.autorange": true });
    }
  }

  // Plotly has its own drag on the axis, which moves the prices instead.
  function blockPlotlyAxisDrag(event) {
    if (priceAxis(event.target)) {
      event.stopPropagation();
    }
  }

  document.addEventListener("pointerdown", dragPriceAxis, true);
  document.addEventListener("dblclick", resetPriceAxis, true);
  document.addEventListener("mousedown", blockPlotlyAxisDrag, true);
  document.addEventListener("touchstart", blockPlotlyAxisDrag, true);
  document.addEventListener("click", cancelTool, true);
  document.addEventListener("click", zoomOut, true);

  // Dash adds the chart after this script runs, and may replace it later.
  const watched = new WeakSet();
  new MutationObserver(() => {
    const chart = document.querySelector("#chart .js-plotly-plot");
    if (chart?.on && chart._fullLayout && !watched.has(chart)) {
      watched.add(chart);
      chart.on("plotly_afterplot", () => updateZoomOut(chart));
      updateZoomOut(chart);
    }
  }).observe(document, { childList: true, subtree: true });
})();
