(() => {
  "use strict";
  const colors = ["#111111", "#a67c52", "#6f675d", "#d0ab7a", "#8d8377", "#c9c0b3", "#4d6656", "#647b8c", "#8c6070", "#967c43"];
  const popularityColors = ["#3f7685", "#bb6f5a", "#6f8651", "#917299", "#c59b42", "#536b9a", "#9b627e", "#508576", "#aa854f", "#737c8a"];
  const ink = "#111111", accent = "#a67c52", muted = "#676158", line = "#d6cdc0";
  const body = "Avenir Next, Helvetica Neue, Segoe UI, sans-serif";
  const display = "Baskerville, Iowan Old Style, Palatino Linotype, Times New Roman, serif";
  const diverging = [[0, "#526b80"], [0.5, "#fbf8f2"], [1, accent]];
  const labels = {danceability: "Danceability", spectral_flux_mean: "Spectral Flux", spectral_centroid_mean: "Spectral Centroid",
    loudness_ebu128_loudness_range: "Loudness Range", tempo_bpm: "Tempo", dissonance_mean: "Dissonance",
    spectral_rolloff_mean: "Spectral Rolloff Mean", combined_rank: "Rank", model_id: "Model ID",
    n_songs: "Songs", stdev: "Standard Deviation", counts: "Cluster Counts", next_best_ks: "Next K Choices",
    rank_sum: "Rank Sum", silhouette_rank: "Silhouette Rank", davies_bouldin_rank: "DB Rank", k: "K", within_cluster_SSE: "Within-cluster SSE", covariance_eigenvalue_ratio: "Covariance Eigenvalue Ratio",
    p95_distance: "95th Percentile Distance", song_id: "Song ID", davies_bouldin: "Davies–Bouldin"};
  const label = (key) => labels[key] || key.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
  const number = (value) => value == null ? "—" : Number(value).toLocaleString(undefined, {maximumFractionDigits: 4});
  const twoDecimals = (value) => value == null ? "—" : Number(value).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2});
  const config = {responsive: true, displaylogo: false, scrollZoom: false};
  const $ = (root, selector) => root.querySelector(selector);
  const select = (state, key) => $(state.root, `[data-control="${key}"]`);
  const run = (state) => state.report.runs.all;

  async function fetchJson(path) {
    const response = await fetch(path, {cache: "no-store"});
    if (!response.ok) throw new Error("The clustering results could not be loaded.");
    return response.json();
  }

  function axis(title = "") {
    return {title: {text: title, font: {family: body, size: 14, color: muted}},
      tickfont: {family: body, size: 14, color: muted}, gridcolor: line,
      zerolinecolor: line, linecolor: line, automargin: true};
  }

  function layout(title) {
    return {title: {text: title, x: 0, xanchor: "left", font: {family: display, size: 16, color: ink}},
      paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
      font: {family: body, size: 14, color: ink}, colorway: colors,
      margin: {l: 55, r: 20, t: 55, b: 65},
      legend: {orientation: "h", x: 0, y: -0.18, font: {size: 14}},
      hoverlabel: {bgcolor: ink, bordercolor: ink, font: {family: body, color: "#ffffff", size: 14}},
      xaxis: axis(), yaxis: axis()};
  }

  function draw(state, name, traces, options) {
    const host = $(state.root, `[data-chart="${name}"]`);
    const promise = Plotly.react(host, traces, options, config);
    state.pending.push(Promise.resolve(promise));
  }

  function renderTable(host, rows, {sortableColumns = [], sort, onSort, formatNumber = number} = {}) {
    host.replaceChildren();
    if (!rows.length) {
      const row = document.createElement("tr"), cell = document.createElement("td");
      cell.textContent = "No rows"; row.append(cell); host.append(row); return;
    }
    const columns = Object.keys(rows[0]);
    const head = document.createElement("thead"), header = document.createElement("tr");
    for (const column of columns) {
      const cell = document.createElement("th"); cell.scope = "col";
      if (sortableColumns.includes(column)) {
        const direction = sort.column === column ? sort.direction : "none";
        const nextDirection = direction === "ascending" ? "descending" : "ascending";
        cell.setAttribute("aria-sort", direction);
        const button = document.createElement("button");
        button.type = "button"; button.className = "model-column-sort"; button.dataset.sortColumn = column;
        button.textContent = `${label(column)} ${direction === "ascending" ? "↑" : direction === "descending" ? "↓" : "↕"}`;
        button.setAttribute("aria-label", `Sort ${label(column)} ${nextDirection}`);
        button.addEventListener("click", () => onSort(column, nextDirection));
        cell.append(button);
      } else cell.textContent = label(column);
      header.append(cell);
    }
    head.append(header); host.append(head);
    const content = document.createElement("tbody");
    for (const record of rows) {
      const row = document.createElement("tr");
      for (const column of columns) {
        const cell = document.createElement("td"), value = record[column];
        if (column === "next_best_ks") {
          const details = document.createElement("details"), summary = document.createElement("summary");
          summary.textContent = value.map((choice) => `K=${choice.k}`).join(", "); details.append(summary);
          for (const choice of value) {
            const text = document.createElement("p");
            text.textContent = `K=${choice.k} · Silhouette ${formatNumber(choice.silhouette)} · DB ${formatNumber(choice.davies_bouldin)} · Counts: ${choice.counts.join(", ")}`;
            details.append(text);
          }
          cell.append(details); row.append(cell); continue;
        }
        cell.textContent = value == null ? "—" : column === "proportion" ? `${formatNumber(value * 100)}%` :
          column === "feature" || column === "feature_1" || column === "feature_2" ? label(value) :
          typeof value === "number" ? formatNumber(value) : Array.isArray(value) ? value.map((item) => typeof item === "string" ? label(item) : item).join(", ") :
          typeof value === "boolean" ? (value ? "Yes" : "No") : String(value);
        row.append(cell);
      }
      content.append(row);
    }
    host.append(content);
  }

  function csvDownload(rows, filename) {
    if (!rows.length) return;
    const columns = Object.keys(rows[0]);
    const quote = (value) => '"' + String(value == null ? "" : Array.isArray(value) ? (value.some((item) => typeof item === "object") ? JSON.stringify(value) : value.join("; ")) : value).replaceAll('"', '""') + '"';
    const content = [columns.map(quote).join(","), ...rows.map((row) => columns.map((column) => quote(row[column])).join(","))].join("\r\n");
    const url = URL.createObjectURL(new Blob(["\ufeff", content], {type: "text/csv;charset=utf-8"}));
    const anchor = document.createElement("a"); anchor.href = url; anchor.download = filename; anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function tableData(state) {
    const result = run(state), points = result.points;
    const assignments = points.songs.map((song, index) => ({...song, cluster: points.cluster[index],
      ...Object.fromEntries(state.report.features.map((feature, j) => [feature, points.original[index][j]])),
      distance_to_centroid: points.distance[index], silhouette: points.silhouette[index]}));
    const nearest = new Map();
    for (const song of assignments) {
      const current = nearest.get(song.cluster);
      if (!current || song.distance_to_centroid < current.distance_to_centroid ||
          (song.distance_to_centroid === current.distance_to_centroid && song.song_id < current.song_id)) {
        nearest.set(song.cluster, song);
      }
    }
    const analysis_songs = [...nearest.values()].sort((a, b) => a.cluster - b.cluster).map((song) => ({
      cluster: song.cluster, song: song.song, artist: song.artist, album: song.album,
      ...Object.fromEntries(state.report.features.map((feature) => [feature, song[feature]])),
      distance_to_centroid: song.distance_to_centroid}));
    return {...result, assignments, analysis_songs, popularity_summary: popularitySummary(result),
      centroids: result[`centroids_${select(state, "centroid-scale").value}`],
      diagnostics: [{k: 1, inertia: result.baseline_inertia, silhouette: null, davies_bouldin: null, rank_sum: null},
        ...result.diagnostics]};
  }

  function assignmentsTable(state) {
    const query = select(state, "search").value.toLocaleLowerCase().trim();
    const rows = state.tables.assignments.filter((row) => !query || `${row.song} ${row.artist} ${row.album}`.toLocaleLowerCase().includes(query));
    const {column, direction} = state.assignmentSort;
    rows.sort((a, b) => {
      const left = a[column], right = b[column];
      if (!Number.isFinite(left)) return Number.isFinite(right) ? 1 : a.song_id - b.song_id;
      if (!Number.isFinite(right)) return -1;
      return (direction === "ascending" ? left - right : right - left) || a.song_id - b.song_id;
    });
    const pages = Math.max(1, Math.ceil(rows.length / 25)); state.page = Math.min(state.page, pages - 1);
    renderTable($(state.root, '[data-model-table="assignments"]'), rows.slice(state.page * 25, (state.page + 1) * 25), {
      sortableColumns: ["song_id", "cluster", ...state.report.features, "distance_to_centroid", "silhouette"],
      sort: state.assignmentSort,
      onSort: (column, direction) => {
        state.assignmentSort = {column, direction}; state.page = 0; assignmentsTable(state);
        $(state.root, `[data-sort-column="${column}"]`).focus({preventScroll: true});
      }
    });
    $(state.root, "[data-assignment-page]").textContent = `${number(rows.length)} songs · Page ${state.page + 1} of ${pages}`;
    $(state.root, '[data-page="previous"]').disabled = state.page === 0;
    $(state.root, '[data-page="next"]').disabled = state.page + 1 === pages;
  }

  function metrics(state) {
    const result = run(state), host = $(state.root, "[data-model-metrics]"); host.replaceChildren();
    for (const [title, value] of [["Songs", result.songs], ["K", result.k_used], ["Silhouette", result.final_metrics.silhouette], ["Davies–Bouldin", result.final_metrics.davies_bouldin]]) {
      const card = document.createElement("article"), caption = document.createElement("div"), metric = document.createElement("div");
      card.className = "stat-card"; caption.className = "metric-label"; metric.className = "metric-value";
      caption.textContent = title; metric.textContent = number(value); card.append(caption, metric); host.append(card);
    }
  }

  function distributions(state) {
    const result = run(state), feature = state.report.features[0];
    const index = state.report.features.indexOf(feature), histogram = result.distributions[feature];
    const widths = histogram.edges.slice(1).map((value, i) => value - histogram.edges[i]);
    draw(state, "histogram", [{type: "bar", x: widths.map((width, i) => histogram.edges[i] + width / 2),
      y: histogram.counts, width: widths, marker: {color: accent, line: {color: "#fbf8f2", width: 1}},
      hovertemplate: "%{x:.5g}<br>Songs: %{y}<extra></extra>"}],
      {...layout(label(feature)), bargap: 0, xaxis: axis(label(feature)), yaxis: axis("Songs")});
    draw(state, "boxplot", [{type: "box", x: result.points.original.map((row) => row[index]), orientation: "h",
      quartilemethod: "linear", boxpoints: "outliers", name: label(feature),
      marker: {color: accent, size: 5}, line: {color: accent}, fillcolor: "rgba(166,124,82,0.15)"}],
      {...layout("Boxplot"), showlegend: false, xaxis: axis(label(feature)), yaxis: {...axis(), visible: false}});
  }

  function ridgeplot(state) {
    const result = run(state), points = result.points, scale = select(state, "scale").value;
    const colored = select(state, "color").value === "clusters", feature = state.report.features[0];
    const title = label(feature) + (scale === "standardized" ? " (z-score)" : "");
    const values = points[scale].map((row) => row[0]);
    const minimum = Math.min(...values), maximum = Math.max(...values), span = maximum - minimum || 1;
    const groups = result.cluster_summary.map(({cluster}) => {
      const indices = points.cluster.flatMap((value, i) => value === cluster ? [i] : []);
      const mean = indices.reduce((sum, i) => sum + values[i], 0) / indices.length;
      const variance = indices.reduce((sum, i) => sum + (values[i] - mean) ** 2, 0) / Math.max(1, indices.length - 1);
      const bandwidth = Math.max(1.06 * Math.sqrt(variance) * indices.length ** (-.2), span / 200);
      return {cluster, indices, bandwidth};
    });
    const padding = 3 * Math.max(...groups.map((group) => group.bandwidth));
    const x = Array.from({length: 256}, (_, i) => minimum - padding + (span + 2 * padding) * i / 255);
    for (const group of groups) {
      group.density = x.map((value) => group.indices.reduce((sum, i) =>
        sum + Math.exp(-.5 * ((value - values[i]) / group.bandwidth) ** 2), 0) /
        (group.indices.length * group.bandwidth * Math.sqrt(2 * Math.PI)));
    }
    const peak = Math.max(...groups.flatMap((group) => group.density)), traces = [];
    groups.forEach(({cluster, indices, density}, row) => {
      const color = colored ? colors[(cluster - 1) % colors.length] : muted;
      const name = `Cluster ${cluster} (n=${indices.length})`, base = row + 1;
      traces.push({type: "scatter", mode: "lines", name, showlegend: false,
        x: [x[0], ...x, x[x.length - 1]], y: [base, ...density.map((value) => base + .8 * value / peak), base],
        fill: "toself", line: {color, width: 2},
        customdata: [0, ...density, 0],
        hovertemplate: `${name}<br>${title}: %{x:.5g}<br>Density: %{customdata:.5g}<extra></extra>`});
      traces.push({type: "scatter", mode: "markers", showlegend: false,
        x: indices.map((i) => values[i]), y: indices.map(() => base),
        customdata: indices.map((i) => [points.songs[i].song, points.songs[i].artist]),
        marker: {symbol: "line-ns", size: 6, opacity: .35, color},
        hovertemplate: `%{customdata[0]}<br>%{customdata[1]}<br>${title}: %{x:.5g}<br>Cluster ${cluster}<extra></extra>`});
      if (colored) traces.push({type: "scatter", mode: "markers", showlegend: false,
        x: [result[`centroids_${scale}`].find((centroid) => centroid.cluster === cluster)[feature]], y: [base],
        marker: {size: 11, symbol: "diamond", color, line: {color: ink, width: 2}},
        hovertemplate: `Centroid ${cluster}<br>${title}: %{x:.5g}<extra></extra>`});
    });
    $(state.root, '[data-chart="scatter"]').setAttribute("aria-label", `${state.report.name}: ridgeline distributions by cluster`);
    draw(state, "scatter", traces, {...layout(`${state.report.name} by Cluster · Ridgeline`),
      margin: {l: 135, r: 20, t: 55, b: 65}, xaxis: axis(title),
      yaxis: {...axis(), tickmode: "array", tickvals: groups.map((_, i) => i + 1),
        ticktext: groups.map(({cluster, indices}) => `Cluster ${cluster} (n=${indices.length})`),
        range: [.75, groups.length + 1], showgrid: false, zeroline: false},
      uirevision: `all-${scale}-ridge`});
  }

  function scatterplot(state) {
    if (state.report.features.length === 1) { ridgeplot(state); return; }
    const result = run(state), points = result.points, scale = select(state, "scale").value;
    const values = points[scale], colored = select(state, "color").value === "clusters";
    const feature = state.report.features[0], title = label(feature) + (scale === "standardized" ? " (z-score)" : "");
    const secondFeature = state.report.features[1];
    const secondTitle = label(secondFeature) + (scale === "standardized" ? " (z-score)" : "");
    const traces = [];
    for (const cluster of result.cluster_summary.map((row) => row.cluster)) {
      const indices = points.cluster.flatMap((value, index) => value === cluster ? [index] : []);
      const color = colored ? colors[(cluster - 1) % colors.length] : muted;
      traces.push({type: "scatter", mode: "markers", name: `Cluster ${cluster} (n=${indices.length})`,
        x: indices.map((i) => values[i][0]), y: indices.map((i) => values[i][1]),
        customdata: indices.map((i) => [points.songs[i].song, points.songs[i].artist]),
        marker: {size: 6, opacity: .55, color}, showlegend: false,
        hovertemplate: `%{customdata[0]}<br>%{customdata[1]}<br>${title}: %{x:.5g}<br>${secondTitle}: %{y:.5g}<br>Cluster ${cluster}<extra></extra>`});
      if (colored) traces.push({type: "scatter", mode: "markers", showlegend: false,
        x: [result[`centroids_${scale}`].find((row) => row.cluster === cluster)[feature]],
        y: [result[`centroids_${scale}`].find((row) => row.cluster === cluster)[secondFeature]],
        marker: {size: 13, symbol: "diamond", color, line: {color: ink, width: 2}},
        hovertemplate: `Centroid ${cluster}<br>${title}: %{x:.5g}<extra></extra>`});
    }
    draw(state, "scatter", traces, {...layout(`${state.report.name} by Cluster`),
      xaxis: axis(title), yaxis: axis(secondTitle), uirevision: `all-${scale}`});
  }

  function diagnostics(state) {
    const result = run(state), ks = result.diagnostics.map((row) => row.k);
    for (const metric of ["inertia", "silhouette", "davies_bouldin"]) {
      const withBaseline = metric === "inertia", x = withBaseline ? [1, ...ks] : ks;
      const y = withBaseline ? [result.baseline_inertia, ...result.diagnostics.map((row) => row[metric])] : result.diagnostics.map((row) => row[metric]);
      const optimum = withBaseline ? null : result.diagnostics.reduce((best, row) =>
        (metric === "silhouette" ? row[metric] > best[metric] : row[metric] < best[metric]) ? row : best).k;
      const lines = [result.k_used, ...(optimum != null && optimum !== result.k_used ? [optimum] : [])];
      draw(state, metric, [{type: "scatter", mode: "lines+markers", x, y,
        marker: {size: 7, color: accent}, line: {color: accent, width: 2}, hovertemplate: `K=%{x}<br>${label(metric)}: %{y:.5g}<extra></extra>`}],
        {...layout(metric === "silhouette" ? "Silhouette Score" : label(metric)),
          xaxis: {...axis("K"), tickmode: "array", tickvals: x, range: [withBaseline ? 1 : 2, 8]}, yaxis: axis(),
          shapes: lines.map((value, index) => ({type: "line", x0: value, x1: value, y0: 0, y1: 1, yref: "paper", line: {color: index ? muted : ink, dash: index ? "dot" : "dash", width: 1}})),
          annotations: [{x: result.k_used, y: 1, yref: "paper", text: `K=${result.k_used}`, showarrow: false, yshift: 10, font: {size: 14, color: ink}}]});
    }
  }

  function clusterCharts(state) {
    const result = run(state), ks = result.diagnostics.map((row) => row.k);
    const maximum = Math.max(...ks), counts = ks.map((k) => Array.from({length: maximum}, (_, index) =>
      result.candidate_cluster_sizes.find((row) => row.k === k && row.cluster === index + 1)?.songs ?? null));
    draw(state, "candidate-sizes", [{type: "heatmap", x: Array.from({length: maximum}, (_, i) => i + 1), y: ks, z: counts,
      text: counts.map((row) => row.map((value) => value == null ? "" : String(value))), texttemplate: "%{text}", textfont: {size: 14},
      colorscale: [[0, "#fbf8f2"], [1, "#79532f"]], zmin: 0, hoverongaps: false,
      colorbar: {title: {text: "Songs"}}, hovertemplate: "K=%{y}<br>Cluster %{x}<br>Songs: %{z}<extra></extra>"}],
      {...layout("Cluster Counts by K"), xaxis: {...axis("Cluster"), dtick: 1}, yaxis: {...axis("K"), type: "category", autorange: "reversed"}});
    const z = result.centroids_standardized.map((row) => state.report.features.map((feature) => row[feature]));
    const limit = Math.max(.1, ...z.flat().map(Math.abs));
    draw(state, "centroid-heatmap", [{type: "heatmap", z, x: state.report.features.map(label), y: result.cluster_summary.map((row) => String(row.cluster)),
      zmin: -limit, zmax: limit, zmid: 0, colorscale: diverging, texttemplate: "%{z:.2f}", textfont: {size: 14},
      colorbar: {title: {text: "Mean z-score"}}, hovertemplate: "Cluster %{y}<br>%{x}<br>%{z:.4f}<extra></extra>"}],
      {...layout("Standardized Centroids"), xaxis: {...axis(), tickangle: -25}, yaxis: {...axis("Cluster"), type: "category", autorange: "reversed"}});
    draw(state, "cluster-sizes", [{type: "bar", x: result.cluster_summary.map((row) => row.cluster), y: result.cluster_summary.map((row) => row.size),
      marker: {color: result.cluster_summary.map((row) => colors[(row.cluster - 1) % colors.length])}, hovertemplate: "Cluster %{x}<br>Songs: %{y}<extra></extra>"}],
      {...layout("Cluster Sizes"), xaxis: {...axis("Cluster"), dtick: 1}, yaxis: axis("Songs")});
  }

  function profiles(state) {
    const result = run(state), feature = state.report.features[0];
    const index = state.report.features.indexOf(feature), distribution = result.distributions[feature];
    const edges = distribution.profile_edges, widths = edges.slice(1).map((value, i) => value - edges[i]);
    const density = [], boxes = [];
    for (const group of distribution.clusters) {
      const cluster = group.cluster, color = colors[(cluster - 1) % colors.length];
      const values = result.points.original.filter((_, i) => result.points.cluster[i] === cluster).map((row) => row[index]);
      const name = `Cluster ${cluster} (n=${values.length})`;
      density.push({type: "bar", name, legendgroup: String(cluster),
        x: widths.map((width, i) => edges[i] + width / 2), y: group.density, width: widths,
        marker: {color}, opacity: .5, customdata: group.counts.map((count, i) => [edges[i], edges[i + 1], count, group.shares[i]]),
        hovertemplate: "%{customdata[0]:.5g}–%{customdata[1]:.5g}<br>Density: %{y:.5g}<br>Songs: %{customdata[2]}<br>Share: %{customdata[3]:.1%}<extra>%{fullData.name}</extra>"});
      boxes.push({type: "box", y: values, name: String(cluster), marker: {color, size: 5}, line: {color},
        fillcolor: color, opacity: .65, quartilemethod: "linear", boxpoints: "outliers", showlegend: false});
    }
    draw(state, "profile-density", density, {...layout(label(feature)), barmode: "overlay", bargap: 0,
      xaxis: axis(label(feature)), yaxis: axis("Density")});
    draw(state, "profile-boxes", boxes, {...layout("Boxplots by Cluster"), xaxis: {...axis("Cluster"), type: "category"}, yaxis: axis(label(feature))});
  }

  function popularitySummary(result) {
    const {points} = result, popularity = points.mean_popularity || [];
    return result.cluster_summary.map(({cluster}) => {
      const values = popularity.filter((value, i) => points.cluster[i] === cluster && Number.isFinite(value)).sort((a, b) => a - b);
      const n = values.length;
      const quantile = (p) => {
        if (!n) return null;
        const index = (n - 1) * p, lower = Math.floor(index), upper = Math.ceil(index);
        return values[lower] + (values[upper] - values[lower]) * (index - lower);
      };
      const mean = n ? values.reduce((sum, value) => sum + value, 0) / n : null;
      const stdev = n > 1 ? Math.sqrt(values.reduce((sum, value) => sum + (value - mean) ** 2, 0) / (n - 1)) : null;
      return {cluster, n_songs: n, minimum: values[0] ?? null, q1: quantile(.25), median: quantile(.5),
        q3: quantile(.75), maximum: values[n - 1] ?? null, mean, stdev};
    });
  }

  function popularityBoxplot(state) {
    const result = run(state), points = result.points, popularity = points.mean_popularity || [];
    const boxes = result.cluster_summary.map(({cluster}) => {
      const values = popularity.filter((value, i) => points.cluster[i] === cluster && Number.isFinite(value));
      const color = popularityColors[(cluster - 1) % popularityColors.length];
      return {type: "box", y: values, name: String(cluster), quartilemethod: "linear", boxpoints: "outliers", yhoverformat: ",.2f",
        marker: {color, size: 5}, line: {color}, fillcolor: color, opacity: .65, showlegend: false};
    });
    draw(state, "popularity-boxplot", boxes, {...layout(""), margin: {l: 65, r: 15, t: 20, b: 65},
      xaxis: {...axis("Cluster"), type: "category"}, yaxis: {...axis("Mean Popularity"), tickformat: "~s", hoverformat: ",.2f"},
      uirevision: "popularity-boxes-all"});
  }

  function popularityDistribution(state) {
    const result = run(state), points = result.points, popularity = points.mean_popularity || [];
    const values = popularity.filter(Number.isFinite);
    const options = {...layout(""), margin: {l: 65, r: 20, t: 20, b: 125},
      barmode: "overlay", bargap: 0, xaxis: {...axis("Mean Popularity"), tickformat: "~s"},
      yaxis: {...axis("Density"), rangemode: "tozero", exponentformat: "e"},
      legend: {orientation: "h", x: 0, y: -.22, font: {size: 14}, itemclick: "toggle", itemdoubleclick: "toggleothers"},
      uirevision: "popularity-all"};
    if (!values.length) {
      draw(state, "popularity-distribution", [], {...options, annotations: [{
        x: .5, y: .5, xref: "paper", yref: "paper", showarrow: false, text: "No mean popularity values available."}]});
      return;
    }
    const minimum = Math.min(...values), maximum = Math.max(...values), bins = 25;
    const start = minimum === maximum ? minimum - .5 : minimum;
    const width = (maximum === minimum ? 1 : maximum - minimum) / bins;
    const x = Array.from({length: bins}, (_, i) => start + (i + .5) * width);
    const traces = result.cluster_summary.map(({cluster}) => {
      const group = popularity.filter((value, i) => points.cluster[i] === cluster && Number.isFinite(value));
      const counts = Array(bins).fill(0);
      for (const value of group) counts[Math.max(0, Math.min(bins - 1, Math.floor((value - start) / width)))]++;
      return {type: "bar", name: `Cluster ${cluster} (n=${group.length})`, legendgroup: String(cluster),
        x, y: counts.map((count) => group.length ? count / (group.length * width) : 0), width,
        marker: {color: popularityColors[(cluster - 1) % popularityColors.length]}, opacity: .55,
        customdata: counts.map((count, i) => [start + i * width, start + (i + 1) * width, count, group.length ? count / group.length : 0]),
        hovertemplate: "Mean popularity: %{customdata[0]:,.0f}–%{customdata[1]:,.0f}<br>Density: %{y:.3e}<br>Songs: %{customdata[2]}<br>Share: %{customdata[3]:.1%}<extra>%{fullData.name}</extra>"};
    });
    draw(state, "popularity-distribution", traces, options);
  }

  async function render(state) {
    state.pending = []; state.tables = tableData(state); metrics(state);
    state.root.querySelectorAll("[data-model-table]").forEach((host) => {
      if (host.dataset.modelTable !== "assignments") renderTable(host, state.tables[host.dataset.modelTable],
        host.dataset.modelTable === "popularity_summary" ? {formatNumber: twoDecimals} : {});
    });
    assignmentsTable(state); distributions(state); scatterplot(state);
    diagnostics(state); clusterCharts(state); profiles(state); popularityDistribution(state); popularityBoxplot(state);
    await Promise.all(state.pending);
  }

  async function loadModel(root, entry) {
    const state = {root, entry, page: 0, pending: [], assignmentSort: {column: "song_id", direction: "ascending"}};
    try {
      state.report = await fetchJson(`data/clustering/${entry.file}`);
      $(root, ".model-heading .model-title").textContent = state.report.name;
      document.querySelector(`.model-navigation a[href="#${root.id}"]`).textContent = `${state.report.name} model`;
      root.querySelectorAll("[data-chart]").forEach((host) => {
        host.setAttribute("aria-label", `${state.report.name}: ${host.dataset.chart.replaceAll("-", " ")}`);
      });
      $(root, "[data-model-features]").textContent = state.report.features.map(label).join(" · ");
      $(root, ".model-results").hidden = false;
      await render(state); $(root, "[data-model-status]").hidden = true;
      for (const key of ["scale", "color"]) select(state, key).addEventListener("change", () => {state.pending = []; scatterplot(state);});
      select(state, "centroid-scale").addEventListener("change", () => {state.tables = tableData(state); renderTable($(root, '[data-model-table="centroids"]'), state.tables.centroids);});
      select(state, "search").addEventListener("input", () => {state.page = 0; assignmentsTable(state);});
      $(root, '[data-page="previous"]').addEventListener("click", () => {state.page--; assignmentsTable(state);});
      $(root, '[data-page="next"]').addEventListener("click", () => {state.page++; assignmentsTable(state);});
      root.querySelectorAll("[data-download]").forEach((button) => button.addEventListener("click", () => csvDownload(state.tables[button.dataset.download], `${entry.file.replace('.json', '')}-all-${button.dataset.download}.csv`)));
      root.querySelectorAll("details").forEach((detail) => detail.addEventListener("toggle", () => {if (detail.open) root.querySelectorAll(".model-chart").forEach((host) => {if (host.data) Plotly.Plots.resize(host);});}));
    } catch (error) {
      $(root, "[data-model-status]").textContent = error.message;
      $(root, "[data-model-status]").hidden = false;
      throw error;
    }
  }


  async function loadRanking(root) {
    const status = $(root, "[data-ranking-status]");
    try {
      const saved = await fetchJson(`data/clustering/combinations_${root.dataset.ranking}.json`);
      renderTable($(root, "[data-ranking-table]"), saved.rows);
      const ks = saved.settings.k_values;
      status.textContent = root.dataset.ranking === "100k" ? "Top 20 of 100,000 combinations · K=2–8 tested · Rank 1 is best" :
        `Top ${saved.rows.length} of ${number(saved.evaluated)} combinations · K=${Math.min(...ks)}–${Math.max(...ks)} tested · Rank 1 is best`;
      const button = $(root, "[data-ranking-download]"); button.disabled = false;
      button.addEventListener("click", () => csvDownload(saved.rows, `combinations-${root.dataset.ranking}.csv`));
    } catch (error) { status.textContent = "Saved rankings could not be loaded."; }
  }

  window.initClusteringPage = async () => {
    const model = (async () => {
      const root = document.querySelector("[data-model]");
      try {
        const manifest = await fetchJson("data/clustering/manifest.json");
        await loadModel(root, manifest.models[0]);
      } catch (error) { $(root, "[data-model-status]").textContent = error.message; }
    })();
    await Promise.all([model, ...[...document.querySelectorAll("[data-ranking]")].map(loadRanking)]);
  };
})();
