import React from "react";
import ReactDOM from "react-dom/client";
import "@/index.css";
import App from "@/App";

// Error Boundary Component with specific handling for DOM errors
class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null, errorInfo: null };
  }

  static getDerivedStateFromError(error) {
    // Check if it's a DOM manipulation error (removeChild, appendChild, etc.)
    const isDOMError = error?.message?.includes('removeChild') || 
                       error?.message?.includes('appendChild') ||
                       error?.message?.includes('insertBefore') ||
                       error?.name === 'NotFoundError';
    
    // For DOM errors, try to recover silently first
    if (isDOMError) {
      console.warn('DOM manipulation error caught, attempting recovery:', error.message);
      return { hasError: false, error: null, domErrorCount: (this?.state?.domErrorCount || 0) + 1 };
    }
    
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    const isDOMError = error?.message?.includes('removeChild') || 
                       error?.message?.includes('appendChild') ||
                       error?.name === 'NotFoundError';
    
    // Log all errors for debugging
    console.error('LabelOS Error:', error, errorInfo);
    
    // For DOM errors, only show UI if they happen repeatedly
    if (isDOMError) {
      const count = (this.state.domErrorCount || 0);
      if (count >= 3) {
        // Too many DOM errors, show recovery UI
        this.setState({ hasError: true, error, errorInfo });
      }
      return;
    }
    
    this.setState({ errorInfo });
  }

  handleRetry = () => {
    // Clear potentially corrupted state
    localStorage.removeItem('labelos_cache');
    sessionStorage.clear();
    this.setState({ hasError: false, error: null, errorInfo: null, domErrorCount: 0 });
    window.location.reload();
  };

  handleClearAll = () => {
    localStorage.clear();
    sessionStorage.clear();
    window.location.href = '/login';
  };

  render() {
    if (this.state.hasError) {
      return (
        <div style={{
          minHeight: '100vh',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          background: '#F5F5F7',
          padding: '20px',
          fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif'
        }}>
          <div style={{
            background: '#FFFFFF',
            borderRadius: '16px',
            padding: '40px',
            maxWidth: '500px',
            textAlign: 'center',
            boxShadow: '0 4px 20px rgba(0,0,0,0.08)'
          }}>
            <div style={{ fontSize: '48px', marginBottom: '16px' }}>⚠️</div>
            <h1 style={{ color: '#1D1D1F', margin: '0 0 12px 0', fontSize: '24px' }}>
              Une erreur est survenue
            </h1>
            <p style={{ color: '#6e6e73', margin: '0 0 24px 0', fontSize: '14px' }}>
              L'application a rencontré un problème. Cela peut être dû à des données en cache corrompues.
            </p>
            <div style={{ display: 'flex', gap: '12px', justifyContent: 'center' }}>
              <button
                onClick={this.handleRetry}
                style={{
                  padding: '12px 24px',
                  background: '#B8973A',
                  color: '#FFFFFF',
                  border: 'none',
                  borderRadius: '8px',
                  fontSize: '14px',
                  fontWeight: '600',
                  cursor: 'pointer'
                }}
              >
                Réessayer
              </button>
              <button
                onClick={this.handleClearAll}
                style={{
                  padding: '12px 24px',
                  background: '#F5F5F7',
                  color: '#1D1D1F',
                  border: '1px solid #e5e5e7',
                  borderRadius: '8px',
                  fontSize: '14px',
                  fontWeight: '500',
                  cursor: 'pointer'
                }}
              >
                Effacer cache et reconnecter
              </button>
            </div>
            {this.state.error && (
              <details style={{ marginTop: '24px', textAlign: 'left' }}>
                <summary style={{ color: '#86868b', cursor: 'pointer', fontSize: '12px' }}>
                  Détails techniques
                </summary>
                <pre style={{
                  background: '#F5F5F7',
                  padding: '12px',
                  borderRadius: '8px',
                  fontSize: '11px',
                  overflow: 'auto',
                  color: '#6e6e73',
                  marginTop: '8px'
                }}>
                  {this.state.error.toString()}
                </pre>
              </details>
            )}
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </React.StrictMode>
);
