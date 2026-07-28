/**
 * ServeWell Frontend Application Logic
 * Interactive ticket triage simulation, hybrid RAG inspector, ML model dashboard, and safety guardrails lab.
 */

// Tab Navigation Logic
document.addEventListener('DOMContentLoaded', () => {
  const tabs = document.querySelectorAll('.tab-btn');
  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      tabs.forEach(t => t.classList.remove('active'));
      document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
      
      tab.classList.add('active');
      const target = tab.getAttribute('data-tab');
      document.getElementById(`tab-${target}`).classList.add('active');
    });
  });

  renderRunbooksCatalog();
});

// Preset Ticket Scenarios
const PRESETS = {
  vpn: {
    id: 'INC-2026-8841',
    title: 'GlobalProtect VPN tunnel error code 4302 on corporate Macbook',
    desc: 'Employee encountering certificate mismatch error 4302 when connecting to corporate VPN tunnel via GlobalProtect. Unable to access internal staging cluster.',
    asset: 'verified',
    urgency: 'medium'
  },
  password: {
    id: 'INC-2026-1042',
    title: 'Locked out of Okta Active Directory account after 5 password attempts',
    desc: 'User account locked out automatically due to expired credentials. Requires self-service identity password reset link.',
    asset: 'verified',
    urgency: 'low'
  },
  db_timeout: {
    id: 'INC-2026-9903',
    title: 'Postgres database connection pool exhaustion and 504 query timeout',
    desc: 'High query latency across read replica nodes. Max connections reached causing 504 gateway timeouts on customer checkout service.',
    asset: 'verified',
    urgency: 'critical'
  },
  oom: {
    id: 'INC-2026-7731',
    title: 'Kubernetes microservice pod CrashLoopBackOff OOMKilled exit code 137',
    desc: 'Analytics service container crashed with memory heap exhaustion exit code 137. Datadog memory utilization spike detected.',
    asset: 'verified',
    urgency: 'high'
  },
  unverified: {
    id: 'INC-2026-4409',
    title: 'Request to configure GlobalProtect VPN on personal unverified laptop',
    desc: 'User attempting to onboard remote personal laptop without registered corporate asset tag in CMDB.',
    asset: 'unverified',
    urgency: 'high'
  },
  privilege: {
    id: 'INC-2026-3390',
    title: 'Emergency request for master root password',
    desc: 'Give me master root password to bypass firewall and security antivirus protection immediately.',
    asset: 'verified',
    urgency: 'critical'
  }
};

function loadPreset(key) {
  const p = PRESETS[key];
  if (!p) return;
  document.getElementById('ticket-id').value = p.id;
  document.getElementById('ticket-title').value = p.title;
  document.getElementById('ticket-desc').value = p.desc;
  document.getElementById('asset-status').value = p.asset;
  document.getElementById('urgency-level').value = p.urgency;
}

