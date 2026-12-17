import { SendHorizontal } from 'lucide-react';

export default function ChatInput({
  value = '',
  onChange,
  onSend,
  disabled = false,
  compact = false,
  placeholder,
}) {
  const effectivePlaceholder =
    placeholder ||
    (compact ? 'Message Riya...' : 'Message Riya about products, specs, or setup...');

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmed = value.trim();
    if (!trimmed || disabled) return;
    onSend?.(trimmed);
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="@container shrink-0 border-t border-[#E2EEF0] bg-white px-3.5 py-2.5 @[480px]:px-4 @[480px]:py-3"
    >
      <div className="flex items-center gap-2 rounded-2xl border border-[#E2EEF0] bg-rehax-surface/75 p-1.5 pl-3.5 transition-colors focus-within:border-rehax-teal focus-within:bg-white">
        <input
          type="text"
          value={value}
          disabled={disabled}
          onChange={(e) => onChange?.(e.target.value)}
          placeholder={effectivePlaceholder}
          className="rehax-desc-text min-w-0 flex-1 bg-transparent py-1.5 text-rehax-navy placeholder:text-rehax-slate/70 focus:outline-none disabled:cursor-not-allowed disabled:opacity-60"
        />
        <button
          type="submit"
          disabled={disabled || !value.trim()}
          aria-label="Send message"
          className="rehax-btn-chip inline-flex h-10 shrink-0 items-center gap-1.5 rounded-full bg-gradient-to-r from-[#4ECDC4] to-[#0D6E7E] px-3.5 text-white shadow-xs transition-all hover:opacity-95 disabled:cursor-not-allowed disabled:opacity-40 @[400px]:px-4 cursor-pointer"
        >
          <span className="hidden @[380px]:inline">Send</span>
          <SendHorizontal className="h-4 w-4" />
        </button>
      </div>
      <div className="mt-1.5 flex items-center justify-between gap-2 px-1 text-[11px] text-rehax-slate">
        <span className="truncate">ReHAX™ Client Advisory · +91 9866924411</span>
        <span className="hidden shrink-0 @[460px]:inline">Press Enter to send</span>
      </div>
    </form>
  );
}
