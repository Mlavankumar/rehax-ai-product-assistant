import { useState } from 'react';
import { Building2, CheckCircle2, Mail, MapPin, Phone, Send } from 'lucide-react';
import { REHAX_CONTACT } from '../data/previewKnowledge';
import { submitEnquiry } from '../services/chatApi';

function buildOptionalWhatsAppUrl(productText) {
  const clean = (productText || '').trim();
  const msg = clean
    ? `Hi ReHAX team, I'd like details and pricing on ${clean}.`
    : "Hi ReHAX team, I'd like details and pricing on your rehabilitation equipment.";
  return `https://wa.me/${REHAX_CONTACT.whatsappDigits}?text=${encodeURIComponent(msg)}`;
}

export default function ContactEnquiryCard({
  prefilledProduct = '',
  savedEnquiry = null,
  onEnquirySaved,
}) {
  const [formState, setFormState] = useState({
    name: savedEnquiry?.name || '',
    organization: savedEnquiry?.organization || '',
    contact: savedEnquiry?.contact || '',
    productInterest: savedEnquiry?.productInterest || prefilledProduct || '',
    notes: '',
  });
  const [isSubmitting, setIsSubmitting] = useState(false);

  const whatsappUrl = buildOptionalWhatsAppUrl(formState.productInterest || prefilledProduct);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formState.name.trim() || !formState.contact.trim() || isSubmitting) return;
    setIsSubmitting(true);
    const result = await submitEnquiry(formState);
    onEnquirySaved?.({ ...result, ...formState });
    setIsSubmitting(false);
  };

  return (
    <div className="rounded-2xl border border-[#E2EEF0] bg-white p-4 shadow-xs">
      <div className="border-b border-[#E2EEF0] pb-3">
        <h4 className="rehax-card-h3 text-rehax-navy">Connect with the ReHAX™ Team</h4>
        <p className="mt-1 text-xs text-rehax-slate">
          Reach us directly or continue on WhatsApp anytime—you can keep chatting right here too.
        </p>
      </div>

      <div className="mt-3 grid grid-cols-1 gap-2 text-xs text-rehax-slate sm:grid-cols-2">
        <a
          href={`tel:${REHAX_CONTACT.phone.replace(/\s+/g, '')}`}
          className="flex items-center gap-2 rounded-xl border border-[#E2EEF0] bg-rehax-surface/60 px-3 py-2 text-rehax-navy transition-colors hover:border-rehax-teal"
        >
          <Phone className="h-4 w-4 shrink-0 text-rehax-teal" />
          <span className="font-mono text-xs font-medium">{REHAX_CONTACT.phone}</span>
        </a>
        <a
          href={`mailto:${REHAX_CONTACT.email}`}
          className="flex items-center gap-2 rounded-xl border border-[#E2EEF0] bg-rehax-surface/60 px-3 py-2 text-rehax-navy transition-colors hover:border-rehax-teal"
        >
          <Mail className="h-4 w-4 shrink-0 text-rehax-teal" />
          <span className="font-mono text-xs font-medium">{REHAX_CONTACT.email}</span>
        </a>
        <a
          href={whatsappUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="flex items-center justify-center gap-2 rounded-xl bg-[#25D366] px-3 py-2.5 text-xs font-semibold text-white shadow-xs transition-colors hover:bg-[#1EBE5D] sm:col-span-2"
        >
          <svg
            viewBox="0 0 32 32"
            fill="currentColor"
            className="h-4 w-4 shrink-0"
            aria-hidden="true"
          >
            <path d="M16.01 3.2C8.94 3.2 3.2 8.94 3.2 16c0 2.26.59 4.46 1.71 6.4L3.1 28.8l6.58-1.72A12.74 12.74 0 0 0 16.01 28.8c7.06 0 12.8-5.74 12.8-12.8S23.07 3.2 16.01 3.2Zm0 23.36c-2.06 0-4.08-.55-5.84-1.6l-.42-.25-3.9 1.02 1.04-3.8-.27-.44a10.52 10.52 0 0 1-1.62-5.61c0-5.82 4.74-10.56 10.56-10.56 5.83 0 10.57 4.74 10.57 10.56 0 5.83-4.74 10.58-10.12 10.58Zm5.79-7.92c-.32-.16-1.88-.93-2.17-1.03-.29-.11-.5-.16-.71.16-.21.32-.82 1.03-1 1.24-.19.21-.37.24-.69.08-.32-.16-1.34-.49-2.55-1.58-.94-.84-1.58-1.88-1.76-2.2-.19-.32-.02-.49.14-.65.14-.14.32-.37.48-.55.16-.19.21-.32.32-.53.11-.21.05-.4-.03-.55-.08-.16-.71-1.72-.98-2.35-.26-.62-.52-.54-.71-.55h-.61c-.21 0-.55.08-.84.4-.29.32-1.11 1.08-1.11 2.64s1.13 3.06 1.29 3.27c.16.21 2.23 3.4 5.4 4.77.76.33 1.35.52 1.81.67.76.24 1.45.21 2 .13.61-.09 1.88-.77 2.14-1.51.27-.74.27-1.38.19-1.51-.08-.13-.29-.21-.61-.37Z" />
          </svg>
          <span>Continue on WhatsApp (Optional)</span>
        </a>
        <div className="flex items-start gap-2 rounded-xl border border-[#E2EEF0] bg-rehax-surface/60 px-3 py-2 sm:col-span-2">
          <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-rehax-teal" />
          <span className="text-xs leading-relaxed text-rehax-slate">
            {REHAX_CONTACT.address}
          </span>
        </div>
      </div>

      {savedEnquiry ? (
        <div className="mt-3.5 rounded-xl border border-rehax-cyan/40 bg-rehax-badge p-3.5 text-xs text-rehax-navy">
          <div className="flex items-center justify-between gap-2 font-semibold text-rehax-teal">
            <span className="inline-flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4" />
              Callback / Quote Request Received
            </span>
            {savedEnquiry.enquiry_id && (
              <span className="rounded-full border border-rehax-teal/20 bg-white px-2 py-0.5 font-mono text-[10px] text-rehax-teal">
                {savedEnquiry.enquiry_id}
              </span>
            )}
          </div>
          <p className="mt-1 text-rehax-slate">
            Thank you, <span className="font-medium text-rehax-navy">{savedEnquiry.name}</span>. Your
            enquiry for{' '}
            <span className="font-medium text-rehax-navy">
              {savedEnquiry.productInterest || 'ReHAX Rehabilitation Systems'}
            </span>{' '}
            has been received—our team can also be reached directly at{' '}
            <span className="font-mono font-semibold text-rehax-teal">{REHAX_CONTACT.phone}</span> or{' '}
            <span className="font-mono font-semibold text-rehax-teal">{REHAX_CONTACT.email}</span>.
          </p>
          <button
            type="button"
            onClick={() => onEnquirySaved?.(null)}
            className="mt-2.5 rounded-full border border-rehax-teal/30 bg-white px-3 py-1 text-[11px] font-semibold text-rehax-teal hover:bg-rehax-teal hover:text-white cursor-pointer"
          >
            Submit Another Request
          </button>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="mt-3.5 space-y-2.5 border-t border-[#E2EEF0] pt-3">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-rehax-navy">
            <Building2 className="h-3.5 w-3.5 text-rehax-teal" />
            Request Team Callback / Quote
          </div>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <input
              type="text"
              required
              placeholder="Your Name *"
              value={formState.name}
              onChange={(e) => setFormState((prev) => ({ ...prev, name: e.target.value }))}
              className="w-full rounded-xl border border-[#E2EEF0] bg-rehax-surface/50 px-3 py-2 text-xs text-rehax-navy placeholder:text-rehax-slate/70 focus:border-rehax-teal focus:bg-white focus:outline-none"
            />
            <input
              type="text"
              placeholder="Hospital / Clinic / Academy"
              value={formState.organization}
              onChange={(e) => setFormState((prev) => ({ ...prev, organization: e.target.value }))}
              className="w-full rounded-xl border border-[#E2EEF0] bg-rehax-surface/50 px-3 py-2 text-xs text-rehax-navy placeholder:text-rehax-slate/70 focus:border-rehax-teal focus:bg-white focus:outline-none"
            />
          </div>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            <input
              type="text"
              required
              placeholder="Phone or Email (e.g., name@gmail.com) *"
              value={formState.contact}
              onChange={(e) => setFormState((prev) => ({ ...prev, contact: e.target.value }))}
              className="w-full rounded-xl border border-[#E2EEF0] bg-rehax-surface/50 px-3 py-2 text-xs text-rehax-navy placeholder:text-rehax-slate/70 focus:border-rehax-teal focus:bg-white focus:outline-none"
            />
            <input
              type="text"
              placeholder="Product Interest (e.g., LEVA Pro)"
              value={formState.productInterest}
              onChange={(e) =>
                setFormState((prev) => ({ ...prev, productInterest: e.target.value }))
              }
              className="w-full rounded-xl border border-[#E2EEF0] bg-rehax-surface/50 px-3 py-2 text-xs text-rehax-navy placeholder:text-rehax-slate/70 focus:border-rehax-teal focus:bg-white focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={isSubmitting}
            className="rehax-btn-chip inline-flex w-full items-center justify-center gap-1.5 rounded-full bg-gradient-to-r from-[#4ECDC4] to-[#0D6E7E] px-4 py-2.5 text-white shadow-xs transition-opacity hover:opacity-95 disabled:opacity-60 cursor-pointer"
          >
            <Send className="h-3.5 w-3.5" />
            {isSubmitting ? 'Submitting Request...' : 'Request Team Callback / Quote'}
          </button>
        </form>
      )}
    </div>
  );
}
