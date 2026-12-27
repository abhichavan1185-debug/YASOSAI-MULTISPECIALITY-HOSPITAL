/**
 * MessageBubble – Premium chat bubble with markdown-like rendering,
 * copy, speak, and pending action confirmation.
 */
import { useState } from 'react';
import { Bot, Check, Copy, User, Volume2 } from 'lucide-react';

function renderContent(text) {
  if (!text) return null;
  // Simple markdown: bold (**), code blocks (```), inline code (`), bullet lists
  const lines = text.split('\n');
  const out = [];
  let codeBlock = false;
  let codeBuf = [];
  let key = 0;

  for (const line of lines) {
    if (line.startsWith('```')) {
      if (codeBlock) {
        out.push(<pre key={key++} className="ai-code-block"><code>{codeBuf.join('\n')}</code></pre>);
        codeBuf = [];
        codeBlock = false;
      } else {
        codeBlock = true;
      }
      continue;
    }
    if (codeBlock) { codeBuf.push(line); continue; }

    // Bullet list
    if (line.match(/^[-*•]\s/)) {
      out.push(<li key={key++} className="ai-li">{parseLine(line.slice(2))}</li>);
      continue;
    }
    // Numbered list
    if (line.match(/^\d+\.\s/)) {
      out.push(<li key={key++} className="ai-li">{parseLine(line.replace(/^\d+\.\s/, ''))}</li>);
      continue;
    }
    // Heading
    if (line.startsWith('### ')) {
      out.push(<h4 key={key++} className="ai-h4">{parseLine(line.slice(4))}</h4>);
      continue;
    }
    if (line.startsWith('## ')) {
      out.push(<h3 key={key++} className="ai-h3">{parseLine(line.slice(3))}</h3>);
      continue;
    }
    // Empty line
    if (!line.trim()) { out.push(<br key={key++} />); continue; }
    out.push(<p key={key++} className="ai-p">{parseLine(line)}</p>);
  }
  return out;
}

function parseLine(text) {
  // Bold **text** and inline `code`
  const parts = [];
  const re = /(\*\*[^*]+\*\*|`[^`]+`)/g;
  let last = 0;
  let m;
  let k = 0;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) parts.push(text.slice(last, m.index));
    if (m[0].startsWith('**')) {
      parts.push(<strong key={k++}>{m[0].slice(2, -2)}</strong>);
    } else {
      parts.push(<code key={k++} className="ai-inline-code">{m[0].slice(1, -1)}</code>);
    }
    last = m.index + m[0].length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return parts.length ? parts : text;
}

export default function MessageBubble({ msg, onSpeak }) {
  const [copied, setCopied] = useState(false);
  const isUser = msg.role === 'user';

  const copy = () => {
    navigator.clipboard?.writeText(msg.content || '').then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    });
  };

  return (
    <div className={`msg-row ${isUser ? 'msg-user' : 'msg-ai'}`}>
      <div className="msg-avatar">
        {isUser ? <User size={15} /> : <Bot size={15} />}
      </div>
      <div className="msg-bubble">
        <div className="msg-content">
          {isUser ? (
            <p className="ai-p">{msg.content}</p>
          ) : (
            renderContent(msg.content)
          )}
        </div>
        {!isUser && msg.content && (
          <div className="msg-actions">
            {msg.is_ai_generated && (
              <span className="msg-tag">AI · verify before acting</span>
            )}
            <button className="msg-action-btn" onClick={copy} title="Copy response">
              {copied ? <Check size={12} /> : <Copy size={12} />}
            </button>
            {onSpeak && (
              <button className="msg-action-btn" onClick={() => onSpeak(msg.content)} title="Read aloud">
                <Volume2 size={12} />
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
