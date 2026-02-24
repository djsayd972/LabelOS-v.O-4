import React, { useState, useEffect, useCallback } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Textarea } from '../../components/ui/textarea';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../../components/ui/tabs';
import { 
  Brain, 
  BarChart3, 
  FileText, 
  RefreshCw, 
  Send, 
  AlertTriangle, 
  TrendingUp, 
  TrendingDown, 
  Minus,
  Download,
  Clock,
  Zap,
  Building2,
  Scale,
  Music2,
  Users,
  Sparkles
} from 'lucide-react';
import './AICockpit.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

const DEPARTMENT_ICONS = {
  finance: Building2,
  legal: Scale,
  ops: Zap,
  creative: Sparkles,
  artist: Music2,
  admin: Users,
  general: Brain
};

const DEPARTMENT_COLORS = {
  finance: '#10b981',
  legal: '#8b5cf6',
  ops: '#f59e0b',
  creative: '#ec4899',
  artist: '#06b6d4',
  admin: '#6366f1',
  general: '#64748b'
};

const STATUS_COLORS = {
  normal: 'bg-green-500/20 text-green-400 border-green-500/30',
  warning: 'bg-amber-500/20 text-amber-300 border-amber-500/30',
  critical: 'bg-red-500/20 text-red-400 border-red-500/30',
  excellent: 'bg-cyan-500/20 text-cyan-300 border-cyan-500/30'
};