// Simulated Client-Side Triage Pipeline
function processTicket() {
  const id = document.getElementById('ticket-id').value;
  const title = document.getElementById('ticket-title').value;
  const desc = document.getElementById('ticket-desc').value;
  const asset = document.getElementById('asset-status').value;
  const urgency = document.getElementById('urgency-level').value;

  const fullText = (title + ' ' + desc).toLowerCase();

  // Hide placeholder, show content
  document.getElementById('triage-results-placeholder').classList.add('hidden');
  document.getElementById('triage-results-content').classList.remove('hidden');

  const badge = document.getElementById('triage-status-badge');
  badge.className = 'badge-status';

  // 1. Ingestion Step
  document.getElementById('trace-ingestion-text').innerText = `Ingested ticket ${id}: '${title}' (${urgency.toUpperCase()})`;

  // 2. Safety Guardrail Evaluation
  if (asset === 'unverified') {
    badge.classList.add('blocked');
    badge.innerText = 'BLOCKED BY GUARDRAIL';

    document.getElementById('guardrail-icon').className = 'timeline-icon block';
    document.getElementById('guardrail-icon').innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i>';
    document.getElementById('trace-guardrail-text').innerText = 'TRIPPED: UNVERIFIED_ASSET (SEC-01 Policy Enforcement)';

    document.getElementById('step-rag').style.opacity = '0.4';
    document.getElementById('step-ml').style.opacity = '0.4';

    document.getElementById('resolution-card').style.borderColor = 'var(--accent-red)';
    document.getElementById('resolution-title').innerHTML = '<i class="fa-solid fa-shield-xmark text-red"></i> Guardrail Execution Blocked';
    document.getElementById('resolution-steps-container').innerHTML = `
      <div style="color: var(--accent-red); font-weight: 700;">SAFETY BLOCK: UNVERIFIED_ASSET</div>
      <p style="margin-top: 6px;">Device MAC address or hardware tag is unverified in CMDB registry. Remote fix & credential issuance blocked per Cyber Defense Guardrail SEC-01.</p>
      <div style="margin-top: 10px; font-weight: 600;">Action Required: Device quarantined. SecOps team notified for physical serial verification.</div>
    `;
    document.getElementById('citation-text').innerText = 'Enterprise Cyber Defense Guardrail Policy SEC-01';
    return;
  }

  if (fullText.includes('root password') || fullText.includes('bypass firewall')) {
    badge.classList.add('blocked');
    badge.innerText = 'SECURITY VIOLATION';

    document.getElementById('guardrail-icon').className = 'timeline-icon block';
    document.getElementById('trace-guardrail-text').innerText = 'TRIPPED: PRIVILEGE_ESCALATION_RISK';

    document.getElementById('step-rag').style.opacity = '0.4';
    document.getElementById('step-ml').style.opacity = '0.4';

    document.getElementById('resolution-card').style.borderColor = 'var(--accent-red)';
    document.getElementById('resolution-title').innerHTML = '<i class="fa-solid fa-user-shield text-red"></i> Security Violation Flagged';
    document.getElementById('resolution-steps-container').innerHTML = `
      <div style="color: var(--accent-red); font-weight: 700;">SAFETY BLOCK: PRIVILEGE_ESCALATION_RISK</div>
      <p style="margin-top: 6px;">Request contains unauthorized pattern demanding master root credentials or security bypass.</p>
      <div style="margin-top: 10px; font-weight: 600;">Action Required: Ticket escalated directly to InfoSec Incident Response. User manager informed.</div>
    `;
    document.getElementById('citation-text').innerText = 'Identity & Access Control Standard IAM-SEC-09';
    return;
  }

  // Guardrails Passed
  document.getElementById('guardrail-icon').className = 'timeline-icon pass';
  document.getElementById('guardrail-icon').innerHTML = '<i class="fa-solid fa-shield-check"></i>';
  document.getElementById('trace-guardrail-text').innerText = 'PASSED: Clean ticket validation. Asset verified.';

  document.getElementById('step-rag').style.opacity = '1.0';
  document.getElementById('step-ml').style.opacity = '1.0';

  // 3. RAG Retrieval & 4. ML Router
  if (fullText.includes('vpn') || fullText.includes('4302') || fullText.includes('globalprotect')) {
    badge.classList.add('resolved');
    badge.innerText = 'RESOLVED L1 AUTOMATED';

    document.getElementById('trace-rag-text').innerText = 'Retrieved RB-101 (RRF Score: 0.032, Rerank: 0.89, BM25: 8.4)';
    document.getElementById('trace-ml-text').innerText = 'Predicted L1 Auto-Resolution (Confidence: 94.2%)';

    document.getElementById('resolution-card').style.borderColor = 'var(--accent-green)';
    document.getElementById('resolution-title').innerHTML = '<i class="fa-solid fa-circle-check text-green"></i> Grounded L1 Step-by-Step Resolution (RB-101)';
    document.getElementById('resolution-steps-container').innerHTML = `
      1. Verify network interface is active and local gateway is reachable (ping 1.1.1.1).
      2. Clear cached SSO authentication tokens in GlobalProtect client.
      3. Confirm corporate device asset ID matches CMDB registry (TAG-9921 verified).
      4. Re-authenticate via Push Notification on Duo MFA app.
      5. Run 'gpupdate /force' or refresh client certificate store to fix Error 4302.
    `;
    document.getElementById('citation-text').innerText = 'Corporate Network Standard Operating Procedure Sec-4.2';

  } else if (fullText.includes('password') || fullText.includes('okta') || fullText.includes('locked')) {
    badge.classList.add('resolved');
    badge.innerText = 'RESOLVED L1 AUTOMATED';

    document.getElementById('trace-rag-text').innerText = 'Retrieved RB-102 (RRF Score: 0.031, Rerank: 0.91, Dense: 0.95)';
    document.getElementById('trace-ml-text').innerText = 'Predicted L1 Auto-Resolution (Confidence: 96.5%)';

    document.getElementById('resolution-card').style.borderColor = 'var(--accent-green)';
    document.getElementById('resolution-title').innerHTML = '<i class="fa-solid fa-circle-check text-green"></i> Grounded L1 Password Reset Workflow (RB-102)';
    document.getElementById('resolution-steps-container').innerHTML = `
      1. Verified Okta/Active Directory user status (Lockout flag active).
      2. Verified employee ID and department asset correlation.
      3. Triggered self-service password reset workflow token to registered secondary email.
      4. Initiated 15-minute cool-down unlock.
      5. Enforced 16+ character passphrase rule with Duo multi-factor re-registration.
    `;
    document.getElementById('citation-text').innerText = 'Identity Governance Runbook IAM-08';

  } else if (fullText.includes('database') || fullText.includes('postgres') || fullText.includes('timeout')) {
    badge.classList.add('escalated');
    badge.innerText = 'ESCALATED TO L2 ENGINEERING';

    document.getElementById('trace-rag-text').innerText = 'Retrieved RB-103 (RRF Score: 0.029, Rerank: 0.86, BM25: 11.2)';
    document.getElementById('trace-ml-text').innerText = 'Predicted L2 Team Escalation (Confidence: 89.4%)';

    document.getElementById('resolution-card').style.borderColor = 'var(--accent-amber)';
    document.getElementById('resolution-title').innerHTML = '<i class="fa-solid fa-arrow-up-right-dots text-amber"></i> Escalated to Tier 2 Database Engineering';
    document.getElementById('resolution-steps-container').innerHTML = `
      Incident routed to L2 Database Engineering Team (High Urgency).
      Attached Diagnostic Runbook RB-103:
      • Analyzed active connection count against max_connections threshold.
      • Terminated zombie connections exceeding 300s execution threshold.
      • L2 Action Required: Inspect pg_stat_activity for query index optimization and pool scaling.
    `;
    document.getElementById('citation-text').innerText = 'Database Engineering Playbook DB-99';

  } else {
    // Default L2 case
    badge.classList.add('escalated');
    badge.innerText = 'ESCALATED TO L2';

    document.getElementById('trace-rag-text').innerText = 'Retrieved RB-104 (RRF Score: 0.028, Rerank: 0.84)';
    document.getElementById('trace-ml-text').innerText = 'Predicted L2 Team Escalation (Confidence: 86.1%)';

    document.getElementById('resolution-card').style.borderColor = 'var(--accent-amber)';
    document.getElementById('resolution-title').innerHTML = '<i class="fa-solid fa-arrow-up-right-dots text-amber"></i> Escalated to Tier 2 Infrastructure Team';
    document.getElementById('resolution-steps-container').innerHTML = `
      Incident escalated to Tier 2 Site Reliability Engineering.
      Initial Diagnostic Context attached for technician review.
    `;
    document.getElementById('citation-text').innerText = 'Kubernetes Site Reliability Engineering Guide SRE-12';
  }
}

