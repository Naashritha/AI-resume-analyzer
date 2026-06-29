import React, { useState, useEffect, useRef, useMemo } from 'react';
import './App.css';

const API_BASE_URL = 'http://localhost:8000';

function App() {
  // State variables
  const [resumeFile, setResumeFile] = useState(null);
  const [screenMode, setScreenMode] = useState('single'); // 'single' or 'batch'
  const [resumeFiles, setResumeFiles] = useState([]); // for batch uploads
  const [batchResults, setBatchResults] = useState(null); // ranked batch results
  const [jdType, setJdType] = useState('text'); // 'text' or 'file'
  const [jdText, setJdText] = useState('');
  const [jdFile, setJdFile] = useState(null);
  const [jdPresets, setJdPresets] = useState([]);
  const [jdPresetSaving, setJdPresetSaving] = useState(false);
  // Groq API Key managed securely in backend env
  
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [history, setHistory] = useState([]);
  const [currentAnalysis, setCurrentAnalysis] = useState(null);
  const [activeTab, setActiveTab] = useState('fitment');
  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  const [selectedForCompare, setSelectedForCompare] = useState([]);
  const [isCompareOpen, setIsCompareOpen] = useState(false);
  
  // History Filter State
  const [historySearch, setHistorySearch] = useState('');
  const [historyMinScore, setHistoryMinScore] = useState(0);

  const filteredHistory = useMemo(() => {
    return history.filter(item => {
      if (item.final_score < historyMinScore) return false;
      if (historySearch.trim()) {
        const query = historySearch.toLowerCase();
        const name = item.candidate_name?.toLowerCase() || '';
        const title = item.job_title?.toLowerCase() || '';
        const skills = item.merged_profile?.all_skills?.join(' ').toLowerCase() || '';
        if (!name.includes(query) && !title.includes(query) && !skills.includes(query)) {
          return false;
        }
      }
      return true;
    });
  }, [history, historySearch, historyMinScore]);

  // Clear chat logs when candidate changes
  useEffect(() => {
    setChatMessages([]);
    setChatInput('');
    setChatLoading(false);
  }, [currentAnalysis?.id]);

  const messagesEndRef = useRef(null);

  // Auto-scroll chat to bottom
  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [chatMessages]);

  const handleSendChatMessage = async (e, directText = null) => {
    if (e) e.preventDefault();
    const textToSend = directText || chatInput;
    if (!textToSend.trim() || chatLoading || !currentAnalysis) return;

    const userMsg = { role: 'user', content: textToSend };
    const updatedHistory = [...chatMessages, userMsg];
    
    setChatMessages(updatedHistory);
    if (!directText) setChatInput('');
    setChatLoading(true);

    try {
      const response = await fetch(`${API_BASE_URL}/history/${currentAnalysis.id}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          message: textToSend,
          history: chatMessages.map(m => ({ role: m.role, content: m.content }))
        })
      });

      if (!response.ok) {
        throw new Error("Failed to receive a response from AI recruiter.");
      }

      const data = await response.json();
      setChatMessages([...updatedHistory, { role: 'assistant', content: data.reply }]);
    } catch (err) {
      setChatMessages([...updatedHistory, { role: 'assistant', content: `⚠️ Error: ${err.message}` }]);
    } finally {
      setChatLoading(false);
    }
  };

  // Fetch analysis history on mount
  useEffect(() => {
    fetchHistory();
    fetchJDPresets();
  }, []);

  const fetchJDPresets = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/jd-presets`);
      if (response.ok) {
        const data = await response.json();
        setJdPresets(data);
      }
    } catch (err) {
      console.error("Failed to fetch JD presets:", err);
    }
  };

  const fetchHistory = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/history`);
      if (response.ok) {
        const data = await response.json();
        setHistory(data);
      }
    } catch (err) {
      console.error("Failed to fetch history:", err);
    }
  };

  const handleResumeChange = (e) => {
    if (e.target.files) {
      if (screenMode === 'batch') {
        setResumeFiles(Array.from(e.target.files));
      } else if (e.target.files[0]) {
        setResumeFile(e.target.files[0]);
      }
    }
  };

  const handleJdFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setJdFile(e.target.files[0]);
    }
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    
    if (screenMode === 'single') {
      if (!resumeFile) {
        setError("Please select a resume PDF file.");
        return;
      }
    } else {
      if (resumeFiles.length === 0) {
        setError("Please select one or more resume PDF files for batch screening.");
        return;
      }
    }

    if (jdType === 'text' && !jdText.trim()) {
      setError("Please paste a job description.");
      return;
    }
    if (jdType === 'file' && !jdFile) {
      setError("Please select a job description PDF file.");
      return;
    }

    setLoading(true);
    setError(null);

    const formData = new FormData();
    
    if (screenMode === 'single') {
      formData.append('resume', resumeFile);
    } else {
      resumeFiles.forEach((file) => {
        formData.append('resumes', file);
      });
    }
    
    if (jdType === 'text') {
      formData.append('jd_text', jdText);
    } else {
      formData.append('jd_file', jdFile);
    }

    try {
      const endpoint = screenMode === 'single' ? 'analyze' : 'analyze-batch';
      const response = await fetch(`${API_BASE_URL}/${endpoint}`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || "Analysis failed.");
      }

      const result = await response.json();
      
      if (screenMode === 'single') {
        setCurrentAnalysis(result);
        setBatchResults(null);
      } else {
        setBatchResults(result);
        setCurrentAnalysis(result[0]); // default details view to the top-ranked candidate
      }
      
      setActiveTab('fitment');
      setSelectedForCompare([]);
      setIsCompareOpen(false);
      
      // Refresh sidebar history and reset upload files
      fetchHistory();
      setResumeFile(null);
      setResumeFiles([]);
      setJdFile(null);
      setJdText('');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSaveJDPreset = async () => {
    if (!jdText.trim()) {
      alert("Please paste a job description first.");
      return;
    }
    const presetName = window.prompt("Enter a name for this JD preset (e.g. 'Senior React Dev'):");
    if (!presetName) return;
    
    setJdPresetSaving(true);
    try {
      const response = await fetch(`${API_BASE_URL}/jd-presets`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ preset_name: presetName, job_description: jdText })
      });
      if (response.ok) {
        alert("JD Preset saved successfully.");
        fetchJDPresets();
      } else {
        const errData = await response.json();
        alert(`Error: ${errData.detail || "Failed to save preset"}`);
      }
    } catch (err) {
      alert("Error saving preset: " + err.message);
    } finally {
      setJdPresetSaving(false);
    }
  };

  const handleDeleteJDPreset = async (id) => {
    if (!window.confirm("Delete this preset?")) return;
    try {
      const response = await fetch(`${API_BASE_URL}/jd-presets/${id}`, { method: 'DELETE' });
      if (response.ok) {
        fetchJDPresets();
      }
    } catch (err) {
      console.error("Failed to delete preset:", err);
    }
  };

  const handleSelectHistory = async (id) => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/history/${id}`);
      if (!response.ok) {
        throw new Error("Failed to load historical record.");
      }
      const data = await response.json();
      setCurrentAnalysis(data);
      setBatchResults(null); // Reset batch results when viewing single history
      setActiveTab('fitment');
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteHistory = async (e, id) => {
    e.stopPropagation();
    if (!window.confirm("Are you sure you want to delete this analysis record?")) {
      return;
    }
    try {
      const response = await fetch(`${API_BASE_URL}/history/${id}`, {
        method: 'DELETE'
      });
      if (response.ok) {
        if (currentAnalysis && currentAnalysis.id === id) {
          setCurrentAnalysis(null);
        }
        fetchHistory();
      }
    } catch (err) {
      console.error("Failed to delete record:", err);
    }
  };

  const handleToggleSelectForCompare = (e, id) => {
    e.stopPropagation();
    if (selectedForCompare.includes(id)) {
      setSelectedForCompare(selectedForCompare.filter(item => item !== id));
    } else {
      if (selectedForCompare.length >= 3) {
        alert("You can select a maximum of 3 candidates for side-by-side comparison.");
        return;
      }
      setSelectedForCompare([...selectedForCompare, id]);
    }
  };

  // Helper score color code
  const getScoreColor = (score) => {
    if (score >= 80) return 'var(--color-success)';
    if (score >= 60) return 'var(--color-warning)';
    return 'var(--color-danger)';
  };

  const getRecommendationColor = (rec) => {
    const r = rec ? rec.toLowerCase() : '';
    if (r.includes('interview')) return 'var(--color-success)';
    if (r.includes('hold')) return 'var(--color-warning)';
    if (r.includes('reject')) return 'var(--color-danger)';
    return 'var(--text-muted)';
  };

  // Circular gauge config
  const radius = 50;
  const circumference = 2 * Math.PI * radius;
  const score = currentAnalysis ? currentAnalysis.final_score : 0;
  const strokeDashoffset = circumference - (score / 100) * circumference;

  return (
    <div className="app-container">
      {/* Sidebar Panel */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <div className="logo-icon">🚀</div>
          <span className="logo-text">FitmentAI</span>
        </div>

        <button 
          className="new-analysis-btn" 
          onClick={() => { setCurrentAnalysis(null); setBatchResults(null); }}
        >
          <span>+</span> Run New Analysis
        </button>

        <div className="history-section">
          <h3 className="history-title">Analysis History</h3>
          
          {history.length > 0 && (
            <div style={{ marginBottom: '1rem', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
              <input 
                type="text" 
                placeholder="🔍 Search name, title, skill..." 
                value={historySearch}
                onChange={(e) => setHistorySearch(e.target.value)}
                style={{
                  width: '100%', padding: '0.5rem', borderRadius: '6px', border: '1px solid var(--border-color)',
                  background: 'rgba(0,0,0,0.2)', color: '#fff', fontSize: '0.8rem'
                }}
              />
              <select 
                value={historyMinScore}
                onChange={(e) => setHistoryMinScore(Number(e.target.value))}
                style={{
                  width: '100%', padding: '0.4rem', borderRadius: '6px', border: '1px solid var(--border-color)',
                  background: 'rgba(0,0,0,0.2)', color: '#fff', fontSize: '0.8rem', cursor: 'pointer'
                }}
              >
                <option value={0}>Any Score</option>
                <option value={50}>&gt; 50% Match</option>
                <option value={70}>&gt; 70% Match</option>
                <option value={85}>&gt; 85% Match</option>
              </select>
            </div>
          )}

          {history.length === 0 ? (
            <div className="history-empty">No analyses run yet</div>
          ) : filteredHistory.length === 0 ? (
            <div className="history-empty">No matches found</div>
          ) : (
            <div className="history-list">
              {filteredHistory.map((item) => {
                const isActive = currentAnalysis && currentAnalysis.id === item.id;
                const scoreColor = getScoreColor(item.final_score);
                const formattedDate = new Date(item.created_at).toLocaleDateString(undefined, {
                  month: 'short',
                  day: 'numeric',
                  hour: '2-digit',
                  minute: '2-digit'
                });

                return (
                  <div 
                    key={item.id} 
                    className={`history-item ${isActive ? 'active' : ''}`}
                    onClick={() => handleSelectHistory(item.id)}
                  >
                    <div className="history-item-header">
                      <div className="history-name">{item.candidate_name || "Unknown"}</div>
                      <span 
                        className="history-score-badge" 
                        style={{ backgroundColor: scoreColor }}
                      >
                        {Math.round(item.final_score)}%
                      </span>
                    </div>
                    <div className="history-title-desc">{item.job_title || "Position Match"}</div>
                    <div className="history-date-row">
                      <span className="history-date">{formattedDate}</span>
                      <button 
                        className="delete-btn" 
                        onClick={(e) => handleDeleteHistory(e, item.id)}
                        title="Delete record"
                      >
                        🗑️
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </aside>

      {/* Main Panel */}
      <main className="main-content">
        <header className="top-bar">
          <div className="welcome-section">
            <h1>Resume Fitment Analyzer</h1>
            <p>Evaluate candidate compatibility using hybrid NLP keywords and local semantic embeddings.</p>
          </div>
        </header>

        {error && (
          <div style={{
            background: 'rgba(239, 68, 68, 0.1)',
            border: '1px solid var(--color-danger)',
            color: 'var(--text-primary)',
            padding: '1rem 1.5rem',
            borderRadius: '12px',
            marginBottom: '2rem',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center'
          }}>
            <span><strong>Error:</strong> {error}</span>
            <button onClick={() => setError(null)} style={{background:'none', border:'none', color:'#fff', cursor:'pointer', fontSize:'1.2rem'}}>×</button>
          </div>
        )}

        {/* Mode Selector Toggle */}
        {!currentAnalysis && !batchResults && !loading && (
          <div style={{ display: 'flex', gap: '1rem', marginBottom: '1.5rem' }}>
            <button 
              type="button" 
              onClick={() => setScreenMode('single')} 
              style={{
                background: screenMode === 'single' ? 'var(--accent-primary)' : 'rgba(255,255,255,0.02)',
                border: '1px solid ' + (screenMode === 'single' ? 'var(--accent-primary)' : 'var(--border-color)'),
                color: '#fff', padding: '0.6rem 1.5rem', borderRadius: '10px', fontWeight: '600', cursor: 'pointer', transition: 'var(--transition)'
              }}
            >
              Single Candidate
            </button>
            <button 
              type="button" 
              onClick={() => setScreenMode('batch')} 
              style={{
                background: screenMode === 'batch' ? 'var(--accent-primary)' : 'rgba(255,255,255,0.02)',
                border: '1px solid ' + (screenMode === 'batch' ? 'var(--accent-primary)' : 'var(--border-color)'),
                color: '#fff', padding: '0.6rem 1.5rem', borderRadius: '10px', fontWeight: '600', cursor: 'pointer', transition: 'var(--transition)'
              }}
            >
              Batch Screening (Multi-CV)
            </button>
          </div>
        )}

        {/* Upload Mode */}
        {!currentAnalysis && !batchResults && !loading && (
          <form onSubmit={handleAnalyze} className="upload-grid">
            {/* Resume Upload Card */}
            <div className="glass-card">
              <h3 className="card-title">
                {screenMode === 'single' ? "1. Upload Candidate Resume" : "1. Upload Candidate Resumes (Batch)"}
              </h3>
              <div 
                className="file-dropzone"
                onClick={() => document.getElementById('resume-input').click()}
              >
                <input 
                  type="file" 
                  id="resume-input" 
                  accept=".pdf" 
                  multiple={screenMode === 'batch'}
                  onChange={handleResumeChange} 
                  style={{ display: 'none' }} 
                />
                <span className="dropzone-icon">📄</span>
                {screenMode === 'single' ? (
                  <>
                    <p>Drag & drop candidate CV or <strong>Browse</strong></p>
                    <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.5rem' }}>Supports PDF format up to 10MB</p>
                    {resumeFile && (
                      <p className="file-selected-text">✓ Selected: {resumeFile.name}</p>
                    )}
                  </>
                ) : (
                  <>
                    <p>Drag & drop <strong>multiple Resumes</strong> or <strong>Browse</strong></p>
                    <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.5rem' }}>Select multiple PDF files together</p>
                    {resumeFiles.length > 0 && (
                      <div style={{ marginTop: '1rem', textAlign: 'left', background: 'rgba(0,0,0,0.2)', padding: '0.75rem 1rem', borderRadius: '8px', maxHeight: '120px', overflowY: 'auto' }}>
                        <p className="file-selected-text" style={{ marginBottom: '0.25rem' }}>✓ {resumeFiles.length} files selected:</p>
                        <ul style={{ listStyle: 'none', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                          {resumeFiles.map((file, idx) => (
                            <li key={idx} style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>• {file.name}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </>
                )}
              </div>
            </div>

            {/* Job Description Card */}
            <div className="glass-card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem', flexWrap: 'wrap', gap: '0.5rem' }}>
                <h3 className="card-title" style={{ marginBottom: 0 }}>2. Job Description</h3>
                <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                  {jdPresets.length > 0 && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <select 
                        onChange={(e) => {
                          const val = e.target.value;
                          if (val.startsWith("delete_")) {
                            handleDeleteJDPreset(parseInt(val.split("_")[1]));
                          } else {
                            const preset = jdPresets.find(p => p.id === parseInt(val));
                            if (preset) {
                              setJdType('text');
                              setJdText(preset.job_description);
                            }
                          }
                          e.target.value = "";
                        }}
                        style={{
                          background: 'rgba(0,0,0,0.4)', border: '1px solid var(--border-color)', color: '#fff', 
                          padding: '0.4rem 0.5rem', borderRadius: '6px', fontSize: '0.8rem', cursor: 'pointer'
                        }}
                        defaultValue=""
                      >
                        <option value="" disabled>Load Preset...</option>
                        {jdPresets.map(p => (
                          <option key={p.id} value={p.id}>{p.preset_name}</option>
                        ))}
                        <optgroup label="Manage">
                          {jdPresets.map(p => (
                            <option key={`del_${p.id}`} value={`delete_${p.id}`}>Delete: {p.preset_name}</option>
                          ))}
                        </optgroup>
                      </select>
                    </div>
                  )}
                  <div style={{ display: 'flex', gap: '0.5rem', background: 'rgba(0,0,0,0.2)', padding: '2px', borderRadius: '8px' }}>
                  <button 
                    type="button"
                    style={{
                      background: jdType === 'text' ? 'var(--accent-primary)' : 'transparent',
                      border: 'none', color: '#fff', fontSize: '0.75rem', padding: '0.25rem 0.5rem', borderRadius: '6px', cursor: 'pointer'
                    }}
                    onClick={() => setJdType('text')}
                  >
                    Paste Text
                  </button>
                  <button 
                    type="button"
                    style={{
                      background: jdType === 'file' ? 'var(--accent-primary)' : 'transparent',
                      border: 'none', color: '#fff', fontSize: '0.75rem', padding: '0.25rem 0.5rem', borderRadius: '6px', cursor: 'pointer'
                    }}
                    onClick={() => setJdType('file')}
                  >
                    Upload PDF
                  </button>
                </div>
              </div>
            </div>

              {jdType === 'text' ? (
                <div>
                  <textarea 
                    className="jd-textarea" 
                    placeholder="Paste Job Description requirements and competencies here..."
                    value={jdText}
                    onChange={(e) => setJdText(e.target.value)}
                  />
                  {jdText.trim() && (
                    <button 
                      type="button"
                      onClick={handleSaveJDPreset}
                      disabled={jdPresetSaving}
                      style={{
                        marginTop: '0.75rem', background: 'rgba(255,255,255,0.05)', border: '1px solid var(--border-color)',
                        color: '#fff', padding: '0.4rem 1rem', borderRadius: '6px', fontSize: '0.8rem', cursor: 'pointer', transition: 'background 0.2s'
                      }}
                    >
                      {jdPresetSaving ? "Saving..." : "💾 Save as JD Preset"}
                    </button>
                  )}
                </div>
              ) : (
                <div 
                  className="file-dropzone"
                  onClick={() => document.getElementById('jd-input').click()}
                  style={{ padding: '2.5rem 1.5rem' }}
                >
                  <input 
                    type="file" 
                    id="jd-input" 
                    accept=".pdf" 
                    onChange={handleJdFileChange} 
                    style={{ display: 'none' }} 
                  />
                  <span className="dropzone-icon">💼</span>
                  <p>Drag & drop job description PDF or <strong>Browse</strong></p>
                  {jdFile && (
                    <p className="file-selected-text">✓ Selected: {jdFile.name}</p>
                  )}
                </div>
              )}
            </div>

            {/* Secure API credentials are configurations on the backend server */}

            {/* Analyze trigger */}
            <div className="action-bar" style={{ gridColumn: 'span 2' }}>
              <button 
                type="submit" 
                className="analyze-btn"
                disabled={loading}
              >
                Start Analysis Workflow
              </button>
            </div>
          </form>
        )}

        {/* Loading Spinner */}
        {loading && (
          <div className="placeholder-view">
            <div className="spinner" style={{ width: '60px', height: '60px', borderWidth: '5px' }}></div>
            <h3 style={{ marginTop: '1rem', color: '#fff' }}>Executing Fitment Engine...</h3>
            <p style={{ maxWidth: '400px', fontSize: '0.9rem' }}>
              Parsing documents, triggering regex keyword searches, executing local <code>nomic-embed-text</code> model, and synthesizing findings via SLM. Please hold...
            </p>
          </div>
        )}

        {/* Results Presentation Panel */}
        {currentAnalysis && !loading && (
          <>
            {/* Batch Leaderboard */}
            {batchResults && batchResults.length > 0 && (
              <div className="glass-card" style={{ marginBottom: '2rem', padding: '1.5rem 2rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
                  <h3 className="card-title" style={{ margin: 0 }}>📊 Candidate Screening Leaderboard ({batchResults.length} Screened)</h3>
                  <div style={{ display: 'flex', gap: '0.75rem' }}>
                    {selectedForCompare.length >= 2 && (
                      <button 
                        onClick={() => setIsCompareOpen(true)}
                        style={{
                          background: 'var(--accent-gradient)', border: 'none', color: '#fff',
                          padding: '0.4rem 1.25rem', borderRadius: '8px', fontSize: '0.8rem', fontWeight: '700', cursor: 'pointer', transition: 'var(--transition)',
                          boxShadow: '0 0 10px rgba(99, 102, 241, 0.3)'
                        }}
                      >
                        ⚖️ Compare Selected ({selectedForCompare.length})
                      </button>
                    )}
                    <button 
                      onClick={() => { setBatchResults(null); setCurrentAnalysis(null); setSelectedForCompare([]); }}
                      style={{
                        background: 'rgba(239, 68, 68, 0.1)', border: '1px solid var(--color-danger)', color: 'var(--color-danger)',
                        padding: '0.4rem 1rem', borderRadius: '8px', fontSize: '0.8rem', fontWeight: '600', cursor: 'pointer', transition: 'var(--transition)'
                      }}
                    >
                      Reset / New Screening
                    </button>
                  </div>
                </div>
                
                <div style={{ overflowX: 'auto' }}>
                  <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '0.85rem' }}>
                    <thead>
                      <tr style={{ borderBottom: '1px solid var(--border-color)', color: 'var(--text-secondary)', fontWeight: '600' }}>
                        <th style={{ padding: '0.75rem', width: '60px', textAlign: 'center' }}>Compare</th>
                        <th style={{ padding: '0.75rem' }}>Rank</th>
                        <th style={{ padding: '0.75rem' }}>Candidate</th>
                        <th style={{ padding: '0.75rem' }}>Final Match</th>
                        <th style={{ padding: '0.75rem' }}>NLP Score</th>
                        <th style={{ padding: '0.75rem' }}>SLM Score</th>
                        <th style={{ padding: '0.75rem' }}>Recommendation</th>
                        <th style={{ padding: '0.75rem', textAlign: 'right' }}>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {batchResults.map((item, index) => {
                        const isSelected = currentAnalysis && currentAnalysis.id === item.id;
                        const isChecked = selectedForCompare.includes(item.id);
                        return (
                          <tr 
                            key={item.id}
                            onClick={() => setCurrentAnalysis(item)}
                            style={{
                              borderBottom: '1px solid rgba(255,255,255,0.04)',
                              cursor: 'pointer',
                              background: isSelected ? 'rgba(99, 102, 241, 0.1)' : 'transparent',
                              transition: 'var(--transition)'
                            }}
                            className="leaderboard-row"
                          >
                            <td style={{ padding: '0.75rem', textAlign: 'center' }} onClick={(e) => e.stopPropagation()}>
                              <input 
                                type="checkbox" 
                                checked={isChecked}
                                onChange={(e) => handleToggleSelectForCompare(e, item.id)}
                                style={{ 
                                  cursor: 'pointer', 
                                  width: '16px', 
                                  height: '16px', 
                                  accentColor: 'var(--accent-primary)',
                                  borderRadius: '4px'
                                }}
                              />
                            </td>
                            <td style={{ padding: '0.75rem', fontWeight: '700' }}>#{index + 1}</td>
                            <td style={{ padding: '0.75rem', fontWeight: '600' }}>{item.candidate_name || "Unknown"}</td>
                            <td style={{ padding: '0.75rem' }}>
                              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                                <span style={{ fontWeight: '800', color: getScoreColor(item.final_score) }}>{Math.round(item.final_score)}%</span>
                                <div className="bar-track" style={{ width: '80px', height: '6px', margin: 0 }}>
                                  <div className="bar-fill" style={{ width: `${item.final_score}%`, backgroundColor: getScoreColor(item.final_score) }}></div>
                                </div>
                              </div>
                            </td>
                            <td style={{ padding: '0.75rem' }}>{Math.round(item.nlp_score)}%</td>
                            <td style={{ padding: '0.75rem' }}>{Math.round(item.slm_score)}%</td>
                            <td style={{ padding: '0.75rem' }}>
                              <span 
                                style={{ 
                                  fontSize: '0.75rem', fontWeight: '700', padding: '0.2rem 0.5rem', borderRadius: '4px',
                                  backgroundColor: getRecommendationColor(item.fitment_analysis.hiring_recommendation), color: '#fff'
                                }}
                              >
                                {item.fitment_analysis.hiring_recommendation}
                              </span>
                            </td>
                            <td style={{ padding: '0.75rem', textAlign: 'right' }}>
                              <button 
                                onClick={(e) => { e.stopPropagation(); setCurrentAnalysis(item); }}
                                style={{
                                  background: isSelected ? 'var(--accent-secondary)' : 'rgba(255,255,255,0.05)',
                                  border: 'none', color: '#fff', fontSize: '0.75rem', padding: '0.35rem 0.75rem', borderRadius: '6px', cursor: 'pointer'
                                }}
                              >
                                {isSelected ? "Selected" : "View Report"}
                              </button>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
            {/* Top Score Banner */}
            <div className="glass-card results-header-card">
              <div className="scores-section">
                {/* Radial gauge */}
                <div className="score-circle-wrapper">
                  <svg className="score-circle">
                    <defs>
                      <linearGradient id="scoreGradient" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stopColor="#6366f1" />
                        <stop offset="100%" stopColor="#06b6d4" />
                      </linearGradient>
                    </defs>
                    <circle className="score-circle-bg" cx="65" cy="65" r={radius} />
                    <circle 
                      className="score-circle-progress" 
                      cx="65" 
                      cy="65" 
                      r={radius} 
                      strokeDasharray={circumference} 
                      strokeDashoffset={strokeDashoffset} 
                      style={{ stroke: getScoreColor(currentAnalysis.final_score) }}
                    />
                  </svg>
                  <div className="score-number">
                    <span className="score-value">{Math.round(currentAnalysis.final_score)}</span>
                    <span className="score-label">MATCH</span>
                  </div>
                </div>

                {/* Sub Scores */}
                <div className="score-sub-bars">
                  <div className="score-bar-item">
                    <div className="bar-label-row">
                      <span className="bar-label">NLP Keywords (40%)</span>
                      <span className="bar-val">{Math.round(currentAnalysis.nlp_score)}%</span>
                    </div>
                    <div className="bar-track">
                      <div 
                        className="bar-fill" 
                        style={{ 
                          width: `${currentAnalysis.nlp_score}%`, 
                          backgroundColor: getScoreColor(currentAnalysis.nlp_score) 
                        }}
                      ></div>
                    </div>
                  </div>

                  <div className="score-bar-item">
                    <div className="bar-label-row">
                      <span className="bar-label">SLM Semantic (60%)</span>
                      <span className="bar-val">{Math.round(currentAnalysis.slm_score)}%</span>
                    </div>
                    <div className="bar-track">
                      <div 
                        className="bar-fill" 
                        style={{ 
                          width: `${currentAnalysis.slm_score}%`, 
                          backgroundColor: getScoreColor(currentAnalysis.slm_score) 
                        }}
                      ></div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Candidate Info and Rec */}
              <div className="fitment-info">
                <span className="info-candidate-name">{currentAnalysis.candidate_name || "Unknown"}</span>
                <span className="info-job-title">{currentAnalysis.job_title || "Position Match"}</span>
                <span 
                  className="badge-recommendation"
                  style={{ backgroundColor: getRecommendationColor(currentAnalysis.fitment_analysis.hiring_recommendation) }}
                >
                  {currentAnalysis.fitment_analysis.hiring_recommendation}
                </span>
              </div>
            </div>

            {/* Navigation Tabs */}
            <div className="tabs-header">
              <button 
                className={`tab-btn ${activeTab === 'fitment' ? 'active' : ''}`}
                onClick={() => setActiveTab('fitment')}
              >
                Fitment Assessment
              </button>
              <button 
                className={`tab-btn ${activeTab === 'profile' ? 'active' : ''}`}
                onClick={() => setActiveTab('profile')}
              >
                Extracted Profile
              </button>
              <button 
                className={`tab-btn ${activeTab === 'chat' ? 'active' : ''}`}
                onClick={() => setActiveTab('chat')}
              >
                💬 Ask AI Assistant
              </button>

            </div>

            {/* Tab Contents */}
            <div className="tab-content">
              {/* Tab 1: Fitment Analysis */}
              <div className={`tab-pane ${activeTab === 'fitment' ? 'active' : ''}`}>
                <div className="fitment-report-grid">
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                    <div className="glass-card summary-card">
                      <h3 className="card-title">Candidate Summary</h3>
                      <p>{currentAnalysis.fitment_analysis.candidate_summary}</p>
                    </div>

                    <div className="glass-card explanation-card">
                      <h3 className="card-title">Fitment Score Explanation</h3>
                      <p>{currentAnalysis.fitment_analysis.fitment_explanation}</p>
                    </div>
                  </div>

                  <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                    <div className="glass-card">
                      <h3 className="card-title">Key Strengths</h3>
                      <ul className="bullet-list">
                        {currentAnalysis.fitment_analysis.strengths.map((str, idx) => (
                          <li key={idx}>
                            <span className="icon-check">✓</span>
                            <span>{str}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div className="glass-card">
                      <h3 className="card-title" style={{ color: 'var(--color-danger)' }}>Missing Skills / Gaps</h3>
                      <ul className="bullet-list">
                        {currentAnalysis.fitment_analysis.missing_skills.length === 0 ? (
                          <li>
                            <span className="icon-check">✓</span>
                            <span>No critical gaps detected! Excellent alignment.</span>
                          </li>
                        ) : (
                          currentAnalysis.fitment_analysis.missing_skills.map((skill, idx) => (
                            <li key={idx}>
                              <span className="icon-cross">✗</span>
                              <span>{skill}</span>
                            </li>
                          ))
                        )}
                      </ul>
                    </div>
                  </div>

                  {/* Skills Alignment Comparison Card */}
                  {currentAnalysis.required_skills && currentAnalysis.required_skills.length > 0 && (
                    <div className="glass-card" style={{ gridColumn: 'span 2', marginTop: '0.5rem' }}>
                      <h3 className="card-title">🎯 Required Skills vs. Matched Skills</h3>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                        <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                          A direct mapping of critical skills requested in the Job Description against the skills identified in the candidate's profile.
                        </p>
                        
                        <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 0.8fr', gap: '2rem', alignItems: 'center' }}>
                          {/* Required skills listing */}
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                            <h4 style={{ fontSize: '0.9rem', color: 'var(--text-primary)', fontWeight: '600', marginBottom: '0.25rem' }}>
                              Required Skills Alignment
                            </h4>
                            <div className="skills-flex">
                              {currentAnalysis.required_skills.map((skill, idx) => {
                                const isMatched = currentAnalysis.matched_skills.includes(skill);
                                return (
                                  <span 
                                    key={idx} 
                                    className="skill-pill"
                                    style={{
                                      backgroundColor: isMatched ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.05)',
                                      borderColor: isMatched ? 'rgba(16, 185, 129, 0.3)' : 'rgba(239, 68, 68, 0.2)',
                                      color: isMatched ? 'var(--color-success)' : 'rgba(244, 63, 94, 0.8)',
                                      display: 'inline-flex',
                                      alignItems: 'center',
                                      gap: '0.25rem',
                                      fontSize: '0.75rem',
                                      padding: '0.25rem 0.6rem'
                                    }}
                                  >
                                    {isMatched ? '✓' : '✗'} {skill}
                                  </span>
                                );
                              })}
                            </div>
                          </div>

                          {/* Metric stats card */}
                          <div style={{ background: 'rgba(255, 255, 255, 0.01)', padding: '1.25rem', borderRadius: '12px', border: '1px solid var(--border-color)' }}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                              <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Skill Alignment Rate</span>
                              <span style={{ fontSize: '1.25rem', fontWeight: '800', color: getScoreColor((currentAnalysis.matched_skills.length / Math.max(1, currentAnalysis.required_skills.length)) * 100) }}>
                                {Math.round((currentAnalysis.matched_skills.length / Math.max(1, currentAnalysis.required_skills.length)) * 100)}%
                              </span>
                            </div>
                            <div className="bar-track" style={{ height: '8px', marginBottom: '0.75rem', marginInline: 0 }}>
                              <div 
                                className="bar-fill" 
                                style={{ 
                                  width: `${(currentAnalysis.matched_skills.length / Math.max(1, currentAnalysis.required_skills.length)) * 100}%`,
                                  backgroundColor: getScoreColor((currentAnalysis.matched_skills.length / Math.max(1, currentAnalysis.required_skills.length)) * 100)
                                }}
                              ></div>
                            </div>
                            <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', lineHeight: '1.4' }}>
                              Candidate possesses <strong>{currentAnalysis.matched_skills.length}</strong> of the <strong>{currentAnalysis.required_skills.length}</strong> key skills specified in the job description requirements.
                            </p>
                          </div>
                        </div>

                      </div>
                    </div>
                  )}

                  {/* Qualifications Alignment Comparison Card */}
                  {currentAnalysis.fitment_analysis.required_qualifications && currentAnalysis.fitment_analysis.required_qualifications.length > 0 && (() => {
                    const reqQuals = currentAnalysis.fitment_analysis.required_qualifications;
                    const matQuals = currentAnalysis.fitment_analysis.matching_qualifications || [];
                    
                    const matchedCount = reqQuals.filter(qual => 
                      matQuals.some(mq => mq.toLowerCase().includes(qual.toLowerCase()) || qual.toLowerCase().includes(mq.toLowerCase()))
                    ).length;
                    const totalCount = reqQuals.length;
                    const metRate = totalCount > 0 ? Math.round((matchedCount / totalCount) * 100) : 0;
                    
                    return (
                      <div className="glass-card" style={{ gridColumn: 'span 2', marginTop: '1rem' }}>
                        <h3 className="card-title">🎓 Required Qualifications vs. Matching Qualifications</h3>
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                          <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                            A direct mapping of critical credentials, degrees, and years of experience requested in the Job Description against the qualifications verified in the candidate's resume.
                          </p>
                          
                          <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 0.8fr', gap: '2rem', alignItems: 'center' }}>
                            {/* Required qualifications listing */}
                            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                              <h4 style={{ fontSize: '0.9rem', color: 'var(--text-primary)', fontWeight: '600', marginBottom: '0.5rem' }}>
                                Required Qualifications Checklist
                              </h4>
                              <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                                {reqQuals.map((qual, idx) => {
                                  const isMatched = matQuals.some(
                                    mq => mq.toLowerCase().includes(qual.toLowerCase()) || qual.toLowerCase().includes(mq.toLowerCase())
                                  );
                                  return (
                                    <div 
                                      key={idx} 
                                      style={{
                                        backgroundColor: isMatched ? 'rgba(16, 185, 129, 0.05)' : 'rgba(239, 68, 68, 0.03)',
                                        border: '1px solid ' + (isMatched ? 'rgba(16, 185, 129, 0.2)' : 'rgba(239, 68, 68, 0.1)'),
                                        color: isMatched ? 'var(--color-success)' : 'rgba(244, 63, 94, 0.8)',
                                        borderRadius: '8px',
                                        padding: '0.5rem 0.75rem',
                                        fontSize: '0.78rem',
                                        display: 'flex',
                                        alignItems: 'center',
                                        gap: '0.5rem',
                                        width: '100%',
                                        lineHeight: '1.4'
                                      }}
                                    >
                                      <span style={{ fontWeight: '800' }}>{isMatched ? '✓' : '✗'}</span>
                                      <span>{qual}</span>
                                    </div>
                                  );
                                })}
                              </div>
                            </div>

                            {/* Metric stats card */}
                            <div style={{ background: 'rgba(255, 255, 255, 0.01)', padding: '1.25rem', borderRadius: '12px', border: '1px solid var(--border-color)' }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                                <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Qualifications Met Rate</span>
                                <span style={{ fontSize: '1.25rem', fontWeight: '800', color: getScoreColor(metRate) }}>
                                  {metRate}%
                                </span>
                              </div>
                              <div className="bar-track" style={{ height: '8px', marginBottom: '0.75rem', marginInline: 0 }}>
                                <div 
                                  className="bar-fill" 
                                  style={{ 
                                    width: `${metRate}%`,
                                    backgroundColor: getScoreColor(metRate)
                                  }}
                                ></div>
                              </div>
                              <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)', lineHeight: '1.4' }}>
                                Candidate meets <strong>{matchedCount}</strong> of the <strong>{totalCount}</strong> requested qualifications (degrees, experience, or certifications) specified in the Job Description.
                              </p>
                            </div>
                          </div>
                        </div>
                      </div>
                    );
                  })()}

                  {/* Behavioral & Culture Fit Evaluation Card */}
                  {currentAnalysis.fitment_analysis.behavioral_analysis && (
                    <div className="glass-card" style={{ gridColumn: 'span 2', marginTop: '1rem' }}>
                      <h3 className="card-title">🧠 Behavioral & Culture Fit Evaluation</h3>
                      <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '1.25rem' }}>
                        A qualitative evaluation of the candidate's professional behaviors, team collaboration, leadership ownership, and environment compatibility based on their work history and soft skills.
                      </p>
                      
                      {(() => {
                        const behav = currentAnalysis.fitment_analysis.behavioral_analysis;
                        const rating = behav.culture_fit_rating || "Moderate Fit";
                        
                        let badgeColor = 'rgba(245, 158, 11, 0.1)';
                        let badgeBorder = 'rgba(245, 158, 11, 0.3)';
                        let badgeTextColor = 'var(--color-warning)';
                        
                        if (rating.toLowerCase().includes('strong')) {
                          badgeColor = 'rgba(16, 185, 129, 0.1)';
                          badgeBorder = 'rgba(16, 185, 129, 0.3)';
                          badgeTextColor = 'var(--color-success)';
                        } else if (rating.toLowerCase().includes('development') || rating.toLowerCase().includes('low') || rating.toLowerCase().includes('issue')) {
                          badgeColor = 'rgba(239, 68, 68, 0.1)';
                          badgeBorder = 'rgba(239, 68, 68, 0.3)';
                          badgeTextColor = 'var(--color-danger)';
                        }
                        
                        return (
                          <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                            {/* Header row with rating */}
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', backgroundColor: 'rgba(255, 255, 255, 0.02)', padding: '0.75rem 1.25rem', borderRadius: '12px', border: '1px solid var(--border-color)' }}>
                              <span style={{ fontSize: '0.85rem', color: 'var(--text-primary)', fontWeight: '600' }}>Culture Fit Rating</span>
                              <span 
                                style={{ 
                                  fontSize: '0.78rem', 
                                  fontWeight: '800', 
                                  padding: '0.3rem 0.75rem', 
                                  borderRadius: '20px', 
                                  backgroundColor: badgeColor, 
                                  border: `1px solid ${badgeBorder}`, 
                                  color: badgeTextColor,
                                  textTransform: 'uppercase',
                                  letterSpacing: '0.5px'
                                }}
                              >
                                {rating}
                              </span>
                            </div>
                            
                            {/* Behavioral Insights Grid */}
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '1.25rem' }}>
                              
                              <div style={{ background: 'rgba(255,255,255,0.01)', padding: '1rem', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.04)' }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                                  <span style={{ fontSize: '1.1rem' }}>🤝</span>
                                  <h4 style={{ fontSize: '0.85rem', color: 'var(--text-primary)', fontWeight: '700' }}>Soft Skills Alignment</h4>
                                </div>
                                <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', lineHeight: '1.5' }}>
                                  {behav.soft_skills_alignment || "Not evaluated"}
                                </p>
                              </div>

                              <div style={{ background: 'rgba(255,255,255,0.01)', padding: '1rem', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.04)' }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                                  <span style={{ fontSize: '1.1rem' }}>🏢</span>
                                  <h4 style={{ fontSize: '0.85rem', color: 'var(--text-primary)', fontWeight: '700' }}>Work Style & Environment Fit</h4>
                                </div>
                                <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', lineHeight: '1.5' }}>
                                  {behav.work_style_insights || "Not evaluated"}
                                </p>
                              </div>

                              <div style={{ background: 'rgba(255,255,255,0.01)', padding: '1rem', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.04)', gridColumn: 'span 1' }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                                  <span style={{ fontSize: '1.1rem' }}>👑</span>
                                  <h4 style={{ fontSize: '0.85rem', color: 'var(--text-primary)', fontWeight: '700' }}>Leadership & Ownership</h4>
                                </div>
                                <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', lineHeight: '1.5' }}>
                                  {behav.leadership_potential || "Not evaluated"}
                                </p>
                              </div>

                            </div>
                          </div>
                        );
                      })()}
                    </div>
                  )}

                </div>
              </div>

              {/* Tab 2: Candidate Profile */}
              <div className={`tab-pane ${activeTab === 'profile' ? 'active' : ''}`}>
                <div className="profile-grid">
                  <div className="glass-card profile-meta-card">
                    <div className="meta-item">
                      <span className="meta-label">Email</span>
                      <span className="meta-value">{currentAnalysis.candidate_email || "Not specified"}</span>
                    </div>
                    <div className="meta-item">
                      <span className="meta-label">Phone</span>
                      <span className="meta-value">{currentAnalysis.candidate_phone || "Not specified"}</span>
                    </div>
                    <div className="meta-item">
                      <span className="meta-label">Experience</span>
                      <span className="meta-value">{currentAnalysis.merged_profile.years_of_experience} Years</span>
                    </div>
                    <div className="meta-item">
                      <span className="meta-label">Target Resume File</span>
                      <span className="meta-value">{currentAnalysis.resume_filename}</span>
                    </div>
                  </div>

                  {/* Skills Column */}
                  <div className="glass-card skills-container">
                    <h3 className="card-title">Extracted Skills</h3>
                    
                    <div className="skills-subgroup">
                      <h4>Explicit Keywords (NLP)</h4>
                      <div className="skills-flex">
                        {currentAnalysis.merged_profile.skills_nlp.length === 0 ? (
                          <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>None matched</span>
                        ) : (
                          currentAnalysis.merged_profile.skills_nlp.map((s, idx) => (
                            <span key={idx} className="skill-pill">{s}</span>
                          ))
                        )}
                      </div>
                    </div>

                    <div className="skills-subgroup">
                      <h4>Implicit & Inferred Skills (SLM)</h4>
                      <div className="skills-flex">
                        {currentAnalysis.merged_profile.skills_slm_implicit.length === 0 ? (
                          <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>None inferred</span>
                        ) : (
                          currentAnalysis.merged_profile.skills_slm_implicit.map((s, idx) => (
                            <span key={idx} className="skill-pill implicit">{s}</span>
                          ))
                        )}
                      </div>
                    </div>

                    <div className="skills-subgroup">
                      <h4>Soft Skills & Other Competencies</h4>
                      <div className="skills-flex">
                        {currentAnalysis.merged_profile.soft_skills.map((s, idx) => (
                          <span key={idx} className="skill-pill" style={{ borderColor: 'rgba(59, 130, 246, 0.2)', color: '#93c5fd' }}>{s}</span>
                        ))}
                      </div>
                    </div>
                  </div>

                  {/* Work and Education Column */}
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                    <div className="glass-card">
                      <h3 className="card-title">Work Experience History</h3>
                      <div className="experience-list">
                        {currentAnalysis.merged_profile.experience.length === 0 ? (
                          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>No historical positions extracted.</p>
                        ) : (
                          currentAnalysis.merged_profile.experience.map((exp, idx) => (
                            <div key={idx} className="exp-item">
                              <div className="exp-role">{exp.role}</div>
                              <div className="exp-company">{exp.company}</div>
                              <div className="exp-duration">{exp.duration}</div>
                            </div>
                          ))
                        )}
                      </div>
                    </div>

                    <div className="glass-card">
                      <h3 className="card-title">Education & Academic History</h3>
                      <div className="education-list">
                        {currentAnalysis.merged_profile.education.length === 0 ? (
                          <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>No educational entries extracted.</p>
                        ) : (
                          currentAnalysis.merged_profile.education.map((edu, idx) => (
                            <div key={idx} className="edu-item">
                              <div className="edu-degree">{edu.degree}</div>
                              <div className="edu-school">{edu.institution}</div>
                              <div className="edu-year">{edu.year}</div>
                            </div>
                          ))
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Tab 3: Q&A Assistant Chat */}
              <div className={`tab-pane ${activeTab === 'chat' ? 'active' : ''}`}>
                <div className="chat-container">
                  <div className="chat-header">
                    <div className="chat-header-title">
                      <span>💬</span>
                      <span>AI Recruiter Assistant</span>
                    </div>
                    <span className="chat-header-subtitle">Evaluating {currentAnalysis.candidate_name || "Candidate"}</span>
                  </div>

                  <div className="chat-messages">
                    {chatMessages.length === 0 ? (
                      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-muted)', textAlign: 'center', gap: '0.5rem', padding: '2rem' }}>
                        <span style={{ fontSize: '2.5rem', opacity: 0.4 }}>🤖</span>
                        <h4 style={{ color: 'var(--text-primary)', fontWeight: '600' }}>Start a Conversation</h4>
                        <p style={{ fontSize: '0.8rem', maxWidth: '350px', lineHeight: '1.4' }}>
                          Ask specific details about the candidate's experience, verify skill presence, or ask the assistant to generate screening templates.
                        </p>
                      </div>
                    ) : (
                      chatMessages.map((msg, idx) => (
                        <div key={idx} className={`chat-message ${msg.role}`}>
                          <div className="chat-bubble" style={{ whiteSpace: 'pre-wrap' }}>
                            {msg.content}
                          </div>
                          <span className="chat-message-meta">
                            {msg.role === 'user' ? 'Recruiter' : 'AI Assistant'}
                          </span>
                        </div>
                      ))
                    )}

                    {chatLoading && (
                      <div className="chat-message assistant">
                        <div className="chat-bubble" style={{ display: 'flex', alignItems: 'center', minWidth: '60px', padding: '0.5rem 1rem' }}>
                          <div className="typing-dots">
                            <div className="typing-dot"></div>
                            <div className="typing-dot"></div>
                            <div className="typing-dot"></div>
                          </div>
                        </div>
                      </div>
                    )}
                    <div ref={messagesEndRef} />
                  </div>

                  <div className="chat-input-wrapper">
                    {/* Starter chips */}
                    <div className="starter-chips-container">
                      <span className="starter-chips-label">Suggested Prompts:</span>
                      <div className="starter-chips">
                        <button 
                          type="button"
                          className="starter-chip"
                          onClick={(e) => handleSendChatMessage(e, `Why was this candidate given a "${currentAnalysis.fitment_analysis.hiring_recommendation}" status?`)}
                          disabled={chatLoading}
                        >
                          Why "{currentAnalysis.fitment_analysis.hiring_recommendation}"?
                        </button>
                        <button 
                          type="button"
                          className="starter-chip"
                          onClick={(e) => handleSendChatMessage(e, `Draft a professional interview invitation email for this candidate.`)}
                          disabled={chatLoading}
                        >
                          Draft Invite Email
                        </button>
                        <button 
                          type="button"
                          className="starter-chip"
                          onClick={(e) => handleSendChatMessage(e, `Generate 3 specific technical screening questions I should ask this candidate based on their gaps.`)}
                          disabled={chatLoading}
                        >
                          Generate Screening Questions
                        </button>
                      </div>
                    </div>

                    <form onSubmit={handleSendChatMessage} className="chat-form">
                      <input 
                        type="text" 
                        className="chat-input"
                        placeholder={`Ask anything about ${currentAnalysis.candidate_name || 'this candidate'}...`}
                        value={chatInput}
                        onChange={(e) => setChatInput(e.target.value)}
                        disabled={chatLoading}
                      />
                      <button 
                        type="submit" 
                        className="chat-submit-btn"
                        disabled={chatLoading || !chatInput.trim()}
                      >
                        Send
                      </button>
                    </form>
                  </div>
                </div>
              </div>

            </div>
          </>
        )}
      </main>

      {/* Side-by-Side Comparison Modal */}
      {isCompareOpen && batchResults && (
        <div className="modal-overlay" onClick={() => setIsCompareOpen(false)}>
          <div className="compare-modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="compare-modal-header">
              <h2>⚖️ Side-by-Side Candidate Comparison</h2>
              <button className="compare-close-btn" onClick={() => setIsCompareOpen(false)}>Close</button>
            </div>
            
            <div className="compare-matrix-grid">
              {(() => {
                // Filter the candidates that are currently selected for comparison
                const candidatesToCompare = batchResults.filter(c => selectedForCompare.includes(c.id));
                
                return candidatesToCompare.map((candidate, idx) => {
                  const fit = candidate.fitment_analysis;
                  const behav = fit.behavioral_analysis || {};
                  
                  return (
                    <div key={candidate.id} className="compare-column glass-card">
                      {/* Name Card Header */}
                      <div className="compare-candidate-header">
                        <span className="compare-rank">Rank #{batchResults.findIndex(r => r.id === candidate.id) + 1}</span>
                        <h3>{candidate.candidate_name}</h3>
                        <span 
                          className="compare-badge" 
                          style={{ backgroundColor: getRecommendationColor(fit.hiring_recommendation) }}
                        >
                          {fit.hiring_recommendation}
                        </span>
                      </div>

                      {/* Scores Metrics Section */}
                      <div className="compare-section">
                        <h4>Scores & Ratings</h4>
                        <div className="compare-score-row">
                          <span className="compare-score-label">Final Match</span>
                          <span className="compare-score-val" style={{ color: getScoreColor(candidate.final_score) }}>
                            {Math.round(candidate.final_score)}%
                          </span>
                        </div>
                        <div className="compare-score-row">
                          <span className="compare-score-label">NLP Keyword Match</span>
                          <span className="compare-score-val">{Math.round(candidate.nlp_score)}%</span>
                        </div>
                        <div className="compare-score-row">
                          <span className="compare-score-label">SLM Semantic Fit</span>
                          <span className="compare-score-val">{Math.round(candidate.slm_score)}%</span>
                        </div>
                      </div>

                      {/* Strengths List */}
                      <div className="compare-section">
                        <h4>Key Strengths</h4>
                        <ul className="compare-list scrollable-compare-list">
                          {fit.strengths.map((str, sIdx) => (
                            <li key={sIdx}>{str}</li>
                          ))}
                        </ul>
                      </div>

                      {/* Qualifications List */}
                      <div className="compare-section">
                        <h4>Qualifications Checklist</h4>
                        <div className="compare-score-row" style={{ marginBottom: '0.5rem' }}>
                          <span className="compare-score-label">Match Rate</span>
                          <span className="compare-score-val">
                            {fit.matching_qualifications.length} / {fit.required_qualifications.length}
                          </span>
                        </div>
                        <ul className="compare-list scrollable-compare-list">
                          {fit.required_qualifications.map((q, qIdx) => {
                            const isMet = fit.matching_qualifications.includes(q);
                            return (
                              <li key={qIdx} style={{ opacity: isMet ? 1 : 0.45 }}>
                                {isMet ? '✅' : '❌'} {q}
                              </li>
                            );
                          })}
                        </ul>
                      </div>

                      {/* Gaps List */}
                      <div className="compare-section">
                        <h4>Missing Skills & Gaps</h4>
                        {fit.missing_skills.length === 0 ? (
                          <div className="compare-no-gaps">No gaps identified</div>
                        ) : (
                          <ul className="compare-list scrollable-compare-list gap-list">
                            {fit.missing_skills.map((gap, gIdx) => (
                              <li key={gIdx} className="compare-gap-item">{gap}</li>
                            ))}
                          </ul>
                        )}
                      </div>

                      {/* Behavioral & Culture Fit */}
                      <div className="compare-section" style={{ borderBottom: 'none' }}>
                        <h4>Culture & Environment</h4>
                        <div className="compare-score-row" style={{ marginBottom: '0.5rem' }}>
                          <span className="compare-score-label">Culture Rating</span>
                          <span className="compare-score-val" style={{ fontWeight: '700' }}>
                            {behav.culture_fit_rating || "Moderate Fit"}
                          </span>
                        </div>
                        <p style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', lineHeight: '1.4' }}>
                          <strong>Work Style:</strong> {behav.work_style_insights || "Not evaluated"}
                        </p>
                      </div>

                    </div>
                  );
                });
              })()}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
