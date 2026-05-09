import React, { useRef, useState, useEffect, useCallback } from 'react';

/* ── constants ──────────────────────────────────────────────────────────── */
const API_BASE = process.env.REACT_APP_API_URL || '';
const SESSION_ID = `session-${Date.now()}`;
const WS_URL = `${API_BASE.replace(/^http/, 'ws')}/api/v1/ws/${SESSION_ID}`;
const STREAM_URL = `${API_BASE}/api/v1/stream/${SESSION_ID}`;
const ROI_URL  = `${API_BASE}/api/v1/roi/${SESSION_ID}`;
const CAPTURE_FPS = 15;

/* ── styles ─────────────────────────────────────────────────────────────── */
const css = `
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :root {
    --bg:      #07070d;
    --surface: #0e0e1a;
    --border:  #1f1f35;
    --accent:  #00ff88;
    --accent2: #7b5ea7;
    --text:    #e8e8f0;
    --muted:   #5a5a7a;
    --danger:  #ff4466;
    --font-mono: 'Space Mono', monospace;
    --font-ui:   'Syne', sans-serif;
  }

  body { background: var(--bg); color: var(--text); font-family: var(--font-ui); }

  .app {
    min-height: 100vh;
    display: grid;
    grid-template-rows: auto 1fr auto;
  }

  /* ── Header ── */
  header {
    border-bottom: 1px solid var(--border);
    padding: 14px 28px;
    display: flex;
    align-items: center;
    gap: 16px;
    background: var(--surface);
  }
  .logo {
    font-size: 1.25rem;
    font-weight: 800;
    letter-spacing: -0.5px;
    color: var(--accent);
  }
  .logo span { color: var(--text); }
  .session-badge {
    font-family: var(--font-mono);
    font-size: 0.65rem;
    color: var(--muted);
    background: var(--bg);
    border: 1px solid var(--border);
    padding: 3px 8px;
    border-radius: 4px;
    letter-spacing: 0.5px;
  }
  .status-dot {
    width: 8px; height: 8px;
    border-radius: 50%;
    background: var(--muted);
    transition: background 0.3s;
    margin-left: auto;
    box-shadow: 0 0 0 2px transparent;
  }
  .status-dot.live {
    background: var(--accent);
    box-shadow: 0 0 8px var(--accent);
    animation: pulse 1.5s infinite;
  }
  @keyframes pulse {
    0%,100% { box-shadow: 0 0 4px var(--accent); }
    50%      { box-shadow: 0 0 14px var(--accent); }
  }
  .status-text { font-size: 0.75rem; color: var(--muted); font-family: var(--font-mono); }

  /* ── Main layout ── */
  main {
    display: grid;
    grid-template-columns: 1fr 340px;
    gap: 0;
    overflow: hidden;
  }

  /* ── Video panel ── */
  .video-panel {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 32px;
    gap: 20px;
    border-right: 1px solid var(--border);
    background:
      radial-gradient(ellipse at 20% 80%, rgba(123,94,167,0.07) 0%, transparent 60%),
      radial-gradient(ellipse at 80% 20%, rgba(0,255,136,0.05) 0%, transparent 60%),
      var(--bg);
  }

  .feed-wrapper {
    position: relative;
    width: 100%;
    max-width: 700px;
    aspect-ratio: 4/3;
    background: #000;
    border-radius: 8px;
    overflow: hidden;
    border: 1px solid var(--border);
    box-shadow: 0 0 40px rgba(0,0,0,0.5);
  }

  .feed-wrapper video,
  .feed-wrapper img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }

  .feed-overlay {
    position: absolute;
    inset: 0;
    pointer-events: none;
  }

  /* ROI overlay on local video preview */
  .roi-overlay-box {
    position: absolute;
    border: 3px solid var(--accent);
    box-shadow: 0 0 12px rgba(0,255,136,0.4), inset 0 0 12px rgba(0,255,136,0.05);
    border-radius: 2px;
    transition: all 0.08s linear;
  }

  .corner {
    position: absolute;
    width: 10px; height: 10px;
    border-color: var(--accent);
    border-style: solid;
  }
  .corner.tl { top: -3px; left: -3px; border-width: 3px 0 0 3px; }
  .corner.tr { top: -3px; right: -3px; border-width: 3px 3px 0 0; }
  .corner.bl { bottom: -3px; left: -3px; border-width: 0 0 3px 3px; }
  .corner.br { bottom: -3px; right: -3px; border-width: 0 3px 3px 0; }

  .conf-badge {
    position: absolute;
    top: -22px; left: 0;
    font-family: var(--font-mono);
    font-size: 0.6rem;
    color: var(--accent);
    background: rgba(0,0,0,0.7);
    padding: 1px 5px;
    letter-spacing: 1px;
  }

  .no-feed-msg {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    color: var(--muted);
    font-family: var(--font-mono);
    font-size: 0.75rem;
    gap: 8px;
  }
  .no-feed-msg svg { opacity: 0.3; }

  /* Mode switcher */
  .mode-tabs {
    display: flex;
    gap: 0;
    border: 1px solid var(--border);
    border-radius: 6px;
    overflow: hidden;
  }
  .mode-tab {
    padding: 8px 20px;
    background: transparent;
    border: none;
    color: var(--muted);
    font-family: var(--font-ui);
    font-size: 0.8rem;
    font-weight: 700;
    cursor: pointer;
    letter-spacing: 0.5px;
    transition: all 0.2s;
  }
  .mode-tab.active {
    background: var(--accent);
    color: #000;
  }
  .mode-tab:not(.active):hover { background: var(--border); color: var(--text); }

  .controls { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; justify-content: center; }

  .btn {
    font-family: var(--font-ui);
    font-weight: 700;
    font-size: 0.8rem;
    letter-spacing: 0.5px;
    padding: 10px 22px;
    border-radius: 6px;
    border: none;
    cursor: pointer;
    transition: all 0.15s;
  }
  .btn-primary { background: var(--accent); color: #000; }
  .btn-primary:hover { filter: brightness(1.1); }
  .btn-danger  { background: var(--danger); color: #fff; }
  .btn-danger:hover  { filter: brightness(1.1); }
  .btn:disabled { opacity: 0.4; cursor: not-allowed; }

  /* ── Sidebar ── */
  .sidebar {
    display: flex;
    flex-direction: column;
    overflow: hidden;
    background: var(--surface);
  }

  .sidebar-section {
    padding: 20px;
    border-bottom: 1px solid var(--border);
  }
  .section-title {
    font-family: var(--font-mono);
    font-size: 0.6rem;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 14px;
  }

  /* Live stats */
  .stat-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
  }
  .stat-card {
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 10px 12px;
  }
  .stat-label { font-family: var(--font-mono); font-size: 0.55rem; color: var(--muted); letter-spacing: 1px; text-transform: uppercase; }
  .stat-value { font-family: var(--font-mono); font-size: 1rem; font-weight: 700; color: var(--accent); margin-top: 3px; }
  .stat-value.detected { color: var(--accent); }
  .stat-value.not-detected { color: var(--danger); }

  /* ROI table */
  .roi-list {
    flex: 1;
    overflow-y: auto;
    scrollbar-width: thin;
    scrollbar-color: var(--border) transparent;
  }
  .roi-table {
    width: 100%;
    border-collapse: collapse;
    font-family: var(--font-mono);
    font-size: 0.6rem;
  }
  .roi-table th {
    position: sticky;
    top: 0;
    background: var(--surface);
    color: var(--muted);
    letter-spacing: 1px;
    text-align: left;
    padding: 8px 12px;
    border-bottom: 1px solid var(--border);
    font-weight: 400;
  }
  .roi-table td {
    padding: 6px 12px;
    border-bottom: 1px solid rgba(31,31,53,0.5);
    color: var(--text);
  }
  .roi-table tr:hover td { background: rgba(0,255,136,0.04); }
  .conf-bar {
    display: inline-block;
    height: 4px;
    border-radius: 2px;
    background: var(--accent);
    vertical-align: middle;
    margin-right: 4px;
  }
  .empty-state {
    padding: 30px;
    text-align: center;
    color: var(--muted);
    font-family: var(--font-mono);
    font-size: 0.65rem;
    line-height: 1.8;
  }

  /* Error banner */
  .error-banner {
    background: rgba(255,68,102,0.1);
    border: 1px solid var(--danger);
    color: var(--danger);
    font-family: var(--font-mono);
    font-size: 0.7rem;
    padding: 10px 16px;
    border-radius: 6px;
    margin: 0 20px 16px;
  }

  /* Footer */
  footer {
    border-top: 1px solid var(--border);
    padding: 10px 28px;
    display: flex;
    align-items: center;
    gap: 12px;
    background: var(--surface);
    font-family: var(--font-mono);
    font-size: 0.6rem;
    color: var(--muted);
  }
  footer a { color: var(--accent2); text-decoration: none; }

  @media (max-width: 900px) {
    main { grid-template-columns: 1fr; }
    .sidebar { max-height: 45vh; }
  }
`;

