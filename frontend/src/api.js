const API_BASE = 'http://localhost:8000';

export const api = {
  async getArticles(params = {}) {
    const q = new URLSearchParams();
    if (params.page) q.set('page', params.page);
    if (params.page_size) q.set('page_size', params.page_size);
    if (params.search) q.set('search', params.search);
    if (params.sentiment) q.set('sentiment', params.sentiment);
    if (params.category) q.set('category', params.category);
    if (params.source) q.set('source', params.source);
    if (params.sort_by) q.set('sort_by', params.sort_by);
    if (params.sort_order) q.set('sort_order', params.sort_order);
    const res = await fetch(`${API_BASE}/articles?${q}`);
    if (!res.ok) throw new Error('Failed to fetch articles');
    return res.json();
  },

  async getStats() {
    const res = await fetch(`${API_BASE}/stats`);
    if (!res.ok) throw new Error('Failed to fetch stats');
    return res.json();
  },

  async getFilters() {
    const res = await fetch(`${API_BASE}/filters`);
    if (!res.ok) throw new Error('Failed to fetch filters');
    return res.json();
  },

  async triggerFetch(maxArticles = 100) {
    const res = await fetch(`${API_BASE}/fetch?max_articles=${maxArticles}`, { method: 'POST' });
    if (!res.ok) throw new Error('Failed to trigger fetch');
    return res.json();
  },

  async getPipelineStatus() {
    const res = await fetch(`${API_BASE}/fetch/status`);
    if (!res.ok) throw new Error('Failed to get status');
    return res.json();
  },
};

export function formatDate(dateStr) {
  if (!dateStr) return '';
  try {
    return new Date(dateStr).toLocaleDateString('en-US', {
      month: 'short', day: 'numeric', year: 'numeric',
    });
  } catch { return ''; }
}

export function parseInsights(insightsStr) {
  if (!insightsStr) return [];
  try { return JSON.parse(insightsStr); } catch { return []; }
}

export function parseKeywords(keywordsStr) {
  if (!keywordsStr) return [];
  try { return JSON.parse(keywordsStr); } catch { return []; }
}
