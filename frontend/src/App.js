import React, { useState, useEffect, useCallback, useRef } from 'react';
import './index.css';
import { api } from './api';
import ArticleCard from './components/ArticleCard';
import ArticleModal from './components/ArticleModal';

const SENTIMENTS = ['positive', 'negative', 'neutral'];
const SORT_OPTIONS = [
  { value: 'published_at', label: 'Latest First' },
  { value: 'fetched_at', label: 'Recently Added' },
  { value: 'sentiment_score', label: 'Confidence' },
];

function SkeletonGrid() {
  return (
    <div className="skeleton-grid">
      {Array.from({ length: 9 }).map((_, i) => (
        <div key={i} className="skeleton-card">
          <div className="skeleton-img" />
          <div className="skeleton-body">
            <div className="skeleton-line" style={{ width: '40%', height: '10px' }} />
            <div className="skeleton-line" style={{ width: '90%' }} />
            <div className="skeleton-line" style={{ width: '75%' }} />
            <div className="skeleton-line" style={{ width: '60%', height: '10px' }} />
          </div>
        </div>
      ))}
    </div>
  );
}

export default function App() {
  // Data state
  const [articles, setArticles] = useState([]);
  const [stats, setStats] = useState(null);
  const [filters, setFilters] = useState({ sources: [], categories: [] });
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);

  // UI state
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [sentiment, setSentiment] = useState('');
  const [category, setCategory] = useState('');
  const [source, setSource] = useState('');
  const [sortBy, setSortBy] = useState('published_at');
  const [selectedArticle, setSelectedArticle] = useState(null);
  const [toast, setToast] = useState('');
  const [pipelineRunning, setPipelineRunning] = useState(false);

  const searchTimer = useRef(null);
  const pollTimer = useRef(null);

  // Debounce search
  useEffect(() => {
    clearTimeout(searchTimer.current);
    searchTimer.current = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 400);
    return () => clearTimeout(searchTimer.current);
  }, [search]);

  // Load articles
  const loadArticles = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.getArticles({
        page, page_size: 12,
        search: debouncedSearch,
        sentiment, category, source,
        sort_by: sortBy, sort_order: 'desc',
      });
      setArticles(data.articles);
      setTotal(data.total);
      setTotalPages(data.total_pages);
    } catch (err) {
      showToast('⚠️ Could not load articles. Is the backend running?');
    } finally {
      setLoading(false);
    }
  }, [page, debouncedSearch, sentiment, category, source, sortBy]);

  // Load stats + filters
  const loadMeta = useCallback(async () => {
    try {
      const [s, f] = await Promise.all([api.getStats(), api.getFilters()]);
      setStats(s);
      setFilters(f);
    } catch { /* stats are non-critical */ }
  }, []);

  useEffect(() => { loadArticles(); }, [loadArticles]);
  useEffect(() => { loadMeta(); }, [loadMeta]);

  // Poll pipeline status
  useEffect(() => {
    const poll = async () => {
      try {
        const status = await api.getPipelineStatus();
        const wasRunning = pipelineRunning;
        setPipelineRunning(status.running);
        if (wasRunning && !status.running) {
          showToast('✅ News pipeline complete!');
          loadArticles();
          loadMeta();
        }
      } catch { }
    };
    pollTimer.current = setInterval(poll, 4000);
    return () => clearInterval(pollTimer.current);
  }, [pipelineRunning, loadArticles, loadMeta]);

  function showToast(msg) {
    setToast(msg);
    setTimeout(() => setToast(''), 4000);
  }

  async function handleFetch() {
    try {
      await api.triggerFetch(100);
      setPipelineRunning(true);
      showToast('🔄 Fetching news & running AI pipeline…');
    } catch {
      showToast('⚠️ Failed to start pipeline');
    }
  }

  function resetFilters() {
    setSearch(''); setSentiment(''); setCategory(''); setSource('');
    setSortBy('published_at'); setPage(1);
  }

  const sentimentTotal = stats
    ? Object.values(stats.sentiment_breakdown).reduce((a, b) => a + b, 0) || 1
    : 1;

  return (
    <>
      {/* ── Header ── */}
      <header className="header">
        <div className="header-brand">
          <img src="/logo.png" alt="NewsCelestia Logo" style={{ width: '40px', height: '40px', borderRadius: '12px', boxShadow: '0 0 25px var(--accent-glow)' }} />
          <span className="brand-name">NewsCelestia</span>
        </div>
        <div className="header-actions">
          <div className="pipeline-indicator">
            <div className={`pipeline-dot ${pipelineRunning ? 'active' : ''}`} />
            {pipelineRunning ? 'Processing…' : stats ? `${stats.total_articles} articles` : 'Ready'}
          </div>
          <button className="btn-fetch" onClick={handleFetch} disabled={pipelineRunning}>
            {pipelineRunning ? '⏳ Running…' : '⟳ Fetch News'}
          </button>
        </div>
      </header>

      {/* ── Layout ── */}
      <div className="layout">
        {/* ── Sidebar ── */}
        <aside className="sidebar">
          {/* Stats */}
          <div className="sidebar-section">
            <h3>Overview</h3>
            <div className="stat-card">
              <div className="stat-value">{stats?.total_articles ?? '—'}</div>
              <div className="stat-label">Total Articles</div>
            </div>
            <div className="stat-card">
              <div className="stat-value">{stats?.processed_articles ?? '—'}</div>
              <div className="stat-label">AI Processed</div>
            </div>
          </div>

          {/* Sentiment breakdown */}
          {stats?.sentiment_breakdown && (
            <div className="sidebar-section">
              <h3>Sentiment</h3>
              <div className="sentiment-bar-wrap">
                {SENTIMENTS.map(s => {
                  const count = stats.sentiment_breakdown[s] || 0;
                  const pct = Math.round((count / sentimentTotal) * 100);
                  return (
                    <div key={s} className="sentiment-row"
                      style={{ cursor: 'pointer' }}
                      onClick={() => { setSentiment(sentiment === s ? '' : s); setPage(1); }}>
                      <span className="sentiment-label" style={{ color: sentiment === s ? 'var(--text-primary)' : undefined }}>
                        {s}
                      </span>
                      <div className="sentiment-bar-bg">
                        <div className={`sentiment-bar-fill ${s}`} style={{ width: `${pct}%` }} />
                      </div>
                      <span className="sentiment-count">{count}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Category filter */}
          {filters.categories.length > 0 && (
            <div className="sidebar-section">
              <h3>Categories</h3>
              <div className="filter-pills">
                {filters.categories.slice(0, 12).map(cat => (
                  <button key={cat} className={`pill ${category === cat ? 'active' : ''}`}
                    onClick={() => { setCategory(category === cat ? '' : cat); setPage(1); }}>
                    {cat}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Source filter */}
          {filters.sources.length > 0 && (
            <div className="sidebar-section">
              <h3>Sources</h3>
              <div className="filter-pills">
                {filters.sources.slice(0, 10).map(src => (
                  <button key={src} className={`pill ${source === src ? 'active' : ''}`}
                    onClick={() => { setSource(source === src ? '' : src); setPage(1); }}>
                    {src}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Reset */}
          {(sentiment || category || source || debouncedSearch) && (
            <button onClick={resetFilters}
              style={{ marginTop: 'auto', padding: '8px', background: 'none', border: '1px solid var(--border)', borderRadius: '8px', color: 'var(--text-muted)', cursor: 'pointer', fontSize: '0.78rem', fontFamily: 'var(--font)' }}>
              ✕ Clear Filters
            </button>
          )}
        </aside>

        {/* ── Main Content ── */}
        <main className="main">
          {/* Search + Sort */}
          <div className="search-wrap">
            <div className="search-input-wrap">
              <span className="search-icon">🔍</span>
              <input
                id="search-input"
                className="search-input"
                type="text"
                placeholder="Search articles, topics, keywords…"
                value={search}
                onChange={e => setSearch(e.target.value)}
              />
            </div>
            <select className="sort-select" value={sortBy}
              onChange={e => { setSortBy(e.target.value); setPage(1); }}>
              {SORT_OPTIONS.map(o => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </div>

          {/* Sentiment quick-filter pills */}
          <div className="results-bar">
            <span className="results-count">
              {loading ? 'Loading…' : <><strong>{total}</strong> articles found</>}
            </span>
            <div className="sentiment-filter-row">
              {SENTIMENTS.map(s => (
                <button key={s} className={`pill ${sentiment === s ? 'active' : ''}`}
                  onClick={() => { setSentiment(sentiment === s ? '' : s); setPage(1); }}>
                  {s === 'positive' ? '📈' : s === 'negative' ? '📉' : '➖'} {s}
                </button>
              ))}
            </div>
          </div>

          {/* Article grid */}
          {loading ? (
            <SkeletonGrid />
          ) : articles.length === 0 ? (
            <div className="empty-state">
              <div className="empty-icon">📭</div>
              <h3>No articles found</h3>
              <p>Try adjusting your search or filters, or click <strong>Fetch News</strong> to load articles.</p>
            </div>
          ) : (
            <div className="article-grid">
              {articles.map(article => (
                <ArticleCard key={article.id} article={article} onClick={setSelectedArticle} />
              ))}
            </div>
          )}

          {/* Pagination */}
          {totalPages > 1 && !loading && (
            <div className="pagination">
              <button className="page-btn" onClick={() => setPage(p => p - 1)} disabled={page === 1}>
                ← Prev
              </button>
              {Array.from({ length: Math.min(totalPages, 7) }, (_, i) => {
                const p = totalPages <= 7 ? i + 1
                  : page <= 4 ? i + 1
                  : page >= totalPages - 3 ? totalPages - 6 + i
                  : page - 3 + i;
                return (
                  <button key={p} className={`page-btn ${p === page ? 'active' : ''}`}
                    onClick={() => setPage(p)}>
                    {p}
                  </button>
                );
              })}
              <button className="page-btn" onClick={() => setPage(p => p + 1)} disabled={page === totalPages}>
                Next →
              </button>
            </div>
          )}
        </main>
      </div>

      {/* ── Modal ── */}
      {selectedArticle && (
        <ArticleModal article={selectedArticle} onClose={() => setSelectedArticle(null)} />
      )}

      {/* ── Toast ── */}
      {toast && <div className="toast">{toast}</div>}
    </>
  );
}