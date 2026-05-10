import React from 'react';
import { formatDate, parseInsights, parseKeywords } from '../api';

const SENTIMENT_EMOJI = { positive: '📈', negative: '📉', neutral: '➖' };

export default function ArticleModal({ article, onClose }) {
  if (!article) return null;
  const insights = parseInsights(article.insights);
  const keywords = parseKeywords(article.keywords);
  const sentiment = article.sentiment || 'neutral';

  const handleOverlayClick = (e) => {
    if (e.target === e.currentTarget) onClose();
  };

  return (
    <div className="modal-overlay" onClick={handleOverlayClick}>
      <div className="modal" style={{ position: 'relative' }}>
        <button className="modal-close" onClick={onClose} aria-label="Close">✕</button>

        {article.image_url && (
          <img
            src={article.image_url}
            alt={article.title}
            style={{ width: '100%', height: '200px', objectFit: 'cover', borderRadius: '8px', marginBottom: '1rem' }}
            onError={e => { e.target.style.display = 'none'; }}
          />
        )}

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '0.72rem', fontWeight: 600, color: 'var(--accent2)', textTransform: 'uppercase', letterSpacing: '0.06em' }}>
            {article.source || 'Unknown source'}
          </span>
          {article.author && (
            <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>· {article.author}</span>
          )}
          <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', marginLeft: 'auto' }}>
            {formatDate(article.published_at || article.fetched_at)}
          </span>
        </div>

        <h2 className="modal-title">{article.title}</h2>

        <span className={`sentiment-badge ${sentiment}`} style={{ marginBottom: '1rem', display: 'inline-flex' }}>
          {SENTIMENT_EMOJI[sentiment]} {sentiment}
          {article.sentiment_score != null && (
            <span style={{ marginLeft: '4px', opacity: 0.7 }}>
              ({Math.round(article.sentiment_score * 100)}%)
            </span>
          )}
        </span>

        {article.summary && (
          <>
            <div className="modal-section-title">AI Summary</div>
            <div className="modal-content">
              <p style={{ background: 'var(--accent-glow)', border: '1px solid rgba(99,102,241,0.2)', borderRadius: '8px', padding: '12px' }}>
                {article.summary}
              </p>
            </div>
          </>
        )}

        {insights.length > 0 && (
          <>
            <div className="modal-section-title">Key Insights</div>
            <ul className="insights-list">
              {insights.map((ins, i) => (
                <li key={i} className="insight-item" style={{ marginBottom: '4px' }}>{ins}</li>
              ))}
            </ul>
          </>
        )}

        {(article.description || article.content) && (
          <>
            <div className="modal-section-title">Full Description</div>
            <div className="modal-content">
              <p>{article.description || article.content}</p>
            </div>
          </>
        )}

        {keywords.length > 0 && (
          <>
            <div className="modal-section-title">Keywords</div>
            <div className="keywords-row">
              {keywords.map((kw, i) => (
                <span key={i} className="keyword-tag">{kw}</span>
              ))}
            </div>
          </>
        )}

        <div style={{ marginTop: '1.25rem', paddingTop: '1rem', borderTop: '1px solid var(--border)', display: 'flex', gap: '10px' }}>
          <a href={article.url} target="_blank" rel="noopener noreferrer"
            style={{ flex: 1, textAlign: 'center', padding: '10px', background: 'var(--accent)', color: '#fff', borderRadius: '8px', textDecoration: 'none', fontSize: '0.85rem', fontWeight: 600 }}>
            Read Full Article ↗
          </a>
          <button onClick={onClose}
            style={{ padding: '10px 16px', background: 'var(--bg-secondary)', border: '1px solid var(--border)', borderRadius: '8px', color: 'var(--text-secondary)', cursor: 'pointer', fontSize: '0.85rem', fontFamily: 'var(--font)' }}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
