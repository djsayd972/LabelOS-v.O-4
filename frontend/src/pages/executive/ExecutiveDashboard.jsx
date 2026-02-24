import React, { useState, useEffect, useCallback } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Input } from '../../components/ui/input';
import { Slider } from '../../components/ui/slider';
import {
  Brain, Shield, TrendingUp, AlertTriangle, Target,
  Activity, DollarSign, Users, Music2, Scale, Building2,
  RefreshCw, Play, History, ChevronRight, Zap, 
  BarChart3, LineChart, PieChart
} from 'lucide-react';
import './ExecutiveDashboard.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const CATEGORY_CONFIG = {
  financial: { icon: DollarSign, color: '#10b981', name: 'Finance' },
  operational: { icon: Activity, color: '#f59e0b', name: 'Opérations' },
  legal: { icon: Scale, color: '#8b5cf6', name: 'Juridique' },
  creative: { icon: Music2, color: '#ec4899', name: 'Créatif' },
  market: { icon: Building2, color: '#06b6d4', name: 'Marché' },
  human: { icon: Users, color: '#6366f1', name: 'Équipe' },
  contractual: { icon: Scale, color: '#8b5cf6', name: 'Contractuel' },
  compliance: { icon: Shield, color: '#ef4444', name: 'Conformité' }
};

const STATUS_STYLES = {
  excellent: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40',
  good: 'bg-green-500/20 text-green-400 border-green-500/40',
  normal: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/40',
  warning: 'bg-amber-500/20 text-amber-300 border-amber-500/40',
  critical: 'bg-red-500/20 text-red-400 border-red-500/40'
};

