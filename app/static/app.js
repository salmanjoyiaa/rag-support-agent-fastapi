const state = {
  lastQuestion: "",
  lastAnswer: "",
  lastSources: [],
  dashboardDocuments: [],
  libraryQuery: "",
};

const serviceStatus = document.getElementById('service-status');
const uploadForm = document.getElementById('upload-form');
const chatForm = document.getElementById('chat-form');
const feedbackForm = document.getElementById('feedback-form');
const uploadResult = document.getElementById('upload-result');
const uploadHint = document.getElementById('upload-hint');
const answerText = document.getElementById('answer-text');
const chatStatus = document.getElementById('chat-status');
const sourcesList = document.getElementById('sources-list');
const sourceCount = document.getElementById('source-count');
const feedbackHint = document.getElementById('feedback-hint');
const metricDocuments = document.getElementById('metric-documents');
const metricChunks = document.getElementById('metric-chunks');
const metricFeedback = document.getElementById('metric-feedback');
const avgRating = document.getElementById('avg-rating');
const timelineSummary = document.getElementById('timeline-summary');
const feedbackTrendBars = document.getElementById('feedback-trend-bars');
const sourceUsageList = document.getElementById('source-usage-list');
const librarySearch = document.getElementById('library-search');
const documentLibrary = document.getElementById('document-library');
const coverageBars = document.getElementById('coverage-bars');

async function loadHealth() {
  try {
    const response = await fetch('/health');
    const data = await response.json();
    if (response.ok) {
      serviceStatus.textContent = `Healthy • ${data.vector_store}`;
      serviceStatus.style.borderColor = 'rgba(52, 211, 153, 0.35)';
      serviceStatus.style.background = 'rgba(52, 211, 153, 0.12)';
    } else {
      serviceStatus.textContent = 'Service degraded';
    }
  } catch (error) {
    serviceStatus.textContent = 'Offline';
  }
}

async function loadDashboard() {
  try {
    const response = await fetch('/api/v1/dashboard');
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || 'Failed to load dashboard');

    metricDocuments.textContent = data.stats.document_count;
    metricChunks.textContent = data.stats.chunk_count;
    metricFeedback.textContent = data.stats.feedback_count;
    avgRating.textContent = data.stats.average_rating === null
      ? 'No ratings yet'
      : `Average rating ${data.stats.average_rating.toFixed(2)}/5`;
    timelineSummary.textContent = `${sumCounts(data.analytics?.feedback_timeline || [])} submissions`;
    renderCoverageBars(data.stats);
    renderFeedbackTrend(data.analytics.feedback_timeline || []);
    renderSourceUsage(data.analytics.source_usage || []);
    state.dashboardDocuments = data.documents || [];
    renderLibrary();
  } catch (error) {
    metricDocuments.textContent = '—';
    metricChunks.textContent = '—';
    metricFeedback.textContent = '—';
    avgRating.textContent = 'Dashboard unavailable';
    documentLibrary.innerHTML = `<p class="empty-state">${error.message}</p>`;
    feedbackTrendBars.innerHTML = '<p class="empty-state">Analytics unavailable</p>';
    sourceUsageList.innerHTML = '<p class="empty-state">Analytics unavailable</p>';
  }
}

librarySearch?.addEventListener('input', () => {
  state.libraryQuery = librarySearch.value.trim().toLowerCase();
  renderLibrary();
});

uploadForm?.addEventListener('submit', async (event) => {
  event.preventDefault();
  const fileInput = document.getElementById('document-file');
  const file = fileInput.files[0];

  if (!file) {
    uploadHint.textContent = 'Choose a PDF or text file first.';
    return;
  }

  uploadHint.textContent = 'Uploading and indexing...';
  uploadResult.querySelector('p').textContent = 'Working on it...';

  const formData = new FormData();
  formData.append('file', file);

  try {
    const response = await fetch('/api/v1/documents/upload', { method: 'POST', body: formData });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || 'Upload failed');

    uploadResult.innerHTML = `
      <span class="result-label">Latest upload</span>
      <p><strong>${data.filename}</strong> indexed successfully.</p>
      <p>${data.chunks_indexed} chunks stored. Document ID: <code>${data.document_id}</code></p>
    `;
    uploadHint.textContent = 'Document indexed successfully.';
    await loadDashboard();
  } catch (error) {
    uploadResult.innerHTML = `<span class="result-label">Upload error</span><p>${error.message}</p>`;
    uploadHint.textContent = 'Upload failed.';
  }
});

