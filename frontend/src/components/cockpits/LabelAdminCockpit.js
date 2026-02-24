// LabelOS V3 - Label Admin Cockpit
// Release pipeline, planning, approvals, team
// Phase 6: Integrated with Communication Core
// Phase 7: Real-time synchronization

import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../Auth';
import { CockpitAssistantV2 } from './CockpitAssistantV2';
import { CommunicationFeed } from '../communication/CommunicationFeed';
import MusicNewsWidget from '../dashboard/MusicNewsWidget';
import { useWebSocket } from '../WebSocketContext';
import './CockpitAssistantV2.css';
import { 
  Music, Calendar, Users, CheckSquare, Clock, TrendingUp,
  Play, Pause, AlertCircle, ArrowRight, FolderKanban, Zap
} from 'lucide-react';
import './CockpitStyles.css';

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Pipeline stage card
const PipelineStage = ({ name, count, color, onClick }) => (
  <div className={`pipeline-stage ${color}`} onClick={onClick}>
    <span className="stage-count">{count}</span>
    <span className="stage-name">{name}</span>
  </div>
);

// Release card (mini)
const ReleaseCard = ({ release, onClick }) => (
  <div className="mini-release-card" onClick={onClick}>
    <div className="release-cover">
      {release.cover_url ? (
        <img src={release.cover_url} alt={release.title} />
      ) : (
        <Music size={24} />
      )}
    </div>
    <div className="release-info">
      <h4>{release.title}</h4>
      <p>{release.artist_name}</p>
    </div>
    <div className={`release-status ${release.status?.toLowerCase()}`}>
      {release.status}
    </div>
  </div>
);

// Approval item
const ApprovalItem = ({ item, onApprove, onReject }) => (
  <div className="approval-item">
    <div className="approval-content">
      <span className="approval-type">{item.type}</span>
      <span className="approval-title">{item.title}</span>
      <span className="approval-requester">par {item.requester}</span>
    </div>
    <div className="approval-actions">
      <button className="btn-approve-sm" onClick={() => onApprove(item.id)}>
        <CheckSquare size={16} />
      </button>
    </div>
  </div>
);

