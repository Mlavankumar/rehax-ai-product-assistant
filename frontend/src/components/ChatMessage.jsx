import { User } from 'lucide-react';
import { stripPageCitations } from '../services/chatApi';
import ContactEnquiryCard from './ContactEnquiryCard';
import ProductCard from './ProductCard';
import SuggestedQuestions from './SuggestedQuestions';
import WhatsAppHandoffCard from './WhatsAppHandoffCard';

function renderInlineFormatting(line) {
  const tokens = line.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g);
  return tokens.map((token, idx) => {
    if (token.startsWith('**') && token.endsWith('**')) {
      return (
        <strong key={idx} className="font-semibold text-rehax-navy">
          {token.slice(2, -2)}
        </strong>
      );
    }
    if (token.startsWith('`') && token.endsWith('`')) {
      return (
        <code
          key={idx}
          className="rounded-md border border-[#E2EEF0] bg-rehax-surface px-1.5 py-0.5 font-mono text-[13px] text-rehax-teal"
        >
          {token.slice(1, -1)}
        </code>
      );
    }
    if (token.startsWith('*') && token.endsWith('*') && token.length > 2) {
      return (
        <em key={idx} className="italic text-rehax-slate">
          {token.slice(1, -1)}
        </em>
      );
    }
    return <span key={idx}>{token}</span>;
  });
}

function FormattedBody({ text }) {
  // Split inline bullet markers onto separate lines cleanly
  const normalized = stripPageCitations(text)
    .replace(/\s+•\s+/g, '\n• ')
    .replace(/\s+-\s+(?=\*\*)/g, '\n- ');
  const blocks = normalized.split('\n');

  return (
    <div className="rehax-chat-body space-y-2 text-rehax-slate">
      {blocks.map((rawLine, idx) => {
        const line = rawLine.trim();
        if (!line) {
          return <div key={idx} className="h-1" />;
        }
        if (line.startsWith('• ') || line.startsWith('- ')) {
          const content = line.slice(2);
          return (
            <div key={idx} className="flex items-start gap-2.5 pl-1">
              <span className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-rehax-teal" />
              <span className="min-w-0 break-words">{renderInlineFormatting(content)}</span>
            </div>
          );
        }
        return (
          <p key={idx} className="break-words">
            {renderInlineFormatting(line)}
          </p>
        );
      })}
    </div>
  );
}

export default function ChatMessage({
  message,
  isLatest = false,
  isBusy = false,
  onSelectFollowUp,
  onEnquireProduct,
  onPreviewImage,
  onStartNewChat,
  savedEnquiry = null,
  onEnquirySaved,
}) {
  const isUser = message.role === 'user';

  if (isUser) {
    return (
      <div className="flex justify-end gap-2.5">
        <div className="rehax-chat-body max-w-[84%] rounded-2xl rounded-br-sm bg-rehax-teal px-4 py-2.5 text-white shadow-xs break-words">
          {message.content}
        </div>
        <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-rehax-navy text-white">
          <User className="h-4 w-4" />
        </div>
      </div>
    );
  }

  return (
    <div className="flex items-start gap-2.5">
      <div
        aria-hidden="true"
        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#4ECDC4] to-[#0D6E7E] font-heading text-xs font-bold text-white shadow-xs"
      >
        R
      </div>

      <div className="min-w-0 flex-1 space-y-3">
        {message.content && (
          <div className="rounded-2xl rounded-bl-sm border border-[#E2EEF0] bg-white px-4 py-3.5 shadow-2xs">
            <FormattedBody text={message.content} />
          </div>
        )}

        {Array.isArray(message.products) && message.products.length > 0 && (
          <div className="grid grid-cols-1 gap-3">
            {message.products.map((prod) => (
              <ProductCard
                key={prod.id || prod.name}
                product={prod}
                onEnquire={onEnquireProduct}
                onPreviewImage={onPreviewImage}
              />
            ))}
          </div>
        )}

        {message.showContactCard && (
          <ContactEnquiryCard
            prefilledProduct={message.prefilledProduct || ''}
            savedEnquiry={savedEnquiry}
            onEnquirySaved={onEnquirySaved}
          />
        )}

        {message.isWhatsAppHandoff && (
          <WhatsAppHandoffCard
            discussedProducts={message.discussedProducts || []}
            summaryText={message.whatsappSummary || ''}
            onStartNewChat={onStartNewChat}
          />
        )}

        {isLatest &&
          !message.isWhatsAppHandoff &&
          Array.isArray(message.followUpQuestions) &&
          message.followUpQuestions.length > 0 && (
            <SuggestedQuestions
              questions={message.followUpQuestions}
              onSelect={onSelectFollowUp}
              variant="followup"
              disabled={isBusy}
            />
          )}
      </div>
    </div>
  );
}