/* ── Component ─────────────────────────────────────────────────────────── */
export default function App() {
  // Refs
  const videoRef   = useRef(null);
  const canvasRef  = useRef(null);
  const wsRef      = useRef(null);
  const timerRef   = useRef(null);
  const streamRef  = useRef(null);

  // State
  const [mode, setMode]           = useState('camera');  // 'camera' | 'stream'
  const [streaming, setStreaming] = useState(false);
  const [wsStatus, setWsStatus]   = useState('idle');    // idle|connecting|live|error
  const [liveRoi, setLiveRoi]     = useState(null);
  const [frameCount, setFrameCount] = useState(0);
  const [roiHistory, setRoiHistory] = useState([]);
  const [error, setError]         = useState(null);

  /* ── Derived ── */
  const isLive = wsStatus === 'live';

  /* ── Cleanup ── */
  const stopAll = useCallback(() => {
    clearInterval(timerRef.current);
    if (wsRef.current) { wsRef.current.close(); wsRef.current = null; }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(t => t.stop());
      streamRef.current = null;
    }
    if (videoRef.current) videoRef.current.srcObject = null;
    setStreaming(false);
    setWsStatus('idle');
    setLiveRoi(null);
  }, []);

  useEffect(() => () => stopAll(), [stopAll]);

  /* ── Start camera mode ── */
  const startCamera = async () => {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
      streamRef.current = stream;
      videoRef.current.srcObject = stream;
      await videoRef.current.play();

      // WebSocket
      setWsStatus('connecting');
      const ws = new WebSocket(WS_URL);
      ws.binaryType = 'arraybuffer';
      wsRef.current = ws;

      ws.onopen = () => {
        setWsStatus('live');
        setStreaming(true);
        // Capture loop
        timerRef.current = setInterval(() => captureAndSend(ws), 1000 / CAPTURE_FPS);
      };

      ws.onmessage = (e) => {
        const data = JSON.parse(e.data);
        setFrameCount(data.frame);
        setLiveRoi(data.roi ? { ...data.roi, confidence: data.confidence } : null);
        if (data.roi) {
          setRoiHistory(h => [{
            frame: data.frame,
            x: data.roi.x.toFixed(3),
            y: data.roi.y.toFixed(3),
            w: data.roi.w.toFixed(3),
            h: data.roi.h.toFixed(3),
            conf: (data.confidence * 100).toFixed(0),
          }, ...h.slice(0, 99)]);
        }
      };

      ws.onerror = () => { setWsStatus('error'); setError('WebSocket connection failed.'); };
      ws.onclose = () => { setWsStatus('idle'); clearInterval(timerRef.current); };

    } catch (err) {
      setError(`Camera error: ${err.message}`);
    }
  };

  const captureAndSend = (ws) => {
    if (!videoRef.current || !canvasRef.current) return;
    if (ws.readyState !== WebSocket.OPEN) return;
    const video = videoRef.current;
    const canvas = canvasRef.current;
    canvas.width  = video.videoWidth  || 640;
    canvas.height = video.videoHeight || 480;
    canvas.getContext('2d').drawImage(video, 0, 0);
    canvas.toBlob(blob => {
      if (blob) blob.arrayBuffer().then(buf => ws.send(buf));
    }, 'image/jpeg', 0.8);
  };

  /* ── Fetch ROI history from API ── */
  const fetchRoiHistory = async () => {
    try {
      const r = await fetch(`${ROI_URL}?limit=50`);
      if (!r.ok) return;
      const data = await r.json();
      setRoiHistory(data.items.map(i => ({
        frame: i.frame_number,
        x: i.x.toFixed(3), y: i.y.toFixed(3),
        w: i.width.toFixed(3), h: i.height.toFixed(3),
        conf: i.confidence ? (i.confidence * 100).toFixed(0) : '—',
      })).reverse());
    } catch {}
  };

  useEffect(() => {
    if (!streaming) return;
    const t = setInterval(fetchRoiHistory, 3000);
    return () => clearInterval(t);
  }, [streaming]);

  /* ── ROI overlay on local preview ── */
  const roiStyle = liveRoi && videoRef.current ? (() => {
    const vw = videoRef.current.clientWidth;
    const vh = videoRef.current.clientHeight;
    return {
      left:   `${liveRoi.x * vw}px`,
      top:    `${liveRoi.y * vh}px`,
      width:  `${liveRoi.w * vw}px`,
      height: `${liveRoi.h * vh}px`,
    };
  })() : null;

  return (
    <>
      <style>{css}</style>
      <div className="app">
        {/* Header */}
        <header>
          <div className="logo">Face<span>Stream</span></div>
          <div className="session-badge">{SESSION_ID}</div>
          <span className="status-text" style={{ marginLeft: 'auto', marginRight: 6 }}>
            {wsStatus.toUpperCase()}
          </span>
          <div className={`status-dot ${isLive ? 'live' : ''}`} />
        </header>

        {/* Main */}
        <main>
          {/* ── Video panel ── */}
          <div className="video-panel">
            {error && <div className="error-banner">⚠ {error}</div>}

            {/* Mode tabs */}
            <div className="mode-tabs">
              <button className={`mode-tab ${mode === 'camera' ? 'active' : ''}`}
                onClick={() => { stopAll(); setMode('camera'); }}>
                CAMERA
              </button>
              <button className={`mode-tab ${mode === 'stream' ? 'active' : ''}`}
                onClick={() => { stopAll(); setMode('stream'); }}>
                MJPEG STREAM
              </button>
            </div>

            {/* Feed */}
            <div className="feed-wrapper">
              {mode === 'camera' ? (
                <>
                  <video ref={videoRef} muted playsInline autoPlay
                    style={{ display: streaming ? 'block' : 'none' }} />
                  {!streaming && (
                    <div className="no-feed-msg">
                      <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                        <rect x="2" y="7" width="15" height="11" rx="2"/><path d="M17 9l5-3v12l-5-3"/>
                      </svg>
                      <span>Camera inactive</span>
                    </div>
                  )}
                  {/* ROI overlay */}
                  {streaming && roiStyle && (
                    <div className="feed-overlay">
                      <div className="roi-overlay-box" style={roiStyle}>
                        <div className="corner tl" /><div className="corner tr" />
                        <div className="corner bl" /><div className="corner br" />
                        {liveRoi?.confidence && (
                          <div className="conf-badge">{(liveRoi.confidence * 100).toFixed(0)}%</div>
                        )}
                      </div>
                    </div>
                  )}
                  <canvas ref={canvasRef} style={{ display: 'none' }} />
                </>
              ) : (
                /* MJPEG stream viewer */
                streaming
                  ? <img src={STREAM_URL} alt="Annotated stream"
                      onError={() => setError('Stream unavailable. Start a camera session first.')} />
                  : <div className="no-feed-msg">
                      <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                        <circle cx="12" cy="12" r="10"/><path d="M10 8l6 4-6 4V8z"/>
                      </svg>
                      <span>Click Start to load MJPEG stream</span>
                    </div>
              )}
            </div>

            {/* Controls */}
            <div className="controls">
              {!streaming ? (
                <button className="btn btn-primary"
                  onClick={() => mode === 'camera' ? startCamera() : setStreaming(true)}>
                  ▶ START {mode === 'camera' ? 'CAMERA' : 'STREAM'}
                </button>
              ) : (
                <button className="btn btn-danger" onClick={stopAll}>■ STOP</button>
              )}
              <button className="btn" style={{ background: 'var(--border)', color: 'var(--text)' }}
                onClick={fetchRoiHistory} disabled={!streaming}>
                ↻ REFRESH ROI
              </button>
            </div>
          </div>

          {/* ── Sidebar ── */}
          <div className="sidebar">
            {/* Live stats */}
            <div className="sidebar-section">
              <div className="section-title">// live stats</div>
              <div className="stat-grid">
                <div className="stat-card">
                  <div className="stat-label">Frames</div>
                  <div className="stat-value">{frameCount}</div>
                </div>
                <div className="stat-card">
                  <div className="stat-label">Face</div>
                  <div className={`stat-value ${liveRoi ? 'detected' : 'not-detected'}`}>
                    {liveRoi ? 'DETECTED' : 'NONE'}
                  </div>
                </div>
                {liveRoi && <>
                  <div className="stat-card">
                    <div className="stat-label">Confidence</div>
                    <div className="stat-value">{(liveRoi.confidence * 100).toFixed(0)}%</div>
                  </div>
                  <div className="stat-card">
                    <div className="stat-label">Box W×H</div>
                    <div className="stat-value" style={{ fontSize: '0.75rem' }}>
                      {liveRoi.w.toFixed(2)} × {liveRoi.h.toFixed(2)}
                    </div>
                  </div>
                </>}
              </div>
            </div>

            {/* ROI History */}
            <div className="sidebar-section" style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
              <div className="section-title">// roi history</div>
              <div className="roi-list">
                {roiHistory.length === 0 ? (
                  <div className="empty-state">
                    No ROI records yet.<br/>Start camera to begin detection.
                  </div>
                ) : (
                  <table className="roi-table">
                    <thead>
                      <tr>
                        <th>Frame</th>
                        <th>X</th>
                        <th>Y</th>
                        <th>Conf</th>
                      </tr>
                    </thead>
                    <tbody>
                      {roiHistory.map((r, i) => (
                        <tr key={i}>
                          <td>{r.frame}</td>
                          <td>{r.x}</td>
                          <td>{r.y}</td>
                          <td>
                            <span className="conf-bar" style={{ width: `${r.conf}%`, maxWidth: 30 }} />
                            {r.conf}%
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>
          </div>
        </main>

        {/* Footer */}
        <footer>
          <span>FaceStream v1.0 · MediaPipe + Pillow · No OpenCV</span>
          <span style={{ marginLeft: 'auto' }}>
            <a href={`${API_BASE}/docs`} target="_blank" rel="noreferrer">API Docs ↗</a>
          </span>
        </footer>
      </div>
    </>
  );
}
