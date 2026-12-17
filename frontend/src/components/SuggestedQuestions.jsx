export default function SuggestedQuestions({
  questions = [],
  onSelect,
  variant = 'followup',
  disabled = false,
}) {
  if (!Array.isArray(questions) || questions.length === 0) return null;

  const isWelcome = variant === 'welcome';

  return (
    <div className="mt-3">
      <div className="flex flex-wrap gap-2">
        {questions.map((prompt) => (
          <button
            key={prompt}
            type="button"
            disabled={disabled}
            onClick={() => onSelect?.(prompt)}
            className={`rehax-btn-chip max-w-full rounded-full border px-4 py-2 text-left leading-snug whitespace-normal break-words transition-all cursor-pointer disabled:cursor-not-allowed disabled:opacity-50 ${
              isWelcome
                ? 'border-[#E2EEF0] bg-white text-rehax-navy shadow-2xs hover:border-rehax-teal hover:bg-rehax-badge hover:text-rehax-teal'
                : 'border-rehax-aqua/60 bg-rehax-badge/80 text-rehax-teal hover:border-rehax-teal hover:bg-rehax-teal hover:text-white'
            }`}
          >
            {prompt}
          </button>
        ))}
      </div>
    </div>
  );
}
