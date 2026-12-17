import { ArrowRight, Phone, RotateCcw } from 'lucide-react';
import { REHAX_CONTACT } from '../data/previewKnowledge';

function buildWhatsAppUrl(summaryText) {
  const text = summaryText
    ? `Hi ReHAX team, I was speaking with Riya about ${summaryText} and would like pricing, configuration options, and further details.`
    : `Hi ReHAX team, I would like pricing, configuration options, and details on your rehabilitation equipment.`;
  return `https://wa.me/${REHAX_CONTACT.whatsappDigits}?text=${encodeURIComponent(text)}`;
}

export default function WhatsAppHandoffCard({
  discussedProducts = [],
  summaryText = '',
  onStartNewChat,
}) {
  const productLabel =
    discussedProducts.length > 0 ? discussedProducts.join(', ') : 'your facility setup';

  const whatsappUrl = buildWhatsAppUrl(summaryText || productLabel);

  return (
    <div className="rounded-2xl border border-[#E2EEF0] bg-white p-5 shadow-xs">
      <div className="rehax-eyebrow flex items-center gap-2">
        <span className="h-2 w-2 rounded-full bg-[#25D366]" />
        DIRECT REHAX CONSULTATION
      </div>

      <p className="rehax-chat-body mt-2 text-rehax-navy">
        I&apos;d love to share complete details, configuration options, and pricing for{' '}
        <span className="font-semibold text-rehax-teal">{productLabel}</span>. Let&apos;s continue
        on WhatsApp so our team can assist you directly.
      </p>

      <div className="mt-4 flex flex-col gap-2.5 sm:flex-row sm:items-center">
        <a
          href={whatsappUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="rehax-btn-chip inline-flex items-center justify-center gap-2 rounded-full bg-[#25D366] px-5 py-2.5 font-semibold text-white shadow-sm transition-colors hover:bg-[#1EBE5D]"
        >
          <svg
            viewBox="0 0 32 32"
            fill="currentColor"
            className="h-4 w-4 shrink-0"
            aria-hidden="true"
          >
            <path d="M16.01 3.2C8.94 3.2 3.2 8.94 3.2 16c0 2.26.59 4.46 1.71 6.4L3.1 28.8l6.58-1.72A12.74 12.74 0 0 0 16.01 28.8c7.06 0 12.8-5.74 12.8-12.8S23.07 3.2 16.01 3.2Zm0 23.36c-2.06 0-4.08-.55-5.84-1.6l-.42-.25-3.9 1.02 1.04-3.8-.27-.44a10.52 10.52 0 0 1-1.62-5.61c0-5.82 4.74-10.56 10.56-10.56 5.83 0 10.57 4.74 10.57 10.56 0 5.83-4.74 10.58-10.12 10.58Zm5.79-7.92c-.32-.16-1.88-.93-2.17-1.03-.29-.11-.5-.16-.71.16-.21.32-.82 1.03-1 1.24-.19.21-.37.24-.69.08-.32-.16-1.34-.49-2.55-1.58-.94-.84-1.58-1.88-1.76-2.2-.19-.32-.02-.49.14-.65.14-.14.32-.37.48-.55.16-.19.21-.32.32-.53.11-.21.05-.4-.03-.55-.08-.16-.71-1.72-.98-2.35-.26-.62-.52-.54-.71-.55h-.61c-.21 0-.55.08-.84.4-.29.32-1.11 1.08-1.11 2.64s1.13 3.06 1.29 3.27c.16.21 2.23 3.4 5.4 4.77.76.33 1.35.52 1.81.67.76.24 1.45.21 2 .13.61-.09 1.88-.77 2.14-1.51.27-.74.27-1.38.19-1.51-.08-.13-.29-.21-.61-.37Z" />
          </svg>
          <span>Continue on WhatsApp</span>
          <ArrowRight className="h-4 w-4" />
        </a>

        <a
          href={`tel:${REHAX_CONTACT.phone.replace(/\s+/g, '')}`}
          className="rehax-btn-chip inline-flex items-center justify-center gap-1.5 rounded-full border border-[#E2EEF0] bg-rehax-surface px-4 py-2.5 text-rehax-navy transition-colors hover:border-rehax-teal hover:text-rehax-teal"
        >
          <Phone className="h-3.5 w-3.5 text-rehax-teal" />
          <span>Call {REHAX_CONTACT.phone}</span>
        </a>
      </div>

      {onStartNewChat && (
        <div className="mt-3.5 border-t border-[#E2EEF0] pt-3">
          <button
            type="button"
            onClick={onStartNewChat}
            className="inline-flex items-center gap-1.5 text-[13px] font-medium text-rehax-slate transition-colors hover:text-rehax-teal cursor-pointer"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            <span>Start a new conversation</span>
          </button>
        </div>
      )}
    </div>
  );
}
