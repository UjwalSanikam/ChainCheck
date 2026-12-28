const claimForm = document.getElementById('claim-form');
const claimResult = document.getElementById('claim-result');
const claimType = claimForm.elements.namedItem('type');
const targetLabels = {
  python_function: 'Function name',
  project_dependency: 'Exact requirement from project.dependencies',
  recorded_test_pass: 'Test classname::name',
};

claimType.addEventListener('change', () => {
  document.getElementById('claim-target-label').textContent = targetLabels[claimType.value];
});

claimForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const { repository, ...claim } = Object.fromEntries(new FormData(claimForm));
  const button = claimForm.querySelector('button');
  button.disabled = true;
  claimResult.replaceChildren(el('p', 'Checking the pinned file…'));
  try {
    const response = await fetch('/api/claims/verify', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ repository, claim }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'The check could not be completed.');

    const { type, target, commit, path } = result.claim;
    claimResult.replaceChildren(
      el('h3', result.status.replaceAll('_', ' ')),
      el('p', result.scope || type),
      el('p', `${target} · ${path} @ ${commit}`, 'metadata'),
    );
    if (result.reason) claimResult.append(el('p', result.reason));
    if (result.evidence) {
      const evidence = result.evidence;
      claimResult.append(el('p', `Source SHA-256: ${evidence.sha256}`, 'metadata'));
      if (evidence.line_start) {
        claimResult.append(el('p', `Lines ${evidence.line_start}–${evidence.line_end}`));
      }
      if (evidence.excerpt) claimResult.append(el('pre', evidence.excerpt));
      if (evidence.declared_requirement) {
        claimResult.append(el('pre', `${evidence.field}\n${evidence.declared_requirement}`));
      }
    }
  } catch (error) {
    claimResult.replaceChildren(el('p', error.message, 'notice'));
  } finally {
    button.disabled = false;
  }
});
