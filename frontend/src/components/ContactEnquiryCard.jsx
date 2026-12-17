import { useState } from 'react';
import { Building2, CheckCircle2, Mail, MapPin, Phone, Send } from 'lucide-react';
import { REHAX_CONTACT } from '../data/previewKnowledge';
import { submitEnquiry } from '../services/chatApi';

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
              placeholder="Phone or Work Email *"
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
