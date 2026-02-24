import React, { useState, useEffect, useCallback } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Badge } from '../ui/badge';
import { Button } from '../ui/button';
import { 
  Newspaper, RefreshCw, ExternalLink, Clock, 
  BarChart3, Briefcase, Film, Music, Globe, Cpu,
  ChevronRight, Filter
} from 'lucide-react';
import './MusicNewsWidget.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const CATEGORY_ICONS = {
  charts: BarChart3,
  business: Briefcase,
  entertainment: Film,
  reviews: Music,
  industry: Globe,
  tech: Cpu
};

const CATEGORY_LABELS = {
  charts: 'Charts',
  business: 'Business',
  entertainment: 'Entertainment',
  reviews: 'Reviews',
  industry: 'Industry',
  tech: 'Tech'
};

function MusicNewsWidget({ compact = false, maxItems = 6 }) {
  const [news, setNews] = useState([]);
  const [sources, setSources] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedCategory, setSelectedCategory] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);

  const getAuthHeaders = useCallback(() => {
    const token = localStorage.getItem('labelos_token');
    return {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    };
  }, []);

  const fetchNews = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ limit: maxItems.toString() });
      if (selectedCategory) {
        params.append('category', selectedCategory);
      }
      
      const res = await fetch(`${API_URL}/api/news/feed?${params}`, {
        headers: getAuthHeaders()
      });
      
      if (!res.ok) throw new Error('Erreur lors du chargement des actualités');
      
      const data = await res.json();
      setNews(data.items || []);
      setSources(data.sources || []);
      setLastUpdated(new Date(data.last_updated));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [getAuthHeaders, maxItems, selectedCategory]);

  useEffect(() => {
    fetchNews();
    // Auto-refresh every 5 minutes
    const interval = setInterval(fetchNews, 300000);
    return () => clearInterval(interval);
  }, [fetchNews]);

  const formatTimeAgo = (dateStr) => {
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return "À l'instant";
    if (diffMins < 60) return `Il y a ${diffMins} min`;
    if (diffHours < 24) return `Il y a ${diffHours}h`;
    if (diffDays < 7) return `Il y a ${diffDays}j`;
    return date.toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' });
  };

  const categories = [...new Set(sources.map(s => s.category))];

  if (compact) {
    return (
      <Card className="music-news-widget music-news-widget--compact" data-testid="music-news-widget">
        <CardHeader className="music-news-widget__header">
          <CardTitle className="music-news-widget__title">
            <Newspaper className="w-5 h-5 text-rose-500" />
            Actualités Musique
          </CardTitle>
          <Button 
            variant="ghost" 
            size="sm" 
            onClick={fetchNews}
            disabled={loading}
            className="music-news-widget__refresh"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </Button>
        </CardHeader>
        <CardContent className="music-news-widget__content">
          {error ? (
            <div className="music-news-widget__error">{error}</div>
          ) : (
            <div className="music-news-widget__list music-news-widget__list--compact">
              {news.slice(0, 4).map((item) => (
                <a 
                  key={item.id}
                  href={item.link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="news-item news-item--compact"
                >
                  <div 
                    className="news-item__source-dot"
                    style={{ backgroundColor: item.color }}
                  />
                  <span className="news-item__title">{item.title}</span>
                  <ExternalLink className="w-3 h-3 news-item__link-icon" />
                </a>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="music-news-widget" data-testid="music-news-widget">
      <CardHeader className="music-news-widget__header">
        <div className="music-news-widget__header-left">
          <CardTitle className="music-news-widget__title">
            <Newspaper className="w-5 h-5 text-rose-500" />
            Actualités Industrie Musicale
          </CardTitle>
          {lastUpdated && (
            <span className="music-news-widget__updated">
              <Clock className="w-3 h-3" />
              Mis à jour {formatTimeAgo(lastUpdated.toISOString())}
            </span>
          )}
        </div>
        <div className="music-news-widget__actions">
          <Button 
            variant="ghost" 
            size="sm" 
            onClick={fetchNews}
            disabled={loading}
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </Button>
        </div>
      </CardHeader>

      {/* Category Filters */}
      <div className="music-news-widget__filters">
        <Button
          variant={selectedCategory === null ? "default" : "ghost"}
          size="sm"
          onClick={() => setSelectedCategory(null)}
          className="filter-btn"
        >
          Tout
        </Button>
        {categories.map(cat => {
          const Icon = CATEGORY_ICONS[cat] || Filter;
          return (
            <Button
              key={cat}
              variant={selectedCategory === cat ? "default" : "ghost"}
              size="sm"
              onClick={() => setSelectedCategory(cat)}
              className="filter-btn"
            >
              <Icon className="w-3 h-3 mr-1" />
              {CATEGORY_LABELS[cat] || cat}
            </Button>
          );
        })}
      </div>

      <CardContent className="music-news-widget__content">
        {error ? (
          <div className="music-news-widget__error">
            <span>{error}</span>
            <Button variant="outline" size="sm" onClick={fetchNews}>
              Réessayer
            </Button>
          </div>
        ) : loading && news.length === 0 ? (
          <div className="music-news-widget__loading">
            <RefreshCw className="w-6 h-6 animate-spin" />
            <span>Chargement des actualités...</span>
          </div>
        ) : news.length === 0 ? (
          <div className="music-news-widget__empty">
            <Newspaper className="w-8 h-8" />
            <span>Aucune actualité disponible</span>
          </div>
        ) : (
          <div className="music-news-widget__list">
            {news.map((item) => {
              const CategoryIcon = CATEGORY_ICONS[item.category] || Newspaper;
              return (
                <a
                  key={item.id}
                  href={item.link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="news-item"
                  data-testid={`news-item-${item.id}`}
                >
                  {item.image_url && (
                    <div className="news-item__image">
                      <img 
                        src={item.image_url} 
                        alt="" 
                        onError={(e) => e.target.style.display = 'none'}
                      />
                    </div>
                  )}
                  <div className="news-item__content">
                    <div className="news-item__meta">
                      <Badge 
                        className="news-item__source-badge"
                        style={{ 
                          backgroundColor: `${item.color}20`,
                          color: item.color,
                          borderColor: `${item.color}40`
                        }}
                      >
                        <CategoryIcon className="w-3 h-3 mr-1" />
                        {item.source_name}
                      </Badge>
                      <span className="news-item__time">
                        <Clock className="w-3 h-3" />
                        {formatTimeAgo(item.pub_date)}
                      </span>
                    </div>
                    <h4 className="news-item__title">{item.title}</h4>
                    {item.description && (
                      <p className="news-item__description">{item.description}</p>
                    )}
                    <span className="news-item__read-more">
                      Lire l'article <ChevronRight className="w-4 h-4" />
                    </span>
                  </div>
                </a>
              );
            })}
          </div>
        )}
      </CardContent>

      {/* Source Attribution */}
      <div className="music-news-widget__sources">
        <span>Sources:</span>
        {sources.slice(0, 5).map(source => (
          <span 
            key={source.key}
            className="source-tag"
            style={{ color: source.color }}
          >
            {source.name}
          </span>
        ))}
      </div>
    </Card>
  );
}

export default MusicNewsWidget;
