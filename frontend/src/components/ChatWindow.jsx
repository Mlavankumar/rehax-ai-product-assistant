import { useCallback, useEffect, useRef } from 'react';
import { Maximize2, Minimize2, Minus, RotateCcw, X } from 'lucide-react';
import { STARTER_PROMPTS } from '../data/previewKnowledge';
import ChatInput from './ChatInput';
import ChatMessage from './ChatMessage';
import SuggestedQuestions from './SuggestedQuestions';

export default function ChatWindow({
  messages,
  inputText,
  onInputChange,
  isLoading,
  onSend,
  onReset,
  onPreviewImage,
  enquiryMap = {},
  onEnquirySaved,
  pageSwitchNotice = null,
  onShowPageGuide,
  onDismissPageNotice,
  isFloating = false,
  isDesktop = true,
  isExpanded = false,
  isWideInput = true,
  onToggleExpand,
  onHeaderPointerDown,
  onHeaderDoubleClick,
  onCloseFloating,
}) {
  const feedRef = useRef(null);

  const scrollToBottom = useCallback(() => {
    const el = feedRef.current;
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading, scrollToBottom]);

  const handleEnquireProduct = (productName) => {
    onSend?.(`Request a quote and team callback for ${productName}`);
  };

  const showStarterPrompts =
    messages.length === 1 && !(messages[0]?.followUpQuestions?.length > 0);
  const canDragHeader = Boolean(isFloating && isDesktop && onHeaderPointerDown);

  return (
    <section
      aria-label="ReHAX Product Specialist Chat"
      className={`flex h-full min-h-0 flex-col overflow-hidden rounded-2xl border border-[#E2EEF0] bg-white ${
        isFloating ? 'shadow-2xl' : 'shadow-sm'
      }`}
    >
      {/* Header */}
      <header
        onPointerDown={
          canDragHeader
            ? (e) => {
                if (e.button !== 0 || e.target.closest('button, a, input')) return;
                onHeaderPointerDown(e);
              }
            : undefined
        }
        onDoubleClick={
          canDragHeader && onHeaderDoubleClick
            ? (e) => {
                if (e.target.closest('button, a, input')) return;
                onHeaderDoubleClick();
              }
            : undefined
        }
        className={`flex shrink-0 items-center justify-between gap-2 bg-rehax-dark py-3 text-white ${
          isFloating && isDesktop
            ? 'pl-5 pr-4 cursor-grab active:cursor-grabbing select-none'
            : 'px-4'
        }`}
      >
        <div className="flex min-w-0 items-center gap-3">
          <div className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#4ECDC4] to-[#0D6E7E] font-heading text-sm font-bold text-white shadow-sm">
            R
            <span className="absolute right-0 bottom-0 h-2.5 w-2.5 rounded-full border-2 border-rehax-dark bg-emerald-400" />
          </div>
          <div className="min-w-0">
            <h2 className="font-heading text-base font-bold leading-tight tracking-tight text-white">
              Riya
            </h2>
            <p
              title="ReHAX Product Specialist · Team available on request"
              className="truncate text-xs text-rehax-aqua/90"
            >
              ReHAX Product Specialist · Team available on request
            </p>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-1.5">
          <button
            type="button"
            onClick={onReset}
            title="Start a new chat"
            className="rehax-btn-chip inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-white/10 px-3 py-1.5 text-white transition-colors hover:bg-white/20 cursor-pointer"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">New Chat</span>
          </button>

          {isFloating && isDesktop && onToggleExpand && (
            <button
              type="button"
              onClick={onToggleExpand}
              aria-label={isExpanded ? 'Restore chat size' : 'Expand chat'}
              title={isExpanded ? 'Restore chat size' : 'Expand chat'}
              className="inline-flex h-8 w-8 items-center justify-center rounded-full border border-white/15 bg-white/10 text-white transition-colors hover:bg-white/20 cursor-pointer"
            >
              {isExpanded ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
            </button>
          )}

          {onCloseFloating && (
            <button
              type="button"
              onClick={onCloseFloating}
              aria-label="Minimize chat"
              title="Minimize chat"
              className="inline-flex h-8 w-8 items-center justify-center rounded-full border border-white/15 bg-white/10 text-white transition-colors hover:bg-white/20 cursor-pointer"
            >
              <Minus className="h-4 w-4" />
            </button>
          )}
        </div>
      </header>

      {/* Mid-Chat Page Switch Banner (non-blocking, preserves conversation) */}
      {pageSwitchNotice && (
        <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-[#E2EEF0] bg-[#E6F6F8]/80 px-4 py-2 text-xs text-rehax-navy">
          <div className="flex min-w-0 items-center gap-2">
            <span className="h-2 w-2 shrink-0 rounded-full bg-rehax-teal" />
            <span className="truncate font-medium">
              Now viewing <strong className="text-rehax-teal">{pageSwitchNotice.label}</strong> page
            </span>
          </div>
          <div className="flex shrink-0 items-center gap-1.5">
            <button
              type="button"
              onClick={onShowPageGuide}
              className="rounded-full bg-rehax-teal px-3 py-1 text-[11px] font-semibold text-white transition-colors hover:bg-rehax-navy cursor-pointer"
            >
              Show {pageSwitchNotice.label} guide
            </button>
            <button
              type="button"
              onClick={onDismissPageNotice}
              aria-label="Dismiss page notice"
              className="inline-flex h-6 w-6 items-center justify-center rounded-full text-rehax-slate transition-colors hover:bg-white hover:text-rehax-navy cursor-pointer"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}

      {/* Scrollable Message Feed */}
      <div
        ref={feedRef}
        className="rehax-scroll flex-1 min-h-0 space-y-4 overflow-y-auto overscroll-contain bg-[#F2F8F9]/75 px-4 py-4 sm:px-5"
      >
        {messages.map((msg, idx) => (
          <ChatMessage
            key={msg.id}
            message={msg}
            isLatest={idx === messages.length - 1}
            isBusy={isLoading}
            onSelectFollowUp={onSend}
            onEnquireProduct={handleEnquireProduct}
            onPreviewImage={onPreviewImage}
            savedEnquiry={enquiryMap[msg.id] || null}
            onEnquirySaved={(val) => onEnquirySaved?.(msg.id, val)}
          />
        ))}

        {showStarterPrompts && (
          <div className="pl-10.5">
            <SuggestedQuestions
              questions={STARTER_PROMPTS}
              onSelect={onSend}
              variant="welcome"
              disabled={isLoading}
            />
          </div>
        )}

        {isLoading && (
          <div className="flex items-start gap-2.5">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#4ECDC4] to-[#0D6E7E] font-heading text-xs font-bold text-white">
              R
            </div>
            <div className="inline-flex items-center gap-1.5 rounded-2xl rounded-bl-sm border border-[#E2EEF0] bg-white px-4 py-3 shadow-2xs">
              <span className="h-2 w-2 animate-bounce rounded-full bg-rehax-teal [animation-delay:-0.3s]" />
              <span className="h-2 w-2 animate-bounce rounded-full bg-rehax-cyan [animation-delay:-0.15s]" />
              <span className="h-2 w-2 animate-bounce rounded-full bg-rehax-teal" />
            </div>
          </div>
        )}
      </div>

      {/* Input Bar */}
      <ChatInput
        value={inputText}
        onChange={onInputChange}
        onSend={onSend}
        compact={!isWideInput}
        disabled={isLoading}
        placeholder={
          isWideInput
            ? 'Message Riya about products, specs, or setup...'
            : 'Message Riya...'
        }
      />
    </section>
  );
}
