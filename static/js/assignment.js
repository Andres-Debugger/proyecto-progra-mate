/**
 * Módulo 2 - Asignación (Método Húngaro)
 * Matriz N×N interactiva con nombres de ingenieros, módulos y tiempos.
 */

(function () {
  "use strict";

  const el = {
    n: document.getElementById("assignment-n"),
    container: document.getElementById("assignment-matrix-container"),
    steps: document.getElementById("assignment-steps"),
    result: document.getElementById("assignment-result"),
    btnBuild: document.getElementById("btn-build-assignment"),
    btnDefault: document.getElementById("btn-default-assignment"),
    btnSolve: document.getElementById("btn-solve-assignment"),
  };

  function parseNonNegative(value, fieldName) {
    const num = parseFloat(value);
    if (Number.isNaN(num) || num < 0) {
      throw new Error(`${fieldName}: ingrese un número ≥ 0.`);
    }
    return num;
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/"/g, "&quot;");
  }

  function collectAssignmentData() {
    const n = parseInt(el.n.value, 10);
    if (n < 2 || n > 8) {
      throw new Error("N debe estar entre 2 y 8.");
    }

    const rowNames = [];
    const colNames = [];
    const costMatrix = [];

    for (let i = 0; i < n; i++) {
      const nameEl = document.getElementById(`eng-name-${i}`);
      rowNames.push((nameEl?.value || `Ing. ${i + 1}`).trim());
    }
    for (let j = 0; j < n; j++) {
      const nameEl = document.getElementById(`mod-name-${j}`);
      colNames.push((nameEl?.value || `Módulo ${j + 1}`).trim());
    }
    for (let i = 0; i < n; i++) {
      const row = [];
      for (let j = 0; j < n; j++) {
        const cell = document.getElementById(`time-${i}-${j}`);
        row.push(parseNonNegative(cell?.value, `Tiempo [${i + 1},${j + 1}]`));
      }
      costMatrix.push(row);
    }

    return { cost_matrix: costMatrix, row_names: rowNames, col_names: colNames };
  }

  function buildMatrix(n, data) {
    let html = '<table class="data-table"><thead><tr><th class="corner">Ingeniero \\ Módulo</th>';
    for (let j = 0; j < n; j++) {
      const mod = data?.col_names?.[j] || `Módulo ${j + 1}`;
      html += `<th><input type="text" class="name-input" id="mod-name-${j}" value="${escapeHtml(mod)}" /></th>`;
    }
    html += "</tr></thead><tbody>";

    for (let i = 0; i < n; i++) {
      const eng = data?.row_names?.[i] || `Ing. ${i + 1}`;
      html += `<tr><td class="row-header"><input type="text" class="name-input" id="eng-name-${i}" value="${escapeHtml(eng)}" /></td>`;
      for (let j = 0; j < n; j++) {
        const val = data?.cost_matrix?.[i]?.[j] ?? 0;
        html += `<td><input type="number" class="matrix-input" id="time-${i}-${j}" min="0" step="1" value="${val}" title="Días" /></td>`;
      }
      html += "</tr>";
    }
    html += "</tbody></table>";
    el.container.innerHTML = html;
  }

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
          const num = parseFloat(cell);
          const isZero = !Number.isNaN(num) && Math.abs(num) < 1e-6;
          matrixHtml += `<td class="${isZero ? "highlight-zero" : ""}">${cell}</td>`;
        });
        matrixHtml += "</tr>";
      });
      matrixHtml += "</tbody></table></div>";

      const hl = step.highlights || {};
      let extra = "";
      if (hl.row_mins) extra += `<p><em>Mínimos fila:</em> ${hl.row_mins.join(", ")}</p>`;
      if (hl.col_mins) extra += `<p><em>Mínimos columna:</em> ${hl.col_mins.join(", ")}</p>`;
      if (hl.lines !== undefined) {
        extra += `<p><em>Líneas de cobertura:</em> ${hl.lines} (filas: ${(hl.line_rows || []).join(",") || "—"}, cols: ${(hl.line_cols || []).join(",") || "—"})</p>`;
      }
      if (hl.uncovered_min !== undefined) {
        extra += `<p><em>Ajuste geométrico:</em> restar/sumar ${hl.uncovered_min} en zonas no cubiertas.</p>`;
      }
      if (hl.assignment_detail) {
        extra += '<ul class="alloc-list">';
        hl.assignment_detail.forEach((a) => {
          extra += `<li>${escapeHtml(a.engineer)} → ${escapeHtml(a.module)}: ${a.days} días</li>`;
        });
        extra += "</ul>";
      }

      card.innerHTML = `
        <span class="phase-tag">${step.phase}</span>
        <h4>Paso ${idx + 1}: ${escapeHtml(step.title)}</h4>
        <p>${escapeHtml(step.description)}</p>
        ${matrixHtml}
        ${extra}
      `;
      el.steps.appendChild(card);
    });
  }

  function showResult(solution) {
    el.result.classList.remove("hidden");
    const assigns = solution.assignment
      .map((a) => `${a.engineer} → ${a.module} (${a.days} d)`)
      .join(" | ");
    el.result.innerHTML = `
      <h3>✓ Asignación óptima (Método Húngaro)</h3>
      <p><strong>Tiempo total mínimo:</strong> ${solution.total_time.toFixed(2)} días</p>
      <p><strong>Asignaciones:</strong> ${assigns}</p>
    `;
  }

  async function loadDefault() {
    const res = await fetch("/api/assignment/default");
    const data = await res.json();
    el.n.value = data.cost_matrix.length;
    buildMatrix(data.cost_matrix.length, data);
    window.NexusState = window.NexusState || {};
    window.NexusState.assignmentData = data;
  }

  async function solve() {
    try {
      const payload = collectAssignmentData();
      window.NexusState = window.NexusState || {};
      window.NexusState.assignmentData = payload;

      el.btnSolve.disabled = true;
      el.btnSolve.textContent = "Resolviendo…";

      const res = await fetch("/api/assignment/solve", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || "Error al resolver");

      window.NexusState.assignmentSolution = json.solution;
      renderSteps(json.solution.steps);
      showResult(json.solution);
      document.dispatchEvent(new CustomEvent("nexus:solved"));
    } catch (err) {
      alert(err.message);
    } finally {
      el.btnSolve.disabled = false;
      el.btnSolve.textContent = "Resolver (Húngaro)";
    }
  }

  el.btnBuild.addEventListener("click", () => {
    const n = parseInt(el.n.value, 10) || 2;
    buildMatrix(n, null);
  });

  el.btnDefault.addEventListener("click", loadDefault);
  el.btnSolve.addEventListener("click", solve);

  loadDefault();
})();