function AICockpit() {
  const [activeTab, setActiveTab] = useState('orchestrator');
  const [departments, setDepartments] = useState([]);
  const [kpiDashboard, setKpiDashboard] = useState(null);
  const [reports, setReports] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState({});
  const [error, setError] = useState(null);
  
  // AI Orchestrator state
  const [aiMessage, setAiMessage] = useState('');
  const [selectedDepartment, setSelectedDepartment] = useState('general');
  const [selectedIntent, setSelectedIntent] = useState('chat');
  const [aiResponse, setAiResponse] = useState(null);
  const [aiHistory, setAiHistory] = useState([]);

  const getAuthHeaders = useCallback(() => {
    const token = localStorage.getItem('labelos_token');
    return {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    };
  }, []);

  // Fetch departments
  useEffect(() => {
    let isMounted = true;
    
    const fetchDepartments = async () => {
      try {
        const res = await fetch(`${API_URL}/api/ai/prompts/departments`, {
          headers: getAuthHeaders()
        });
        if (!isMounted) return;
        const data = await res.json();
        setDepartments(data.departments || []);
      } catch (err) {
        if (isMounted) console.error('Error fetching departments:', err);
      }
    };
    fetchDepartments();
    
    return () => {
      isMounted = false;
    };
  }, [getAuthHeaders]);

  // Fetch KPI Dashboard
  const fetchKPIDashboard = useCallback(async () => {
    setLoading(prev => ({ ...prev, kpi: true }));
    try {
      const res = await fetch(`${API_URL}/api/kpi/dashboard`, {
        headers: getAuthHeaders()
      });
      const data = await res.json();
      setKpiDashboard(data);
    } catch (err) {
      setError('Erreur lors du chargement des KPIs');
    } finally {
      setLoading(prev => ({ ...prev, kpi: false }));
    }
  }, [getAuthHeaders]);

  // Fetch Reports and Templates
  const fetchReports = useCallback(async () => {
    setLoading(prev => ({ ...prev, reports: true }));
    try {
      const [templatesRes, reportsRes] = await Promise.all([
        fetch(`${API_URL}/api/reports/templates`, { headers: getAuthHeaders() }),
        fetch(`${API_URL}/api/reports/generated?limit=10`, { headers: getAuthHeaders() })
      ]);
      
      const templatesData = await templatesRes.json();
      const reportsData = await reportsRes.json();
      
      setTemplates(templatesData.templates || []);
      setReports(reportsData.reports || []);
    } catch (err) {
      console.error('Error fetching reports:', err);
    } finally {
      setLoading(prev => ({ ...prev, reports: false }));
    }
  }, [getAuthHeaders]);

  useEffect(() => {
    let isMounted = true;
    
    const loadKPIs = async () => {
      setLoading(prev => ({ ...prev, kpi: true }));
      try {
        const res = await fetch(`${API_URL}/api/kpi/dashboard`, {
          headers: getAuthHeaders()
        });
        if (!isMounted) return;
        const data = await res.json();
        setKpiDashboard(data);
      } catch (err) {
        if (isMounted) setError('Erreur lors du chargement des KPIs');
      } finally {
        if (isMounted) setLoading(prev => ({ ...prev, kpi: false }));
      }
    };
    
    const loadReports = async () => {
      setLoading(prev => ({ ...prev, reports: true }));
      try {
        const [templatesRes, reportsRes] = await Promise.all([
          fetch(`${API_URL}/api/reports/templates`, { headers: getAuthHeaders() }),
          fetch(`${API_URL}/api/reports/generated?limit=10`, { headers: getAuthHeaders() })
        ]);
        
        if (!isMounted) return;
        
        const templatesData = await templatesRes.json();
        const reportsData = await reportsRes.json();
        
        setTemplates(templatesData.templates || []);
        setReports(reportsData.reports || []);
      } catch (err) {
        if (isMounted) console.error('Error fetching reports:', err);
      } finally {
        if (isMounted) setLoading(prev => ({ ...prev, reports: false }));
      }
    };
    
    loadKPIs();
    loadReports();
    
    return () => {
      isMounted = false;
    };
  }, [getAuthHeaders]);

  // AI Orchestrator submit
  const handleAISubmit = async () => {
    if (!aiMessage.trim()) return;
    
    setLoading(prev => ({ ...prev, ai: true }));
    setAiResponse(null);
    
    try {
      const res = await fetch(`${API_URL}/api/ai/orchestrator/process`, {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify({
          message: aiMessage,
          department: selectedDepartment,
          intent: selectedIntent
        })
      });
      
      const data = await res.json();
      setAiResponse(data);
      
      // Add to history
      setAiHistory(prev => [...prev, {
        message: aiMessage,
        department: selectedDepartment,
        intent: selectedIntent,
        response: data,
        timestamp: new Date().toISOString()
      }].slice(-10));
      
      setAiMessage('');
    } catch (err) {
      setError('Erreur lors de la requête AI');
    } finally {
      setLoading(prev => ({ ...prev, ai: false }));
    }
  };

  // Generate Report
  const handleGenerateReport = async (templateCode) => {
    setLoading(prev => ({ ...prev, [`report_${templateCode}`]: true }));
    try {
      const res = await fetch(`${API_URL}/api/reports/generate`, {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify({ template_code: templateCode })
      });
      
      const data = await res.json();
      if (data.report_id) {
        fetchReports();
      }
    } catch (err) {
      setError('Erreur lors de la génération du rapport');
    } finally {
      setLoading(prev => ({ ...prev, [`report_${templateCode}`]: false }));
    }
  };

  // Download Report
  const handleDownloadReport = async (reportId, format) => {
    try {
      const token = localStorage.getItem('labelos_token');
      window.open(`${API_URL}/api/reports/download/${reportId}?token=${token}`, '_blank');
    } catch (err) {
      setError('Erreur lors du téléchargement');
    }
  };

  const getTrendIcon = (trend) => {
    if (trend === 'up') return <TrendingUp className="w-4 h-4 text-green-500" />;
    if (trend === 'down') return <TrendingDown className="w-4 h-4 text-red-500" />;
    return <Minus className="w-4 h-4 text-gray-400" />;
  };

  return (
    <div className="ai-cockpit" data-testid="ai-cockpit">
      <div className="ai-cockpit__header">
        <div className="ai-cockpit__title-group">
          <h1 className="ai-cockpit__title">
            <Brain className="w-8 h-8" />
            Assistant IA
          </h1>
          <p className="ai-cockpit__subtitle">
            Orchestrateur IA, KPIs temps réel et génération de rapports
          </p>
        </div>
      </div>

      {error && (
        <div className="ai-cockpit__error" data-testid="ai-error">
          <AlertTriangle className="w-5 h-5" />
          {error}
          <button onClick={() => setError(null)}>×</button>
        </div>
      )}

      <Tabs value={activeTab} onValueChange={setActiveTab} className="ai-cockpit__tabs">
        <TabsList className="ai-cockpit__tabs-list">
          <TabsTrigger value="orchestrator" data-testid="tab-orchestrator">
            <Brain className="w-4 h-4 mr-2" />
            Orchestrateur IA
          </TabsTrigger>
          <TabsTrigger value="kpis" data-testid="tab-kpis">
            <BarChart3 className="w-4 h-4 mr-2" />
            Tableau KPIs
          </TabsTrigger>
          <TabsTrigger value="reports" data-testid="tab-reports">
            <FileText className="w-4 h-4 mr-2" />
            Rapports
          </TabsTrigger>
        </TabsList>

        {/* AI Orchestrator Tab */}
        <TabsContent value="orchestrator" className="ai-cockpit__tab-content">
          <div className="ai-orchestrator">
            <Card className="ai-orchestrator__input-card">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-violet-500" />
                  Assistant IA Contextuel
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="ai-orchestrator__controls">
                  <Select value={selectedDepartment} onValueChange={setSelectedDepartment}>
                    <SelectTrigger data-testid="select-department">
                      <SelectValue placeholder="Département" />
                    </SelectTrigger>
                    <SelectContent>
                      {departments.map(dept => {
                        const Icon = DEPARTMENT_ICONS[dept.department] || Brain;
                        return (
                          <SelectItem key={dept.department} value={dept.department}>
                            <div className="flex items-center gap-2">
                              <Icon className="w-4 h-4" style={{ color: DEPARTMENT_COLORS[dept.department] }} />
                              {dept.name_fr}
                            </div>
                          </SelectItem>
                        );
                      })}
                    </SelectContent>
                  </Select>

                  <Select value={selectedIntent} onValueChange={setSelectedIntent}>
                    <SelectTrigger data-testid="select-intent">
                      <SelectValue placeholder="Type de requête" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="chat">💬 Conversation</SelectItem>
                      <SelectItem value="analysis">📊 Analyse</SelectItem>
                      <SelectItem value="summary">📝 Résumé</SelectItem>
                      <SelectItem value="planning">📅 Planification</SelectItem>
                      <SelectItem value="generation">✨ Génération</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="ai-orchestrator__input-group">
                  <Textarea
                    placeholder="Posez votre question à l'assistant IA..."
                    value={aiMessage}
                    onChange={(e) => setAiMessage(e.target.value)}
                    className="ai-orchestrator__textarea"
                    data-testid="ai-input"
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' && !e.shiftKey) {
                        e.preventDefault();
                        handleAISubmit();
                      }
                    }}
                  />
                  <Button 
                    onClick={handleAISubmit}
                    disabled={loading.ai || !aiMessage.trim()}
                    className="ai-orchestrator__submit"
                    data-testid="ai-submit"
                  >
                    {loading.ai ? (
                      <RefreshCw className="w-4 h-4 animate-spin" />
                    ) : (
                      <Send className="w-4 h-4" />
                    )}
                    {loading.ai ? 'Traitement...' : 'Envoyer'}
                  </Button>
                </div>
              </CardContent>
            </Card>

            {aiResponse && (
              <Card className="ai-orchestrator__response-card" data-testid="ai-response">
                <CardHeader>
                  <CardTitle className="flex items-center justify-between">
                    <span className="flex items-center gap-2">
                      <Brain className="w-5 h-5 text-violet-500" />
                      Réponse IA
                    </span>
                    <div className="flex items-center gap-2 text-sm font-normal">
                      <Badge variant="outline">{aiResponse.provider}</Badge>
                      <Badge variant="outline">
                        <Clock className="w-3 h-3 mr-1" />
                        {aiResponse.duration_ms}ms
                      </Badge>
                      {aiResponse.cached && (
                        <Badge variant="secondary">Cache</Badge>
                      )}
                    </div>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="ai-orchestrator__response-content">
                    {aiResponse.content?.split('\n').map((line, i) => (
                      <p key={i}>{line}</p>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Recent AI History */}
            {aiHistory.length > 0 && (
              <Card className="ai-orchestrator__history-card">
                <CardHeader>
                  <CardTitle className="text-sm">Historique récent</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="ai-orchestrator__history">
                    {aiHistory.slice().reverse().map((item, i) => (
                      <div key={i} className="ai-orchestrator__history-item">
                        <div className="ai-orchestrator__history-meta">
                          <Badge variant="outline" style={{ borderColor: DEPARTMENT_COLORS[item.department] }}>
                            {item.department}
                          </Badge>
                          <span className="text-xs text-muted-foreground">
                            {new Date(item.timestamp).toLocaleTimeString()}
                          </span>
                        </div>
                        <p className="ai-orchestrator__history-message">{item.message}</p>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </TabsContent>

        {/* KPI Dashboard Tab */}
        <TabsContent value="kpis" className="ai-cockpit__tab-content">
          <div className="kpi-dashboard">
            <div className="kpi-dashboard__header">
              <h2>Indicateurs Clés de Performance</h2>
              <Button 
                variant="outline" 
                onClick={fetchKPIDashboard}
                disabled={loading.kpi}
                data-testid="refresh-kpis"
              >
                <RefreshCw className={`w-4 h-4 mr-2 ${loading.kpi ? 'animate-spin' : ''}`} />
                Actualiser
              </Button>
            </div>

            {/* KPI Alerts */}
            {kpiDashboard?.alerts?.length > 0 && (
              <Card className="kpi-dashboard__alerts" data-testid="kpi-alerts">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-amber-500">
                    <AlertTriangle className="w-5 h-5" />
                    Alertes ({kpiDashboard.alerts.length})
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="kpi-dashboard__alerts-grid">
                    {kpiDashboard.alerts.map((alert, i) => (
                      <div key={i} className={`kpi-alert ${STATUS_COLORS[alert.status]}`}>
                        <span className="kpi-alert__name">{alert.name}</span>
                        <span className="kpi-alert__value">{alert.value}</span>
                        <Badge variant={alert.status === 'critical' ? 'destructive' : 'warning'}>
                          {alert.status}
                        </Badge>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* KPI Categories */}
            {kpiDashboard?.by_category && Object.entries(kpiDashboard.by_category).map(([category, kpis]) => {
              const Icon = DEPARTMENT_ICONS[category] || BarChart3;
              return (
                <Card key={category} className="kpi-category" data-testid={`kpi-category-${category}`}>
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Icon className="w-5 h-5" style={{ color: DEPARTMENT_COLORS[category] }} />
                      {category.charAt(0).toUpperCase() + category.slice(1)}
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="kpi-grid">
                      {kpis.map((kpi, i) => (
                        <div 
                          key={i} 
                          className={`kpi-card ${STATUS_COLORS[kpi.status]}`}
                          data-testid={`kpi-${kpi.kpi_code}`}
                        >
                          <div className="kpi-card__header">
                            <span className="kpi-card__name">{kpi.name}</span>
                            {getTrendIcon(kpi.trend)}
                          </div>
                          <div className="kpi-card__value">{kpi.formatted_value}</div>
                          {kpi.change_formatted && (
                            <div className={`kpi-card__change ${kpi.change > 0 ? 'positive' : 'negative'}`}>
                              {kpi.change_formatted}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </TabsContent>

        {/* Reports Tab */}
        <TabsContent value="reports" className="ai-cockpit__tab-content">
          <div className="reports-manager">
            {/* Report Templates */}
            <Card className="reports-manager__templates">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <FileText className="w-5 h-5" />
                  Modèles de Rapports
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="reports-templates-grid">
                  {templates.map(template => (
                    <div key={template.code} className="report-template" data-testid={`template-${template.code}`}>
                      <div className="report-template__info">
                        <h4>{template.name}</h4>
                        <p>{template.description}</p>
                        <div className="report-template__meta">
                          <Badge variant="outline">{template.type}</Badge>
                          <Badge variant="secondary">{template.output_format?.toUpperCase()}</Badge>
                        </div>
                      </div>
                      <Button
                        onClick={() => handleGenerateReport(template.code)}
                        disabled={loading[`report_${template.code}`]}
                        data-testid={`generate-${template.code}`}
                      >
                        {loading[`report_${template.code}`] ? (
                          <RefreshCw className="w-4 h-4 animate-spin mr-2" />
                        ) : (
                          <Zap className="w-4 h-4 mr-2" />
                        )}
                        Générer
                      </Button>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Generated Reports */}
            <Card className="reports-manager__generated">
              <CardHeader>
                <CardTitle className="flex items-center justify-between">
                  <span className="flex items-center gap-2">
                    <Download className="w-5 h-5" />
                    Rapports Générés
                  </span>
                  <Button variant="outline" size="sm" onClick={fetchReports}>
                    <RefreshCw className={`w-4 h-4 mr-2 ${loading.reports ? 'animate-spin' : ''}`} />
                    Actualiser
                  </Button>
                </CardTitle>
              </CardHeader>
              <CardContent>
                {reports.length === 0 ? (
                  <p className="text-muted-foreground text-center py-8">
                    Aucun rapport généré. Utilisez les modèles ci-dessus pour créer votre premier rapport.
                  </p>
                ) : (
                  <div className="generated-reports-list">
                    {reports.map(report => (
                      <div key={report.id} className="generated-report" data-testid={`report-${report.id}`}>
                        <div className="generated-report__info">
                          <h4>{report.name}</h4>
                          <div className="generated-report__meta">
                            <span>{new Date(report.generated_at).toLocaleString()}</span>
                            <Badge variant="outline">{report.format?.toUpperCase()}</Badge>
                            <span>{Math.round(report.file_size / 1024)}KB</span>
                            <span>{report.download_count} téléchargements</span>
                          </div>
                        </div>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleDownloadReport(report.id, report.format)}
                        >
                          <Download className="w-4 h-4 mr-2" />
                          Télécharger
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}

export default AICockpit;
