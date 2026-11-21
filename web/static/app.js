const steps = ["Overview", "Claim", "Evidence", "Knowledge Graph", "Reasoning", "Question", "Provenance"];
let demo = null;
let active = 0;

const $ = (id) => document.getElementById(id);
const esc = (value) => String(value ?? "").replace(/[&<>\"']/g, (c) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
}[c]));
const badge = (value, className = "") => `<span class="badge ${className}">${esc(value)}</span>`;
const raw = (value) => `<details><summary>View raw artifact</summary><pre>${esc(JSON.stringify(value, null, 2))}</pre></details>`;
const card = (title, body) => `<article class="card"><h2>${title}</h2>${body}</article>`;

function renderNav() {
  $("steps").innerHTML = steps.map((step, index) =>
    `<button class="step ${index === active ? "active" : ""}" data-index="${index}"><span>${index + 1}</span>${step}</button>`
  ).join("");
  document.querySelectorAll(".step").forEach((button) => {
    button.onclick = () => { active = Number(button.dataset.index); render(); };
  });
}

function render() {
  renderNav();
  const claim = demo.claim || {};
  const evidence = demo.evidence || {};
  const reasoning = demo.reasoning || {};
  const question = demo.question || {};
  const provenance = demo.provenance || {};
  const graph = demo.graph || {};
  const pages = [
    `<div class="hero"><div class="eyebrow">HALCYON AI · REPLAY DEMONSTRATION</div><h2>From startup claim to auditable diligence question</h2><p>This presentation follows only relationships and outputs present in stored ChainCheck artifacts.</p><div class="flow">${["Claim", "Evidence", "Graph", "Reasoning", "Question", "Provenance"].map((item) => `<span>${item}</span>`).join("<b>→</b>")}</div><div class="notice">${badge("REPLAY / READ-ONLY", "teal")} The research pipeline is not executing. Network, GitHub, Ollama, and raw inputs are not required.</div></div>`,
    card("Selected technical claim", `<div class="claim-id">${esc(claim.id || "UNAVAILABLE")}</div><blockquote>${esc(claim.text || "Claim unavailable")}</blockquote><div class="grid"><div><label>Source</label><strong>${esc(claim.source || "Not available")}</strong></div><div><label>Page</label><strong>${esc(claim.page ?? "Not available")}</strong></div><div><label>Status</label>${badge(claim.status || "UNAVAILABLE", claim.status === "OBSERVED" ? "blue" : "amber")}</div></div>${raw(claim)}`),
    card("Available evidence", `<div class="grid"><div><label>Evidence found</label><strong>${esc(evidence.risk_node || "Not available")}</strong></div><div><label>Risk category</label>${badge(evidence.risk_type || "UNAVAILABLE", "amber")}</div><div><label>Confidence</label><strong>${esc(evidence.confidence_score ?? "Not available")}</strong></div></div><div class="relationship"><span>${esc(claim.id || "Claim")}</span><b>→</b><span>${esc(evidence.risk_node || "Evidence unavailable")}</span><small>Stored evidence relationship · not automatically repository grounding</small></div><p>This view reports what the current artifact contains and does not upgrade its status.</p><p class="muted-note">${esc(evidence.message || "")}</p>${raw(evidence)}`),
    card("Knowledge graph context", `<div class="metric-row"><div><strong>${Number(graph.nodes || 0).toLocaleString()}</strong><span>nodes</span></div><div><strong>${Number(graph.edges || 0).toLocaleString()}</strong><span>edges</span></div></div><div class="node-types">${Object.entries(graph.node_type_counts || {}).map(([key, value]) => `<div><span>${esc(key)}</span><b>${value}</b></div>`).join("")}</div>${raw(graph)}`),
    card("Available reasoning path", `<div class="path">${(reasoning.path || []).length ? reasoning.path.map((item, index) => `${index ? "<b>↓</b>" : ""}<span>${esc(item)}</span>`).join("") : "<p>No reasoning path is available for this run.</p>"}</div><div class="grid"><div><label>Path length</label><strong>${esc(reasoning.path_length ?? "Not available")}</strong></div><div><label>Confidence</label><strong>${esc(reasoning.confidence ?? "Not available")}</strong></div><div><label>Category</label>${badge(reasoning.risk_type || "UNAVAILABLE", "amber")}</div></div><p>Source: ${esc(reasoning.source || "Not available")}. <b>${reasoning.hop_chains_count === 0 ? "No multi-hop chains are present in this run." : ""}</b></p>${raw(reasoning)}`),
    card("Generated due-diligence questions", demo.questions ? demo.questions.map((item, index) => `<div class="question-card"><div class="eyebrow">QUESTION ${String(index + 1).padStart(2, "0")}</div><div class="question">${esc(item.question || item.generated_question || "")}</div><div class="grid"><div><label>Source</label><strong>${esc(item.provider_used || "Deterministic fallback")}</strong></div><div><label>Category</label>${badge(item.question_category || item.risk_level || "Not available", "amber")}</div><div><label>Confidence</label><strong>${esc(item.chain_score ?? item.risk_score ?? "Not available")}</strong></div></div></div>`).join("") : question.question ? `<div class="question">${esc(question.question)}</div>` : "<p>No questions were generated for this run.</p>"),
    card("Provenance and audit trail", provenance.traceability_id ? `<div class="trace">${esc(provenance.traceability_id)}</div><div class="grid"><div><label>Audit status</label>${badge(provenance.audit_status || "UNAVAILABLE", "blue")}</div><div><label>Formal confidence</label><strong>${esc(provenance.formal_confidence ?? "Not available")}</strong></div><div><label>Category</label>${badge(provenance.category || "UNAVAILABLE", "amber")}</div></div><div class="source">Evidence source<br><strong>${esc(provenance.evidence_chain?.evidence_source || "Not available")}</strong></div>${raw(provenance)}` : "<p>Provenance is unavailable for this run.</p>"),
  ];
  $("content").innerHTML = `<div class="topline"><div><span class="eyebrow">STAGE ${active + 1} OF ${steps.length}</span><h2>${steps[active]}</h2></div><div>${active ? '<button class="secondary" id="previous">← Previous</button>' : ""} ${active < steps.length - 1 ? '<button class="primary" id="next">Next →</button>' : ""}</div></div>${pages[active]}`;
  if ($("next")) $("next").onclick = () => { active += 1; render(); };
  if ($("previous")) $("previous").onclick = () => { active -= 1; render(); };
}

async function loadReplay() {
  try {
    const response = await fetch("/api/demo");
    if (!response.ok) throw Error(await response.text());
    demo = await response.json();
    render();
  } catch (error) {
    $("error").textContent = error.message;
    $("error").classList.remove("hidden");
  }
}

loadReplay();
