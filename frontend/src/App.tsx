import React, { useEffect, useState } from 'react';
import { Navbar } from './components/Navbar';
import { LoginForm } from './components/LoginForm';
import { Dashboard } from './components/Dashboard';
import { ScopeConfigurator } from './components/ScopeConfigurator';
import { AssessmentManager } from './components/AssessmentManager';
import { JobMonitor } from './components/JobMonitor';
import { EngineMatrix } from './components/EngineMatrix';
import { FindingsViewer } from './components/FindingsViewer';
import { ReportGenerator } from './components/ReportGenerator';
import { AuditLogViewer } from './components/AuditLogViewer';
import { api } from './services/api';
import { User } from './types';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [user, setUser] = useState<User | null>(null);
  const [checkingAuth, setCheckingAuth] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('aegis_token');
    if (token) {
      api
        .getMe()
        .then(setUser)
        .catch(() => {
          api.logout();
          setUser(null);
        })
        .finally(() => setCheckingAuth(false));
    } else {
      setCheckingAuth(false);
    }

    const handleUnauthorized = () => {
      setUser(null);
    };
    window.addEventListener('aegis:unauthorized', handleUnauthorized);
    return () => window.removeEventListener('aegis:unauthorized', handleUnauthorized);
  }, []);

  const handleLogout = () => {
    api.logout();
    setUser(null);
    setActiveTab('dashboard');
  };

  if (checkingAuth) {
    return (
      <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'var(--bg)', color: 'var(--text-muted)' }}>
        Verifying session...
      </div>
    );
  }

  if (!user) {
    return <LoginForm onLoginSuccess={setUser} />;
  }

  return (
    <div style={{ minHeight: '100vh', background: '#0b0f19', color: '#f9fafb' }}>
      <Navbar activeTab={activeTab} setActiveTab={setActiveTab} user={user} onLogout={handleLogout} />
      <main style={{ maxWidth: '1400px', margin: '0 auto' }}>
        {activeTab === 'dashboard' && <Dashboard />}
        {activeTab === 'scopes' && <ScopeConfigurator />}
        {activeTab === 'assessments' && <AssessmentManager />}
        {activeTab === 'jobs' && <JobMonitor />}
        {activeTab === 'engines' && <EngineMatrix />}
        {activeTab === 'findings' && <FindingsViewer />}
        {activeTab === 'reports' && <ReportGenerator />}
        {activeTab === 'audit' && <AuditLogViewer />}
      </main>
    </div>
  );
};

export default App;
