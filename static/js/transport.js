/**
 * Módulo 1 - Transporte (Cadena de Suministro)
 * Inputs dinámicos, validación de balanceo en tiempo real y visualización de pasos.
 */

(function () {
  "use strict";

  const state = {
    m: 3,
    n: 4,
    originNames: [],
    destinationNames: [],
    lastSolution: null,
  };

  const el = {
    m: document.getElementById("transport-m"),
    n: document.getElementById("transport-n"),
    container: document.getElementById("transport-matrix-container"),
    balanceSupply: document.getElementById("balance-supply"),
    balanceDemand: document.getElementById("balance-demand"),
    balanceDiff: document.getElementById("balance-diff"),
    steps: document.getElementById("transport-steps"),
    result: document.getElementById("transport-result"),
    btnBuild: document.getElementById("btn-build-transport"),
    btnDefault: document.getElementById("btn-default-transport"),
    btnSolve: document.getElementById("btn-solve-transport"),
  };

  /** Valida número positivo o cero */
  function parseNonNegative(value, fieldName) {
    const num = parseFloat(value);
    if (Number.isNaN(num) || num < 0) {
      throw new Error(`${fieldName}: ingrese un número ≥ 0.`);
    }
    return num;
  }

  /** Lee datos actuales del formulario */
  function collectTransportData() {
    const m = parseInt(el.m.value, 10);
    const n = parseInt(el.n.value, 10);
    if (m < 1 || n < 1 || m > 10 || n > 10) {
      throw new Error("Dimensiones deben estar entre 1 y 10.");
    }

    const supplies = [];
    const demands = [];
    const costs = [];
    const originNames = [];
    const destinationNames = [];

    for (let i = 0; i < m; i++) {
      const nameEl = document.getElementById(`origin-name-${i}`);
      const supplyEl = document.getElementById(`supply-${i}`);
      originNames.push((nameEl?.value || `Origen ${i + 1}`).trim());
      supplies.push(parseNonNegative(supplyEl?.value, `Oferta fila ${i + 1}`));
    }

    for (let j = 0; j < n; j++) {
      const nameEl = document.getElementById(`dest-name-${j}`);
      destinationNames.push((nameEl?.value || `Destino ${j + 1}`).trim());
    }

    for (let i = 0; i < m; i++) {
      const row = [];
      for (let j = 0; j < n; j++) {
        const costEl = document.getElementById(`cost-${i}-${j}`);
        row.push(parseNonNegative(costEl?.value, `Costo [${i + 1},${j + 1}]`));
      }
      costs.push(row);
    }

    for (let j = 0; j < n; j++) {
      const demandEl = document.getElementById(`demand-${j}`);
      demands.push(parseNonNegative(demandEl?.value, `Demanda col ${j + 1}`));
    }

    return { supplies, demands, costs, origin_names: originNames, destination_names: destinationNames };
  }

  /** Actualiza panel de balanceo en tiempo real */
  function updateBalance() {
    try {
      const data = collectTransportData();
      const totalSupply = data.supplies.reduce((a, b) => a + b, 0);
      const totalDemand = data.demands.reduce((a, b) => a + b, 0);
      const diff = totalSupply - totalDemand;

      el.balanceSupply.textContent = `Oferta: ${totalSupply.toFixed(2)}`;
      el.balanceDemand.textContent = `Demanda: ${totalDemand.toFixed(2)}`;
      el.balanceDiff.textContent = `Diferencia: ${diff.toFixed(2)}`;
      el.balanceDiff.className =
        Math.abs(diff) < 1e-6
          ? "balance-ok"
          : diff > 0
            ? "balance-warn"
            : "balance-error";

      if (Math.abs(diff) < 1e-6) {
        el.balanceDiff.title = "Problema balanceado";
      } else if (diff > 0) {
        el.balanceDiff.title = "Exceso de oferta: se creará destino ficticio (costo 0)";
      } else {
        el.balanceDiff.title = "Exceso de demanda: se creará origen ficticio (costo 0)";
      }
    } catch {
      el.balanceDiff.textContent = "Diferencia: —";
      el.balanceDiff.className = "balance-error";
    }
  }

  /** Construye tabla HTML editable */
  function buildMatrix(m, n, data) {
    state.m = m;
    state.n = n;
    let html = '<table class="data-table"><thead><tr><th class="corner"></th>';

    for (let j = 0; j < n; j++) {
      const destName = data?.destination_names?.[j] || `Destino ${j + 1}`;
      html += `<th><input type="text" class="name-input" id="dest-name-${j}" value="${escapeHtml(destName)}" placeholder="Destino" /></th>`;
    }
    html += '<th class="supply-cell">Oferta</th></tr></thead><tbody>';

    for (let i = 0; i < m; i++) {
      const origName = data?.origin_names?.[i] || `Origen ${i + 1}`;
      html += `<tr><td class="row-header"><input type="text" class="name-input" id="origin-name-${i}" value="${escapeHtml(origName)}" /></td>`;
      for (let j = 0; j < n; j++) {
        const val = data?.costs?.[i]?.[j] ?? 0;
        html += `<td><input type="number" class="matrix-input" id="cost-${i}-${j}" min="0" step="1" value="${val}" /></td>`;
      }
      const supply = data?.supplies?.[i] ?? 0;
      html += `<td class="supply-cell"><input type="number" class="matrix-input" id="supply-${i}" min="0" value="${supply}" /></td></tr>`;
    }

    html += '<tr><td class="row-header demand-cell">Demanda</td>';
    for (let j = 0; j < n; j++) {
      const demand = data?.demands?.[j] ?? 0;
      html += `<td class="demand-cell"><input type="number" class="matrix-input" id="demand-${j}" min="0" value="${demand}" /></td>`;
    }
    html += '<td></td></tr></tbody></table>';

    el.container.innerHTML = html;
    el.container.querySelectorAll("input").forEach((input) => {
      input.addEventListener("input", updateBalance);
    });
    updateBalance();
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/"/g, "&quot;");
  }

  /** Renderiza pasos de VAM/MODI */
  function renderSteps(steps) {
    el.steps.innerHTML = "";
    steps.forEach((step, idx) => {
      const card = document.createElement("div");
      card.className = `step-card phase-${step.phase}`;
      let matrixHtml = '<div class="step-matrix"><table><thead><tr><th></th>';
      step.col_labels.forEach((c) => {
        matrixHtml += `<th>${escapeHtml(c)}</th>`;
      });
      matrixHtml += "</tr></thead><tbody>";
      step.matrix.forEach((row, i) => {
        matrixHtml += `<tr><th>${escapeHtml(step.row_labels[i])}</th>`;
        row.forEach((cell) => {
          const isZero =
            typeof cell === "number" && Math.abs(cell) < 1e-6;
          matrixHtml += `<td class="${isZero ? "highlight-zero" : ""}">${cell}</td>`;
        });
        matrixHtml += "</tr>";
      });
      matrixHtml += "</tbody></table></div>";

      let allocHtml = "";
      if (step.allocations?.length) {
        allocHtml = '<ul class="alloc-list">';
        step.allocations.forEach((a) => {
          allocHtml += `<li>${escapeHtml(a.origin)} → ${escapeHtml(a.destination)}: ${a.quantity} × $${a.unit_cost} = $${a.total_cost.toFixed(2)}</li>`;
        });
        allocHtml += "</ul>";
      }

      card.innerHTML = `
        <span class="phase-tag">${step.phase}</span>
        <h4>Paso ${idx + 1}: ${escapeHtml(step.title)}</h4>
        <p>${escapeHtml(step.description)}</p>
        ${matrixHtml}
        ${allocHtml}
      `;
      el.steps.appendChild(card);
    });
  }

  function showResult(solution) {
    el.result.classList.remove("hidden");
    el.result.innerHTML = `
      <h3>✓ Solución óptima de transporte</h3>
      <p><strong>Costo total mínimo:</strong> $${solution.total_cost.toFixed(2)}</p>
      <p><strong>Balanceo:</strong> ${solution.dummy_added ? `Nodo ficticio (${solution.dummy_added}) agregado automáticamente` : "Problema ya balanceado"}</p>
    `;
  }

  async function loadDefault() {
    const res = await fetch("/api/transport/default");
    const data = await res.json();
    el.m.value = data.supplies.length;
    el.n.value = data.demands.length;
    buildMatrix(data.supplies.length, data.demands.length, data);
    window.NexusState = window.NexusState || {};
    window.NexusState.transportData = data;
  }

  async function solve() {
    try {
      const payload = collectTransportData();
      window.NexusState = window.NexusState || {};
      window.NexusState.transportData = payload;

      el.btnSolve.disabled = true;
      el.btnSolve.textContent = "Resolviendo…";

      const res = await fetch("/api/transport/solve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || "Error al resolver");

      state.lastSolution = json.solution;
      window.NexusState.transportSolution = json.solution;
      renderSteps(json.solution.steps);
      showResult(json.solution);
      document.dispatchEvent(new CustomEvent("nexus:solved"));
    } catch (err) {
      alert(err.message);
    } finally {
      el.btnSolve.disabled = false;
      el.btnSolve.textContent = "Resolver transporte";
    }
  }

  el.btnBuild.addEventListener("click", () => {
    const m = parseInt(el.m.value, 10) || 1;
    const n = parseInt(el.n.value, 10) || 1;
    buildMatrix(m, n, null);
  });

  el.btnDefault.addEventListener("click", loadDefault);
  el.btnSolve.addEventListener("click", solve);

  loadDefault();
})();
