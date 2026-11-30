import { useEffect, useRef, useState } from 'react';

const PALETTE = [
  '#ffffff', '#000000', '#7e2553', '#008751', '#ab5236', '#5f574f', '#c2c3c7', '#1d2b53',
  '#ff004d', '#ffa300', '#ffec27', '#00e436', '#29adff', '#83769c', '#ff77a8', '#ffccaa',
];
const PALETTE_RGB = PALETTE.map((hex) => [1, 3, 5].map((start) => parseInt(hex.slice(start, start + 2), 16)));
const RECONNECT_DELAY_MS = 1000;

export default function App() {
  const canvasRef = useRef(null);
  const canvasState = useRef({ size: 0, colors: new Uint8Array(0) });
  const [shapes, setShapes] = useState({});
  const [shape, setShape] = useState('heart');
  const [text, setText] = useState('HI');
  const [color, setColor] = useState(8);
  const [nickname, setNickname] = useState(() => localStorage.getItem('nickname') ?? '');
  const [status, setStatus] = useState('연결 중');

  function render(preview) {
    const { size, colors } = canvasState.current;
    if (!size) return;
    const ctx = canvasRef.current.getContext('2d');
    const image = ctx.createImageData(size, size);
    for (let idx = 0; idx < colors.length; idx++) {
      image.data.set(PALETTE_RGB[colors[idx]], idx * 4);
      image.data[idx * 4 + 3] = 255;
    }
    ctx.putImageData(image, 0, 0);
    if (preview) {
      ctx.globalAlpha = 0.5;
      ctx.fillStyle = PALETTE[color];
      for (const [dx, dy] of shapes[shape] ?? []) ctx.fillRect(preview.x + dx, preview.y + dy, 1, 1);
      ctx.globalAlpha = 1;
    }
  }

  useEffect(() => {
    fetch('/api/shapes').then((res) => res.json()).then(setShapes);
  }, []);

  useEffect(() => {
    let socket;
    let reconnectTimer;
    let closed = false;

    async function connect() {
      const protocol = location.protocol === 'https:' ? 'wss' : 'ws';
      socket = new WebSocket(`${protocol}://${location.host}/ws`);
      socket.onopen = async () => {
        // 끊겨 있던 동안의 변경을 놓치지 않도록 연결될 때마다 전체 상태를 다시 받는다
        const canvas = await fetch('/api/canvas').then((res) => res.json());
        canvasState.current = { size: canvas.size, colors: Uint8Array.from(canvas.colors) };
        canvasRef.current.width = canvasRef.current.height = canvas.size;
        render();
        setStatus('연결됨');
      };
      socket.onmessage = (event) => {
        const { color: stampColor, pixels } = JSON.parse(event.data);
        const { size, colors } = canvasState.current;
        for (const [x, y] of pixels) colors[y * size + x] = stampColor;
        render();
      };
      socket.onclose = () => {
        if (closed) return;
        setStatus('연결 끊김, 재연결 중');
        reconnectTimer = setTimeout(connect, RECONNECT_DELAY_MS);
      };
    }

    connect();
    return () => {
      closed = true;
      clearTimeout(reconnectTimer);
      socket.close();
    };
  }, []);

  function pixelAt(event) {
    const rect = event.currentTarget.getBoundingClientRect();
    const scale = canvasState.current.size / rect.width;
    return {
      x: Math.floor((event.clientX - rect.left) * scale),
      y: Math.floor((event.clientY - rect.top) * scale),
    };
  }

  async function stamp(event) {
    if (!nickname.trim()) return setStatus('닉네임을 먼저 입력하세요');
    const res = await fetch('/api/stamps', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nickname: nickname.trim(), shape, text, color, ...pixelAt(event) }),
    });
    if (res.status === 409) setStatus('deadlock으로 실패, 다시 찍어 보세요');
    else if (!res.ok) setStatus(`실패 (${res.status})`);
    else setStatus('연결됨');
  }

  return (
    <main>
      <div className="controls">
        <input
          placeholder="닉네임"
          maxLength={20}
          value={nickname}
          onChange={(event) => {
            setNickname(event.target.value);
            localStorage.setItem('nickname', event.target.value);
          }}
        />
        <select value={shape} onChange={(event) => setShape(event.target.value)}>
          {[...Object.keys(shapes), 'text'].map((name) => (
            <option key={name}>{name}</option>
          ))}
        </select>
        {shape === 'text' && (
          <input
            placeholder="영문·숫자"
            maxLength={12}
            value={text}
            onChange={(event) => setText(event.target.value.toUpperCase().replace(/[^A-Z0-9 ]/g, ''))}
          />
        )}
        <div className="palette">
          {PALETTE.map((hex, idx) => (
            <button
              key={hex}
              aria-label={`색 ${idx}`}
              aria-pressed={idx === color}
              style={{ background: hex }}
              onClick={() => setColor(idx)}
            />
          ))}
        </div>
        <span role="status">{status}</span>
      </div>
      <canvas
        ref={canvasRef}
        onClick={stamp}
        onMouseMove={(event) => render(pixelAt(event))}
        onMouseLeave={() => render()}
      />
    </main>
  );
}
