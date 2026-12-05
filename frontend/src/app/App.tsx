import { useCallback, useEffect, useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { ChatSession, ClaudeSidebar } from './components/ClaudeSidebar';
import { ClaudeChat } from './components/ClaudeChat';
import { ProfileModal } from './components/ProfileModal';
import { FullPageQuiz } from './components/FullPageQuiz';
import { FullPageExplanation } from './components/FullPageExplanation';
import { FullPageDiagram } from './components/FullPageDiagram';
import { LoginPage } from './components/LoginPage';
import { RegisterPage } from './components/RegisterPage';
import { getStoredUserId, authFetch } from './utils/api';
import { supabase } from './lib/supabase';

interface ApiSession {
  id: string;
  title?: string | null;
  topic?: string | null;
  created_at?: string;
  updated_at?: string;
}


export default function App() {
  const [authUser, setAuthUser] = useState<{
    id: string;
    email?: string;
    user_metadata?: Record<string, unknown>;
  } | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const isAuthenticated = Boolean(authUser);
  const [showProfile, setShowProfile] = useState(false);
  const [currentView, setCurrentView] = useState<'chat' | 'quiz' | 'explanation' | 'diagram'>('chat');
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [sessionsLoading, setSessionsLoading] = useState(false);
  const [sessionsError, setSessionsError] = useState(false);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [activeCardData, setActiveCardData] = useState<any>(null);
  const [userProfile, setUserProfile] = useState<{ name: string; email: string } | null>(null);
  const userId = authUser?.id;
  const userEmail = authUser?.email || '';
  const metadata = authUser?.user_metadata || {};
  const profileName = typeof metadata.full_name === 'string'
    ? metadata.full_name
    : typeof metadata.name === 'string'
      ? metadata.name
      : userEmail.split('@')[0] || 'Synapse User';

  useEffect(() => {
    if (!supabase) {
      setAuthLoading(false);
      return;
    }

    let active = true;
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      setAuthUser(session?.user ?? null);
      setAuthLoading(false);
    });

    void supabase.auth.getSession()
      .then(({ data, error }) => {
        if (error) throw error;
        if (active) setAuthUser(data.session?.user ?? null);
      })
      .catch((error: unknown) => {
        console.error('Unable to restore Supabase session:', error);
        if (active) setAuthUser(null);
      })
      .finally(() => {
        if (active) setAuthLoading(false);
      });

    return () => {
      active = false;
      subscription.unsubscribe();
    };
  }, []);

  const loadSessions = useCallback(async () => {
    setSessionsLoading(true);
    setSessionsError(false);
    try {
      const response = await authFetch(`/chat/sessions/${getStoredUserId()}`);
      if (!response.ok) throw new Error('Unable to load conversations');
      const data: ApiSession[] = await response.json();
      setSessions(data.map((session) => ({
        id: session.id,
        title: session.title || session.topic || 'Untitled chat',
        timestamp: new Date(session.updated_at || session.created_at || Date.now()),
      })));
    } catch (error) {
      setSessionsError(true);
      console.error('Unable to load chat sessions:', error);
    } finally {
      setSessionsLoading(false);
    }
  }, []);

  const updateProfileOnBackend = useCallback(async (userId: string, name: string) => {
    try {
      const response = await authFetch(`/users/${userId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name }),
      });
      if (!response.ok) throw new Error('Unable to synchronize your profile.');
    } catch (error) {
      console.error('Unable to update profile on backend:', error);
    }
  }, []);

  useEffect(() => {
    if (!userId) {
      setUserProfile(null);
      setSessions([]);
      setActiveSessionId(null);
      return;
    }

    setUserProfile({ name: profileName, email: userEmail });
    void loadSessions();
    void updateProfileOnBackend(userId, profileName);
  }, [userId, userEmail, profileName, loadSessions, updateProfileOnBackend]);

  const handleCardClick = (type: string, data: any) => {
    setActiveCardData(data);
    if (type === 'quiz') setCurrentView('quiz');
    else if (type === 'explanation') setCurrentView('explanation');
    else if (type === 'diagram') setCurrentView('diagram');
  };

  const handleNewChat = () => {
    setCurrentView('chat');
    setActiveSessionId(null);
  };

  const handleDeleteSession = async (sessionId: string) => {
    try {
      const response = await authFetch(`/chat/sessions/${sessionId}`, {
        method: 'DELETE',
      });
      if (response.ok) {
        setSessions((current) => current.filter((session) => session.id !== sessionId));
        if (activeSessionId === sessionId) setActiveSessionId(null);
      } else {
        console.error('Failed to permanently delete session');
      }
    } catch (error) {
      console.error('Error permanently deleting session:', error);
    }
  };

  const handleCloseFullPage = () => {
    setCurrentView('chat');
    setActiveCardData(null);
  };

  const handleLogout = async () => {
    if (!supabase) return;

    const { error } = await supabase.auth.signOut();
    if (error) {
      console.error('Unable to sign out:', error);
      return;
    }
    setCurrentView('chat');
    setActiveSessionId(null);
  };

  const renderAuthenticatedApp = () => {
    if (currentView === 'quiz') return <FullPageQuiz onClose={handleCloseFullPage} data={activeCardData} sessionId={activeSessionId} />;
    if (currentView === 'explanation') return <FullPageExplanation onClose={handleCloseFullPage} data={activeCardData} />;
    if (currentView === 'diagram') return <FullPageDiagram onClose={handleCloseFullPage} />;

    return (
      <div className="flex h-screen bg-[#FAFAF8]">
        <ClaudeSidebar
          onNewChat={handleNewChat}
          onProfileClick={() => setShowProfile(true)}
          sessions={sessions}
          sessionsLoading={sessionsLoading}
          sessionsError={sessionsError}
          onRetrySessions={loadSessions}
          activeSessionId={activeSessionId}
          onSelectSession={setActiveSessionId}
          onDeleteSession={handleDeleteSession}
          userProfile={userProfile}
        />
        <div className="flex-1">
          <ClaudeChat
            onCardClick={handleCardClick}
            sessionId={activeSessionId}
            onSessionCreated={(sessionId) => {
              setActiveSessionId(sessionId);
              loadSessions();
            }}
            onSessionUpdated={loadSessions}
          />
        </div>
        {showProfile && (
          <ProfileModal
            onClose={() => setShowProfile(false)}
            userProfile={userProfile}
            onLogout={handleLogout}
          />
        )}
      </div>
    );
  };

  return (
    <BrowserRouter>
      {authLoading ? (
        <div className="flex h-screen items-center justify-center text-slate-600">Restoring session...</div>
      ) : (
        <Routes>
          <Route path="/login" element={isAuthenticated ? <Navigate to="/dashboard" replace /> : <LoginPage />} />
          <Route path="/register" element={isAuthenticated ? <Navigate to="/dashboard" replace /> : <RegisterPage />} />
          <Route path="/dashboard" element={isAuthenticated ? renderAuthenticatedApp() : <Navigate to="/login" replace />} />
          <Route path="/" element={isAuthenticated ? renderAuthenticatedApp() : <Navigate to="/login" replace />} />
          <Route path="*" element={<Navigate to={isAuthenticated ? '/dashboard' : '/login'} replace />} />
        </Routes>
      )}
    </BrowserRouter>
  );
}