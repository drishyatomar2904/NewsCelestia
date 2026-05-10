import React, { useState } from 'react';
import { formatDate, parseInsights, parseKeywords } from '../api';

const SENTIMENT_EMOJI = { positive: '📈', negative: '📉', neutral: '➖' };
const CATEGORY_EMOJI = { technology: '💻', business: '💼', science: '🔬', world: '🌍', politics: '🏛️', health: '🏥', sports: '⚽', entertainment: '🎬' };

function getCategoryEmoji(category) {
  if (!category) return '📰';
  const lower = category.toLowerCase();
  for (const [key, emoji] of Object.entries(CATEGORY_EMOJI)) {
    if (lower.includes(key)) return emoji;
  }
  return '📰';
}

export default function ArticleCard({ article, onClick }) {
  const [imgError, setImgError] = useState(false);
  const insights = parseInsights(article.insights);
  const keywords = parseKeywords(article.keywords);
  const sentiment = article.sentiment || 'neutral';

  return (
    <div className="article-card" onClick={() => onClick(article)} role="button" tabIndex={0}
      onKeyDown={e => e.key === 'Enter' && onClick(article)}>
      
      <div className="article-image-wrap">
        {article.image_url && !imgError ? (
          <img
            className="article-image"
            src={article.image_url}
            alt={article.title}
            onError={() => setImgError(true)}
          />
        ) : (
          <div className="article-image-placeholder">
            {getCategoryEmoji(article.category)}
          </div>
        )}
        
        {/* Floating Sentiment Badge */}
        <div className={`sentiment-badge floating ${sentiment}`}>
          {SENTIMENT_EMOJI[sentiment]} {sentiment}
        </div>
      </div>

      <div className="article-body">
        <div className="article-meta">
          <span className="article-source">
            {article.source ? (article.source.length > 20 ? article.source.substring(0, 20) + '...' : article.source) : 'Global News'}
          </span>
          <span className="article-date">{formatDate(article.published_at || article.fetched_at)}</span>
        </div>

        <h2 className="article-title">{article.title}</h2>

        <p className="article-summary">
          {article.summary || article.description || "No summary available for this article."}
        </p>

        {insights.length > 0 && (
          <div className="insights-section">
            <div className="insights-label">Key Insights</div>
            <ul className="insights-list">
              {insights.slice(0, 2).map((ins, i) => (
                <li key={i} className="insight-item">{ins.length > 80 ? ins.substring(0, 80) + '...' : ins}</li>
              ))}
            </ul>
          </div>
        )}

        <div className="article-footer">
          {keywords.length > 0 ? (
            <div className="keywords-row">
              {keywords.slice(0, 3).map((kw, i) => (
                <span key={i} className="keyword-tag">{kw}</span>
              ))}
            </div>
          ) : <div />}
          
          <span className="article-link">
            Read <span className="arrow">→</span>
          </span>
        </div>
      </div>
    </div>
  );
}