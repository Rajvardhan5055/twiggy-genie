import { Fragment, useEffect, useRef } from "react";
import { AI_STARTER_PROMPTS } from "../data/cuisines";

function renderFormattedLine(text) {
  const tokens = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return tokens.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={idx}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code key={idx} className="chat-code">
          {part.slice(1, -1)}
        </code>
      );
    }
    return <Fragment key={idx}>{part}</Fragment>;
  });
}

function FormattedMessage({ content }) {
  const lines = (content || "").split("\n");
  return (
    <div className="chat-formatted">
      {lines.map((line, i) => (
        <p key={i} className={line.trim() === "" ? "chat-spacer" : ""}>
          {renderFormattedLine(line)}
        </p>
      ))}
    </div>
  );
}

export function AiChatDrawer({
  open,
  onClose,
  chatInput,
  setChatInput,
  chatMessages,
  chatLoading,
  onSendMessage,
  onResetChat,
}) {
  const scrollRef = useRef(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [chatMessages, chatLoading, open]);

  if (!open) return null;

  return (
    <div className="drawer-backdrop" role="dialog" aria-modal="true" onClick={onClose}>
      <aside
        className="drawer-panel drawer-ai"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="drawer-header">
          <div className="ai-header-left">
            <span className="ai-avatar-sm">✨</span>
            <div>
              <p className="eyebrow">MCP-GROUNDED ASSISTANT</p>
              <h2>Twiggy Genie</h2>
            </div>
          </div>

          <div className="ai-header-actions">
            <button
              type="button"
              className="btn-soft"
              onClick={onResetChat}
              disabled={chatLoading}
            >
              New chat
            </button>
            <button
              type="button"
              className="icon-close"
              onClick={onClose}
              aria-label="Close AI chat"
            >
              ✕
            </button>
          </div>
        </div>

        <div className="chat-stream" ref={scrollRef}>
          {chatMessages.length === 0 ? (
            <div className="chat-welcome">
              <h3>What are you craving today?</h3>
              <p>
                I verify every dish against your saved diet, allergies, and
                budget using live restaurant data—no made-up items or prices.
              </p>
              <div className="starter-list">
                {AI_STARTER_PROMPTS.map((prompt) => (
                  <button
                    type="button"
                    key={prompt}
                    className="starter-btn"
                    onClick={() => onSendMessage(prompt)}
                  >
                    {prompt} →
                  </button>
                ))}
              </div>
            </div>
          ) : (
            chatMessages.map((msg, idx) => (
              <div
                key={idx}
                className={`chat-bubble-wrap ${
                  msg.role === "user" ? "from-user" : "from-ai"
                }`}
              >
                <div className="chat-bubble">
                  {msg.role === "user" ? (
                    <p>{msg.content}</p>
                  ) : (
                    <FormattedMessage content={msg.content} />
                  )}
                  {msg.tools && msg.tools.length > 0 && (
                    <div className="tool-pills">
                      {msg.tools.map((t) => (
                        <span key={t} className="tool-pill">
                          {t.replaceAll("_", " ")}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))
          )}

          {chatLoading && (
            <div className="chat-bubble-wrap from-ai">
              <div className="chat-bubble typing-bubble">
                <span className="dot-pulse" />
                <span>Checking live menus &amp; preferences...</span>
              </div>
            </div>
          )}
        </div>

        <form
          className="chat-composer"
          onSubmit={(e) => {
            e.preventDefault();
            if (chatInput.trim()) onSendMessage(chatInput);
          }}
        >
          <input
            type="text"
            placeholder="Ask for spicy veg under ₹300, Jain dinner, compare R001 and R007..."
            value={chatInput}
            onChange={(e) => setChatInput(e.target.value)}
            disabled={chatLoading}
          />
          <button
            type="submit"
            className="btn-primary"
            disabled={chatLoading || !chatInput.trim()}
          >
            Send
          </button>
        </form>
      </aside>
    </div>
  );
}