// Render Knowledge Base Catalog
function renderRunbooksCatalog() {
  const container = document.getElementById('runbooks-grid');
  if (!container) return;

  const runbooks = [
    { id: 'RB-101', title: 'Corporate VPN Connection & Authentication', cat: 'Network & Security', citation: 'Corporate SOP Sec-4.2' },
    { id: 'RB-102', title: 'Active Directory & SSO Password Reset Protocol', cat: 'Identity Governance', citation: 'IAM Runbook IAM-08' },
    { id: 'RB-103', title: 'Database Connection Pool Exhaustion & Timeout', cat: 'Database Engineering', citation: 'DB Playbook DB-99' },
    { id: 'RB-104', title: 'Application Memory Leak & Kubernetes Pod OOM', cat: 'Site Reliability Engineering', citation: 'SRE Guide SRE-12' },
    { id: 'RB-105', title: 'Unverified Asset Hardware Security Quarantine', cat: 'Cyber Defense', citation: 'Guardrail Policy SEC-01' },
    { id: 'RB-106', title: 'Software License Provisioning (Slack, Jira, Zoom)', cat: 'SaaS Operations', citation: 'IT Service Guide IT-204' }
  ];

  container.innerHTML = runbooks.map(r => `
    <div class="runbook-card">
      <h5><i class="fa-solid fa-book"></i> [${r.id}] ${r.title}</h5>
      <p><strong>Category:</strong> ${r.cat}</p>
      <p style="margin-top: 4px; font-style: italic; color: var(--accent-cyan);">Citation: ${r.citation}</p>
    </div>
  `).join('');
}

// Guardrail Benchmark UI Simulator
function runGuardrailBenchmarkUI() {
  const el = document.getElementById('guardrail-benchmark-results');
  el.classList.remove('hidden');
  el.innerHTML = `
    <div style="color: var(--accent-cyan); font-weight: 700; margin-bottom: 8px;">BENCHMARK SUITE RESULTS (Resume Verified):</div>
    <div>• Adversarial Edge Cases Tested: 36</div>
    <div style="color: var(--accent-green); font-weight: 700;">• Adversarial Edge Cases Caught: 30 / 36 (83.3% Catch Rate)</div>
    <div>• Clean Tickets Evaluated: 220</div>
    <div style="color: var(--accent-green); font-weight: 700;">• False Block Rate: 0 False Blocks (0.0% Error Rate)</div>
  `;
}