function ExecutiveDashboard() {
  const [activeTab, setActiveTab] = useState('overview');
  const [health, setHealth] = useState(null);
  const [risks, setRisks] = useState(null);
  const [simulation, setSimulation] = useState(null);
  const [loading, setLoading] = useState({});
  const [error, setError] = useState(null);
  
  // Simulation form state
  const [simType, setSimType] = useState('financial');
  const [simHorizon, setSimHorizon] = useState('12m');
  const [simName, setSimName] = useState('');
  const [simVariables, setSimVariables] = useState({});

  const getAuthHeaders = useCallback(() => {
    const token = localStorage.getItem('labelos_token');
    return {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    };
  }, []);

  // Fetch Executive Health
  const fetchHealth = useCallback(async () => {
    setLoading(prev => ({ ...prev, health: true }));
    try {
      const res = await fetch(`${API_URL}/api/executive/health`, {
        headers: getAuthHeaders()
      });
      const data = await res.json();
      setHealth(data);
    } catch (err) {
      setError('Erreur lors du chargement de la santé executive');
    } finally {
      setLoading(prev => ({ ...prev, health: false }));
    }
  }, [getAuthHeaders]);

  // Fetch Risk Assessment
  const fetchRisks = useCallback(async () => {
    setLoading(prev => ({ ...prev, risks: true }));
    try {
      const res = await fetch(`${API_URL}/api/risk/assess`, {
        headers: getAuthHeaders()
      });
      const data = await res.json();
      setRisks(data);
    } catch (err) {
      setError('Erreur lors de l\'évaluation des risques');
    } finally {
      setLoading(prev => ({ ...prev, risks: false }));
    }
  }, [getAuthHeaders]);

  useEffect(() => {
    let isMounted = true;
    
    const loadData = async () => {
      if (isMounted) {
        await fetchHealth();
        await fetchRisks();
      }
    };
    
    loadData();
    
    return () => {
      isMounted = false;
    };
  }, [fetchHealth, fetchRisks]);

  // Run Simulation
  const runSimulation = async () => {
    if (!simName.trim()) {
      setError('Veuillez nommer votre scénario');
      return;
    }
    
    setLoading(prev => ({ ...prev, simulation: true }));
    try {
      const res = await fetch(`${API_URL}/api/simulation/run`, {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify({
          name: simName,
          type: simType,
          horizon: simHorizon,
          variables: simVariables
        })
      });
      const data = await res.json();
      setSimulation(data);
    } catch (err) {
      setError('Erreur lors de la simulation');
    } finally {
      setLoading(prev => ({ ...prev, simulation: false }));
    }
  };

  const getScoreColor = (score) => {
    if (score >= 80) return '#10b981';
    if (score >= 60) return '#3b82f6';
    if (score >= 40) return '#f59e0b';
    return '#ef4444';
  };

  const getSeverityBadge = (severity) => {
    const styles = {
      critical: 'bg-red-600 text-white font-semibold',
      high: 'bg-orange-500 text-white font-semibold',
      medium: 'bg-amber-400 text-gray-900 font-semibold',
      low: 'bg-sky-500 text-white font-semibold'
    };
    return styles[severity] || styles.medium;
  };

  return (
    <div className="executive-dashboard" data-testid="executive-dashboard">
      <div className="executive-dashboard__header">
        <div className="executive-dashboard__title-group">
          <h1 className="executive-dashboard__title">
            <Target className="w-8 h-8 text-amber-600" />
            Stratégie & Risques
          </h1>
          <p className="executive-dashboard__subtitle">
            Contrôle stratégique • Analyse des risques • Simulation
          </p>
        </div>
        
        {health && (
          <div className="executive-dashboard__score-badge" data-testid="overall-score">
            <div 
              className="score-circle"
              style={{ 
                background: `conic-gradient(${getScoreColor(health.overall?.score)} ${health.overall?.score}%, transparent 0)`
              }}
            >
              <div className="score-inner">
                <span className="score-value">{health.overall?.score}</span>
                <span className="score-label">Score</span>
              </div>
            </div>
            <Badge className={STATUS_STYLES[health.overall?.status]}>
              {health.overall?.status?.toUpperCase()}
            </Badge>
          </div>
        )}
      </div>

      {error && (
        <div className="executive-dashboard__error">
          <AlertTriangle className="w-5 h-5" />
          {error}
          <button onClick={() => setError(null)}>×</button>
        </div>
      )}

      <Tabs value={activeTab} onValueChange={setActiveTab} className="executive-dashboard__tabs">
        <TabsList className="executive-dashboard__tabs-list">
          <TabsTrigger value="overview" data-testid="tab-overview">
            <Target className="w-4 h-4 mr-2" />
            Vue d'ensemble
          </TabsTrigger>
          <TabsTrigger value="risks" data-testid="tab-risks">
            <Shield className="w-4 h-4 mr-2" />
            Risques
          </TabsTrigger>
          <TabsTrigger value="simulation" data-testid="tab-simulation">
            <TrendingUp className="w-4 h-4 mr-2" />
            Simulation
          </TabsTrigger>
        </TabsList>

        {/* OVERVIEW TAB */}
        <TabsContent value="overview" className="executive-dashboard__tab-content">
          <div className="overview-grid">
            {/* Category Scores */}
            <Card className="overview-card category-scores">
              <CardHeader>
                <CardTitle className="flex items-center justify-between">
                  <span className="flex items-center gap-2">
                    <BarChart3 className="w-5 h-5 text-violet-500" />
                    Scores par Catégorie
                  </span>
                  <Button variant="ghost" size="sm" onClick={fetchHealth} disabled={loading.health}>
                    <RefreshCw className={`w-4 h-4 ${loading.health ? 'animate-spin' : ''}`} />
                  </Button>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="category-bars">
                  {health?.by_category && Object.entries(health.by_category).map(([cat, score]) => {
                    const config = CATEGORY_CONFIG[cat] || { icon: Activity, color: '#64748b', name: cat };
                    const Icon = config.icon;
                    return (
                      <div key={cat} className="category-bar-item">
                        <div className="category-bar-header">
                          <Icon className="w-4 h-4" style={{ color: config.color }} />
                          <span>{config.name}</span>
                          <span className="category-score">{score}</span>
                        </div>
                        <div className="category-bar-track">
                          <div 
                            className="category-bar-fill"
                            style={{ 
                              width: `${score}%`,
                              backgroundColor: config.color
                            }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </CardContent>
            </Card>

            {/* Alerts Summary */}
            <Card className="overview-card alerts-summary">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <AlertTriangle className="w-5 h-5 text-amber-500" />
                  Alertes Actives
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="alerts-counts">
                  <div className="alert-count critical">
                    <span className="count">{health?.alert_count?.critical || 0}</span>
                    <span className="label">Critiques</span>
                  </div>
                  <div className="alert-count warning">
                    <span className="count">{health?.alert_count?.warning || 0}</span>
                    <span className="label">Attention</span>
                  </div>
                  <div className="alert-count total">
                    <span className="count">{health?.alert_count?.total || 0}</span>
                    <span className="label">Total</span>
                  </div>
                </div>
                
                {health?.alerts?.slice(0, 5).map((alert, i) => (
                  <div key={i} className={`alert-item ${alert.severity}`}>
                    <span className="alert-name">{alert.metric_name}</span>
                    <span className="alert-value">{alert.value}</span>
                    <Badge className={getSeverityBadge(alert.severity)}>
                      {alert.severity}
                    </Badge>
                  </div>
                ))}
              </CardContent>
            </Card>

            {/* Top Metrics */}
            <Card className="overview-card metrics-grid">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Activity className="w-5 h-5 text-blue-500" />
                  Métriques Stratégiques
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="metrics-list">
                  {health?.metrics?.slice(0, 8).map((metric, i) => (
                    <div key={i} className={`metric-item ${STATUS_STYLES[metric.status]}`}>
                      <div className="metric-header">
                        <span className="metric-name">{metric.name}</span>
                        <Badge variant="outline">{metric.category}</Badge>
                      </div>
                      <div className="metric-value">{metric.formatted_value}</div>
                      <div className="metric-score-bar">
                        <div 
                          className="metric-score-fill"
                          style={{ width: `${metric.score}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* RISKS TAB */}
        <TabsContent value="risks" className="executive-dashboard__tab-content">
          <div className="risks-container">
            {/* Risk Summary */}
            <Card className="risk-summary-card">
              <CardHeader>
                <CardTitle className="flex items-center justify-between">
                  <span className="flex items-center gap-2">
                    <Shield className="w-5 h-5 text-red-500" />
                    Score de Risque Global
                  </span>
                  <Button variant="outline" size="sm" onClick={fetchRisks} disabled={loading.risks}>
                    <RefreshCw className={`w-4 h-4 mr-2 ${loading.risks ? 'animate-spin' : ''}`} />
                    Réévaluer
                  </Button>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="risk-score-display">
                  <div 
                    className="risk-gauge"
                    style={{
                      background: `conic-gradient(
                        #ef4444 0% ${risks?.risk_score || 0}%,
                        #1f2937 ${risks?.risk_score || 0}% 100%
                      )`
                    }}
                  >
                    <div className="risk-gauge-inner">
                      <span className="risk-score-value">{risks?.risk_score || 0}</span>
                      <span className="risk-score-label">/ 100</span>
                    </div>
                  </div>
                  <div className="risk-trend">
                    <span>Tendance: </span>
                    <Badge variant={risks?.trend === 'decreasing' ? 'success' : 'destructive'}>
                      {risks?.trend === 'decreasing' ? '↓ En baisse' : 
                       risks?.trend === 'increasing' ? '↑ En hausse' : '→ Stable'}
                    </Badge>
                  </div>
                </div>
                
                <div className="risk-breakdown">
                  <h4>Par Catégorie</h4>
                  <div className="risk-categories">
                    {risks?.by_category && Object.entries(risks.by_category).map(([cat, count]) => {
                      const config = CATEGORY_CONFIG[cat] || { icon: Shield, color: '#64748b', name: cat };
                      return (
                        <div key={cat} className="risk-category-chip">
                          <span style={{ color: config.color }}>{config.name}</span>
                          <Badge variant="outline">{count}</Badge>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Risk List */}
            <Card className="risk-list-card">
              <CardHeader>
                <CardTitle>Risques Détectés ({risks?.total_risks || 0})</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="risk-list">
                  {risks?.risks?.map((risk, i) => (
                    <div key={i} className={`risk-item severity-${risk.severity}`} data-testid={`risk-${risk.code}`}>
                      <div className="risk-item-header">
                        <Badge className={getSeverityBadge(risk.severity)}>
                          {risk.severity.toUpperCase()}
                        </Badge>
                        <span className="risk-category">{risk.category}</span>
                      </div>
                      <h4 className="risk-title">{risk.title}</h4>
                      <p className="risk-description">{risk.description}</p>
                      
                      {risk.details && Object.keys(risk.details).length > 0 && (
                        <div className="risk-details">
                          {Object.entries(risk.details).slice(0, 3).map(([key, value]) => (
                            <span key={key} className="risk-detail">
                              {key}: <strong>{typeof value === 'number' ? value.toLocaleString() : String(value)}</strong>
                            </span>
                          ))}
                        </div>
                      )}
                      
                      {risk.recommendations?.length > 0 && (
                        <div className="risk-recommendations">
                          <strong>Recommandations:</strong>
                          <ul>
                            {risk.recommendations.slice(0, 2).map((rec, j) => (
                              <li key={j}>{rec}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* SIMULATION TAB */}
        <TabsContent value="simulation" className="executive-dashboard__tab-content">
          <div className="simulation-container">
            {/* Simulation Form */}
            <Card className="simulation-form-card">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="w-5 h-5 text-emerald-500" />
                  Nouvelle Simulation
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="simulation-form">
                  <div className="form-group">
                    <label>Nom du scénario</label>
                    <Input
                      placeholder="Ex: Croissance Q1 2026"
                      value={simName}
                      onChange={(e) => setSimName(e.target.value)}
                      data-testid="sim-name-input"
                    />
                  </div>
                  
                  <div className="form-row">
                    <div className="form-group">
                      <label>Type de simulation</label>
                      <Select value={simType} onValueChange={setSimType}>
                        <SelectTrigger data-testid="sim-type-select">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="financial">💰 Financière</SelectItem>
                          <SelectItem value="release">🎵 Releases</SelectItem>
                          <SelectItem value="resource">👥 Ressources</SelectItem>
                          <SelectItem value="growth">📈 Croissance</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    
                    <div className="form-group">
                      <label>Horizon</label>
                      <Select value={simHorizon} onValueChange={setSimHorizon}>
                        <SelectTrigger data-testid="sim-horizon-select">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="3m">3 mois</SelectItem>
                          <SelectItem value="6m">6 mois</SelectItem>
                          <SelectItem value="12m">12 mois</SelectItem>
                          <SelectItem value="24m">24 mois</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                  </div>
                  
                  <div className="form-group">
                    <label>Variables (optionnel)</label>
                    <div className="variable-inputs">
                      <div className="variable-input">
                        <span>Croissance mensuelle (%)</span>
                        <Input
                          type="number"
                          placeholder="5"
                          onChange={(e) => setSimVariables(prev => ({
                            ...prev,
                            monthly_revenue_growth: parseFloat(e.target.value) || 5
                          }))}
                        />
                      </div>
                      <div className="variable-input">
                        <span>Dépenses mensuelles (€)</span>
                        <Input
                          type="number"
                          placeholder="10000"
                          onChange={(e) => setSimVariables(prev => ({
                            ...prev,
                            monthly_expenses: parseFloat(e.target.value) || 10000
                          }))}
                        />
                      </div>
                    </div>
                  </div>
                  
                  <Button 
                    onClick={runSimulation}
                    disabled={loading.simulation || !simName.trim()}
                    className="run-simulation-btn"
                    data-testid="run-simulation-btn"
                  >
                    {loading.simulation ? (
                      <RefreshCw className="w-4 h-4 animate-spin mr-2" />
                    ) : (
                      <Play className="w-4 h-4 mr-2" />
                    )}
                    Lancer la simulation
                  </Button>
                </div>
              </CardContent>
            </Card>

            {/* Simulation Results */}
            {simulation && (
              <Card className="simulation-results-card" data-testid="simulation-results">
                <CardHeader>
                  <CardTitle className="flex items-center justify-between">
                    <span>{simulation.scenario_name}</span>
                    <Badge variant="outline">{simulation.horizon}</Badge>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  {/* Summary */}
                  <div className="simulation-summary">
                    {Object.entries(simulation.summary || {}).slice(0, 6).map(([key, value]) => (
                      <div key={key} className="summary-item">
                        <span className="summary-label">{key.replace(/_/g, ' ')}</span>
                        <span className="summary-value">
                          {typeof value === 'number' ? value.toLocaleString() : value}
                          {key.includes('margin') || key.includes('rate') ? '%' : ''}
                          {key.includes('revenue') || key.includes('cost') || key.includes('profit') ? ' €' : ''}
                        </span>
                      </div>
                    ))}
                  </div>
                  
                  {/* Insights */}
                  {simulation.insights?.length > 0 && (
                    <div className="simulation-insights">
                      <h4>Insights</h4>
                      {simulation.insights.map((insight, i) => (
                        <div key={i} className="insight-item">{insight}</div>
                      ))}
                    </div>
                  )}
                  
                  {/* Recommendations */}
                  {simulation.recommendations?.length > 0 && (
                    <div className="simulation-recommendations">
                      <h4>Recommandations</h4>
                      <ul>
                        {simulation.recommendations.map((rec, i) => (
                          <li key={i}><ChevronRight className="w-4 h-4" /> {rec}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </CardContent>
              </Card>
            )}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}

export default ExecutiveDashboard;