chatForm?.addEventListener('submit', async (event) => {
  event.preventDefault();
  const question = document.getElementById('question').value.trim();
  const topK = Number(document.getElementById('top-k').value || 3);

  if (!question) {
    chatStatus.textContent = 'Enter a question';
    return;
  }

  chatStatus.textContent = 'Thinking...';
  answerText.textContent = 'Retrieving the best sources...';
  sourcesList.innerHTML = '<p class="empty-state">Searching the knowledge base...</p>';

  try {
    const response = await fetch('/api/v1/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, top_k: topK }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || 'Chat request failed');

    state.lastQuestion = question;
    state.lastAnswer = data.answer;
    state.lastSources = data.sources || [];

    answerText.textContent = data.answer;
    chatStatus.textContent = 'Answered';
    renderSources(state.lastSources);
  } catch (error) {
    chatStatus.textContent = 'Error';
    answerText.textContent = error.message;
    sourcesList.innerHTML = `<p class="empty-state">${error.message}</p>`;
  }
});

feedbackForm?.addEventListener('submit', async (event) => {
  event.preventDefault();

  if (!state.lastQuestion || !state.lastAnswer) {
    feedbackHint.textContent = 'Ask a question before submitting feedback.';
    return;
  }

  feedbackHint.textContent = 'Submitting feedback...';
  const payload = {
    question: state.lastQuestion,
    answer: state.lastAnswer,
    rating: Number(document.getElementById('rating').value),
    comment: document.getElementById('comment').value.trim() || null,
    sources: state.lastSources,
  };

  try {
    const response = await fetch('/api/v1/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || 'Feedback submission failed');

    feedbackHint.textContent = `Feedback recorded at ${data.created_at}`;
    await loadDashboard();
  } catch (error) {
    feedbackHint.textContent = error.message;
  }
});

function renderSources(sources) {
  sourceCount.textContent = `${sources.length} source${sources.length === 1 ? '' : 's'}`;
  if (!sources.length) {
    sourcesList.innerHTML = '<p class="empty-state">No supporting chunks returned.</p>';
    return;
  }

  sourcesList.innerHTML = sources.map((source, index) => `
    <article class="source-chip">
      <strong>Source ${index + 1} • ${source.metadata.filename || 'unknown'}</strong>
      <div>${escapeHtml(source.content)}</div>
      <code>Score ${(source.score ?? 0).toFixed(3)} • Chunk ${source.metadata.chunk_index ?? 'n/a'}</code>
    </article>
  `).join('');
}

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function renderLibrary(documents) {
  const items = documents || state.dashboardDocuments || [];
  const query = state.libraryQuery || '';
  const filtered = query
    ? items.filter((document) => {
        const haystack = `${document.filename} ${document.document_id}`.toLowerCase();
        return haystack.includes(query);
      })
    : items;

  if (!filtered.length) {
    documentLibrary.innerHTML = query
      ? '<p class="empty-state">No documents match your search.</p>'
      : '<p class="empty-state">No documents uploaded yet.</p>';
    return;
  }

  documentLibrary.innerHTML = filtered.map((document) => `
    <article class="library-item">
      <div class="library-item-header">
        <strong>${escapeHtml(document.filename)}</strong>
        <span class="status-pill status-pill-soft">${escapeHtml(document.document_id.slice(0, 8))}</span>
      </div>
      <div class="library-meta">Uploaded ${formatRelative(document.uploaded_at)} • ${formatBytes(document.size_bytes)}</div>
    </article>
  `).join('');
}

function renderFeedbackTrend(points) {
  if (!points.length) {
    feedbackTrendBars.innerHTML = '<p class="empty-state">No feedback history yet.</p>';
    return;
  }

  const maxValue = Math.max(...points.map((point) => point.count), 1);
  feedbackTrendBars.innerHTML = points.map((point) => {
    const percent = Math.max(12, Math.round((point.count / maxValue) * 100));
    return `<span title="${point.date}: ${point.count}" style="height: ${percent}%"></span>`;
  }).join('');
}

function renderSourceUsage(items) {
  if (!items.length) {
    sourceUsageList.innerHTML = '<p class="empty-state">No feedback sources yet.</p>';
    return;
  }

  const maxValue = Math.max(...items.map((item) => item.count), 1);
  sourceUsageList.innerHTML = items.map((item) => {
    const width = Math.max(18, Math.round((item.count / maxValue) * 100));
    return `
      <article class="usage-item">
        <div class="usage-item-header">
          <strong>${escapeHtml(item.filename)}</strong>
          <span class="usage-count">${item.count}</span>
        </div>
        <div class="usage-bar"><span style="width: ${width}%"></span></div>
      </article>
    `;
  }).join('');
}

function sumCounts(points) {
  return points.reduce((total, point) => total + Number(point.count || 0), 0);
}

function renderCoverageBars(stats) {
  const values = [stats.document_count, stats.chunk_count, stats.feedback_count || 0];
  const maxValue = Math.max(...values, 1);
  coverageBars.innerHTML = [
    { label: 'Docs', value: values[0] },
    { label: 'Chunks', value: values[1] },
    { label: 'Feedback', value: values[2] },
  ].map((item) => {
    const percent = Math.max(12, Math.round((item.value / maxValue) * 100));
    return `<span title="${item.label}: ${item.value}" style="height: ${percent}%"></span>`;
  }).join('');
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  const units = ['KB', 'MB', 'GB'];
  let value = bytes / 1024;
  let unitIndex = 0;
  while (value >= 1024 && unitIndex < units.length - 1) {
    value /= 1024;
    unitIndex += 1;
  }
  return `${value.toFixed(value >= 10 ? 0 : 1)} ${units[unitIndex]}`;
}

function formatRelative(isoString) {
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return 'recently';
  const diffMs = Date.now() - date.getTime();
  const diffMinutes = Math.max(1, Math.round(diffMs / 60000));
  if (diffMinutes < 60) return `${diffMinutes} minute${diffMinutes === 1 ? '' : 's'} ago`;
  const diffHours = Math.round(diffMinutes / 60);
  if (diffHours < 24) return `${diffHours} hour${diffHours === 1 ? '' : 's'} ago`;
  const diffDays = Math.round(diffHours / 24);
  return `${diffDays} day${diffDays === 1 ? '' : 's'} ago`;
}

loadHealth();
loadDashboard();