export const LabelAdminCockpit = ({ user }) => {
  const navigate = useNavigate();
  const { token } = useAuth();
  const { subscribe, isConnected } = useWebSocket();
  const [releases, setReleases] = useState([]);
  const [pipelineStats, setPipelineStats] = useState({
    draft: 0,
    inProgress: 0,
    review: 0,
    scheduled: 0,
    released: 0
  });
  const [pendingApprovals, setPendingApprovals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [realtimeUpdate, setRealtimeUpdate] = useState(null);

  // Fetch data function (memoized for reuse)
  const fetchData = useCallback(async () => {
    if (!token) return;
    
    try {
      const releasesRes = await fetch(`${API_URL}/api/pms/releases`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });

      if (releasesRes.ok) {
        const data = await releasesRes.json();
        const releasesList = data.releases || [];
        setReleases(releasesList.slice(0, 5));

        setPipelineStats({
          draft: releasesList.filter(r => r.status === 'DRAFT').length,
          inProgress: releasesList.filter(r => r.status === 'IN_PROGRESS').length,
          review: releasesList.filter(r => r.status === 'REVIEW').length,
          scheduled: releasesList.filter(r => r.status === 'SCHEDULED').length,
          released: releasesList.filter(r => r.status === 'RELEASED').length
        });
      }
    } catch (err) {
      console.error('Failed to fetch label data:', err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  // Initial data fetch
  useEffect(() => {
    let isMounted = true;
    
    if (isMounted) {
      fetchData();
    }
    
    return () => {
      isMounted = false;
    };
  }, [fetchData]);

  // Real-time updates subscription
  useEffect(() => {
    if (!isConnected) return;

    // Subscribe to release updates
    const unsubRelease = subscribe('data_update:release', (data) => {
      console.log('[Realtime] Release update:', data.action);
      setRealtimeUpdate({ type: 'release', action: data.action, time: Date.now() });
      fetchData(); // Refresh data
      
      // Clear update indicator after 3 seconds
      setTimeout(() => setRealtimeUpdate(null), 3000);
    });

    // Subscribe to task updates
    const unsubTask = subscribe('data_update:task', (data) => {
      console.log('[Realtime] Task update:', data.action);
      setRealtimeUpdate({ type: 'task', action: data.action, time: Date.now() });
    });

    return () => {
      if (unsubRelease) unsubRelease();
      if (unsubTask) unsubTask();
    };
  }, [isConnected, subscribe, fetchData]);

  const totalActive = pipelineStats.draft + pipelineStats.inProgress + pipelineStats.review + pipelineStats.scheduled;

  return (
    <div className="cockpit label-admin" data-testid="label-admin-cockpit">
      {/* Header */}
      <header className="cockpit-header">
        <div className="header-left">
          <h1>Cockpit Label</h1>
          <p>Pipeline de releases et gestion d'équipe</p>
        </div>
        <div className="header-right">
          {/* Real-time indicator */}
          {isConnected && (
            <div 
              className="realtime-badge"
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 12px',
                background: realtimeUpdate ? 'rgba(34, 197, 94, 0.15)' : 'rgba(34, 197, 94, 0.08)',
                borderRadius: '20px',
                fontSize: '12px',
                color: '#22c55e',
                transition: 'all 0.3s ease'
              }}
            >
              <Zap size={14} style={{ animation: realtimeUpdate ? 'pulse 0.5s ease' : 'none' }} />
              <span>Temps réel</span>
            </div>
          )}
          <button className="btn-primary-sm" onClick={() => navigate('/dsp-ops')}>
            <Music size={18} /> Nouvelle Release
          </button>
        </div>
      </header>

      {/* Today Widget - Assistant Label V2 */}
      <CockpitAssistantV2 />

      {/* Pipeline Overview */}
      <section className="pipeline-overview">
        <h2>Pipeline des Releases</h2>
        <div className="pipeline-stages">
          <PipelineStage name="Brouillon" count={pipelineStats.draft} color="gray" onClick={() => navigate('/dsp-ops?status=DRAFT')} />
          <ArrowRight size={20} className="pipeline-arrow" />
          <PipelineStage name="En cours" count={pipelineStats.inProgress} color="blue" onClick={() => navigate('/dsp-ops?status=IN_PROGRESS')} />
          <ArrowRight size={20} className="pipeline-arrow" />
          <PipelineStage name="Review" count={pipelineStats.review} color="orange" onClick={() => navigate('/dsp-ops?status=REVIEW')} />
          <ArrowRight size={20} className="pipeline-arrow" />
          <PipelineStage name="Planifié" count={pipelineStats.scheduled} color="purple" onClick={() => navigate('/dsp-ops?status=SCHEDULED')} />
          <ArrowRight size={20} className="pipeline-arrow" />
          <PipelineStage name="Sorti" count={pipelineStats.released} color="green" onClick={() => navigate('/dsp-ops?status=RELEASED')} />
        </div>
        <div className="pipeline-summary">
          <span><strong>{totalActive}</strong> releases actives</span>
        </div>
      </section>

      {/* Main Grid */}
      <div className="cockpit-grid two-col">
        {/* Recent Releases */}
        <section className="cockpit-section">
          <div className="section-header">
            <h2>Releases Récentes</h2>
            <button className="link-btn" onClick={() => navigate('/dsp-ops')}>
              Voir tout <ArrowRight size={14} />
            </button>
          </div>
          <div className="releases-list">
            {releases.length === 0 ? (
              <div className="empty-state">
                <Music size={32} />
                <p>Aucune release</p>
                <button onClick={() => navigate('/dsp-ops')} className="btn-secondary-sm">
                  Créer une release
                </button>
              </div>
            ) : (
              releases.map(release => (
                <ReleaseCard 
                  key={release.id} 
                  release={release} 
                  onClick={() => navigate(`/dsp-ops`)}
                />
              ))
            )}
          </div>
        </section>

        {/* Quick Actions & Team */}
        <section className="cockpit-section">
          <h2>Actions Rapides</h2>
          <div className="quick-links">
            <button onClick={() => navigate('/dsp-ops')} className="quick-link">
              <FolderKanban size={20} />
              <span>Toutes les releases</span>
            </button>
            <button onClick={() => navigate('/artists')} className="quick-link">
              <Users size={20} />
              <span>Artistes</span>
            </button>
            <button onClick={() => navigate('/team-matrix')} className="quick-link">
              <Users size={20} />
              <span>Équipe</span>
            </button>
            <button onClick={() => navigate('/pms/planning')} className="quick-link">
              <Calendar size={20} />
              <span>Planning</span>
            </button>
          </div>

          {/* Pending Approvals */}
          <h2 style={{ marginTop: '1.5rem' }}>En attente d'approbation</h2>
          <div className="approvals-list">
            {pendingApprovals.length === 0 ? (
              <p className="no-items">Aucune approbation en attente</p>
            ) : (
              pendingApprovals.map(item => (
                <ApprovalItem key={item.id} item={item} />
              ))
            )}
          </div>
        </section>
      </div>

      {/* Phase 6: Communication Feed */}
      <section className="cockpit-section full-width" style={{ marginTop: '1.5rem' }}>
        <CommunicationFeed 
          showFilters={true}
          maxItems={15}
          autoRefresh={true}
          refreshInterval={30000}
        />
      </section>

      {/* Music Industry News Widget */}
      <section className="cockpit-section full-width" style={{ marginTop: '1.5rem' }}>
        <MusicNewsWidget maxItems={8} />
      </section>
    </div>
  );
};

export default LabelAdminCockpit;
