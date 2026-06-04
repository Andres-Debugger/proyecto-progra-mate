/**
 * Módulo 3 - Integración Groq y exportación PDF
 */

(function () {
  "use strict";

  const el = {
    btnAnalyze: document.getElementById("btn-analyze"),
    btnExport: document.getElementById("btn-export-pdf"),
    status: document.getElementById("groq-status"),
    panel: document.getElementById("groq-analysis"),
    content: document.getElementById("groq-content"),
  };

  let groqAnalysisText = "";

  function checkReady() {
    const s = window.NexusState || {};
    const ready = !!(s.transportSolution && s.assignmentSolution);
    el.btnAnalyze.disabled = !ready;
    el.btnExport.disabled = !ready || !groqAnalysisText;
    return ready;
  }

  function showStatus(msg, type) {
    el.status.classList.remove("hidden", "loading", "error");
    el.status.classList.add(type || "loading");
    el.status.textContent = msg;
  }

  function hideStatus() {
    el.status.classList.add("hidden");
  }

  document.addEventListener("nexus:solved", checkReady);

  el.btnAnalyze.addEventListener("click", async () => {
    const s = window.NexusState || {};
    if (!s.transportSolution || !s.assignmentSolution) {
      alert("Resuelva primero los Módulos 1 y 2.");
      return;
    }

    showStatus("Consultando API Groq (llama3-8b-8192)…", "loading");
    el.btnAnalyze.disabled = true;

    try {
      const res = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          transport_data: s.transportData,
          transport_solution: s.transportSolution,
          assignment_data: s.assignmentData,
          assignment_solution: s.assignmentSolution,
        }),
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.error || "Error en análisis IA");

      groqAnalysisText = json.analysis || "";
      window.NexusState.groqAnalysis = groqAnalysisText;

      el.content.textContent = groqAnalysisText;
      el.panel.classList.remove("hidden");
      hideStatus();
      el.btnExport.disabled = false;
    } catch (err) {
      showStatus(err.message, "error");
    } finally {
      el.btnAnalyze.disabled = false;
      checkReady();
    }
  });

  el.btnExport.addEventListener("click", async () => {
    const s = window.NexusState || {};
    if (!groqAnalysisText) {
      alert("Ejecute 'Optimizar y Analizar' antes de exportar.");
      return;
    }

    showStatus("Generando PDF…", "loading");
    el.btnExport.disabled = true;

    try {
      const res = await fetch("/api/export/pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          transport_data: s.transportData,
          transport_solution: s.transportSolution,
          assignment_data: s.assignmentData,
          assignment_solution: s.assignmentSolution,
          groq_analysis: groqAnalysisText,
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.error || "Error al exportar PDF");
      }

      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "NexusCore_Informe_Optimizacion.pdf";
      a.click();
      URL.revokeObjectURL(url);
      hideStatus();
    } catch (err) {
      showStatus(err.message, "error");
    } finally {
      el.btnExport.disabled = !groqAnalysisText;
      checkReady();
    }
  });

  setInterval(checkReady, 1500);
})();
