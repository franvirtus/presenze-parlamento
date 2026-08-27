(function () {
  const data = window.SENATO_PRESENZE;
  if (!data) return;

  const search = document.querySelector("#search");
  const viewMode = document.querySelector("#view-mode");
  const reset = document.querySelector("#reset");
  const rankingBody = document.querySelector("#ranking-body");
  const rankingCount = document.querySelector("#ranking-count");

  document.querySelector("#kpi-votes").textContent = data.votazioni.length;
  document.querySelector("#kpi-period").textContent = `${formatDate(data.periodo.da)} - ${formatDate(data.periodo.a)}`;
  document.querySelector("#kpi-senators").textContent = data.metriche.length;
  document.querySelector("#method-note").textContent = data.note_metodo;
  document.querySelector("#generated-at").textContent = formatDateTime(data.generated_at);

  function filteredRows() {
    const needle = search.value.trim().toLowerCase();
    let rows = [...data.metriche];
    if (needle) {
      rows = rows.filter((row) => `${row.nome} ${row.cognome}`.toLowerCase().includes(needle));
    }
    if (viewMode.value === "bottom") {
      rows.sort((a, b) => a.presenza_percentuale - b.presenza_percentuale || a.cognome.localeCompare(b.cognome));
      rows = rows.slice(0, 30);
    } else {
      rows.sort((a, b) => b.presenza_percentuale - a.presenza_percentuale || a.cognome.localeCompare(b.cognome));
      if (viewMode.value === "top") rows = rows.slice(0, 30);
    }
    return rows;
  }

  function renderRanking() {
    const rows = filteredRows();
    rankingCount.textContent = `${rows.length} righe visualizzate`;
    rankingBody.innerHTML = rows
      .map((row, index) => {
        const percent = Number(row.presenza_percentuale);
        return `
          <tr>
            <td class="rank">${index + 1}</td>
            <td>
              <div class="name">${escapeHtml(row.nome)} ${escapeHtml(row.cognome)}</div>
              <div class="muted">${escapeHtml(row.tipo_mandato)}</div>
            </td>
            <td class="bar-cell">
              <div class="bar" aria-hidden="true"><span style="width: ${percent}%"></span></div>
              <span class="percent">${formatPercent(percent)}</span>
            </td>
            <td>${row.presenze} / ${row.votazioni_considerate}</td>
            <td>${row.assenze_non_classificate}</td>
            <td>
              <span class="votes-pill">
                <span>Fav ${row.favorevole}</span>
                <span>Contr ${row.contrario}</span>
                <span>Ast ${row.astenuto}</span>
              </span>
            </td>
          </tr>
        `;
      })
      .join("");
  }

  function renderBands() {
    const bands = [
      ["100%", (row) => row.presenza_percentuale === 100],
      ["80-99%", (row) => row.presenza_percentuale >= 80 && row.presenza_percentuale < 100],
      ["60-79%", (row) => row.presenza_percentuale >= 60 && row.presenza_percentuale < 80],
      ["0-59%", (row) => row.presenza_percentuale < 60],
    ];
    const max = Math.max(...bands.map(([, test]) => data.metriche.filter(test).length), 1);
    document.querySelector("#bands").innerHTML = bands
      .map(([label, test]) => {
        const count = data.metriche.filter(test).length;
        return `
          <div class="band-row">
            <strong>${label}</strong>
            <div class="bar" aria-hidden="true"><span style="width: ${(count / max) * 100}%"></span></div>
            <span>${count}</span>
          </div>
        `;
      })
      .join("");
  }

  function renderVotes() {
    document.querySelector("#vote-list").innerHTML = data.votazioni
      .slice(0, 12)
      .map(
        (vote) => `
          <li>
            <strong>${escapeHtml(vote.titolo || "Votazione")}</strong>
            <span>${formatDate(vote.data)} · seduta ${vote.seduta} · ${escapeHtml(vote.tipo || "tipo n.d.")} · presenti individuali ${vote.presenti_individuali_rilevati}</span>
          </li>
        `,
      )
      .join("");
  }

  function formatDate(value) {
    if (!value) return "-";
    return new Intl.DateTimeFormat("it-IT", { day: "2-digit", month: "2-digit", year: "numeric" }).format(new Date(value));
  }

  function formatDateTime(value) {
    if (!value) return "-";
    return new Intl.DateTimeFormat("it-IT", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(new Date(value));
  }

  function formatPercent(value) {
    return `${value.toLocaleString("it-IT", { maximumFractionDigits: 1 })}%`;
  }

  function escapeHtml(value) {
    return String(value)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  search.addEventListener("input", renderRanking);
  viewMode.addEventListener("change", renderRanking);
  reset.addEventListener("click", () => {
    search.value = "";
    viewMode.value = "all";
    renderRanking();
  });

  renderRanking();
  renderBands();
  renderVotes();
})();
