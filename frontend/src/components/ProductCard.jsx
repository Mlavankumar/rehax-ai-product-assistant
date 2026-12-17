import { useState } from 'react';
import { Activity, ArrowUpRight, CheckCircle2, Maximize2 } from 'lucide-react';
import { getProductImage } from '../data/productImages';

export default function ProductCard({ product, onEnquire, onPreviewImage }) {
  const [imgFailed, setImgFailed] = useState(false);

  if (!product) return null;

  let specEntries = [];
  if (Array.isArray(product.key_specs)) {
    specEntries = product.key_specs
      .filter((item) => item && item.label && item.value)
      .map((item) => [item.label, item.value]);
  } else if (product.specs) {
    specEntries = Object.entries(product.specs);
  } else if (product.specifications) {
    specEntries = Object.entries(product.specifications).slice(0, 4);
  }

  const imageSrc = getProductImage(product.id || product.name);

  return (
    <div className="@container flex flex-col gap-3.5 rounded-2xl border border-[#E2EEF0] bg-white p-3.5 shadow-xs transition-all hover:border-rehax-teal/40 hover:shadow-md @[500px]:flex-row @[500px]:gap-4 @[500px]:p-4">
      {/* Thumbnail Box */}
      {imageSrc && !imgFailed ? (
        <button
          type="button"
          onClick={() => onPreviewImage?.({ src: imageSrc, alt: product.name })}
          aria-label={`Zoom ${product.name} image`}
          className="group relative h-40 w-full shrink-0 overflow-hidden rounded-xl border border-[#E2EEF0] bg-[#F2F8F9] cursor-zoom-in @[500px]:h-40 @[500px]:w-40"
        >
          <img
            src={imageSrc}
            alt={product.name}
            loading="lazy"
            onError={() => setImgFailed(true)}
            className="h-full w-full object-contain p-2 transition-transform duration-200 group-hover:scale-105"
          />
          <span className="absolute right-2 bottom-2 inline-flex h-7 w-7 items-center justify-center rounded-lg border border-[#E2EEF0] bg-white/90 text-rehax-teal shadow-xs transition-colors group-hover:bg-rehax-teal group-hover:text-white">
            <Maximize2 className="h-3.5 w-3.5" />
          </span>
        </button>
      ) : (
        <div className="flex h-40 w-full shrink-0 items-center justify-center rounded-xl border border-[#E2EEF0] bg-[#F2F8F9] text-rehax-teal @[500px]:h-40 @[500px]:w-40">
          <Activity className="h-8 w-8 opacity-60" />
        </div>
      )}

      {/* Right Content Column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h4 className="rehax-card-h3 tracking-tight text-rehax-navy break-words">
              {product.name}
            </h4>
            {product.pillar && (
              <span className="rounded-full bg-rehax-badge px-2.5 py-0.5 text-[11px] font-semibold text-rehax-teal">
                {product.pillar}
              </span>
            )}
          </div>

          {product.category && (
            <p className="rehax-desc-text mt-1 font-medium text-rehax-slate">{product.category}</p>
          )}

          {Array.isArray(product.models) && product.models.length > 0 && (
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {product.models.map((model) => (
                <span
                  key={model}
                  className="rounded-md border border-[#E2EEF0] bg-rehax-surface px-2 py-0.5 font-mono text-[11px] font-medium text-rehax-navy"
                >
                  {model}
                </span>
              ))}
            </div>
          )}

          {product.description && (
            <p className="rehax-desc-text mt-2 text-rehax-slate">{product.description}</p>
          )}

          {specEntries.length > 0 && (
            <div className="mt-3 rounded-xl border border-[#E2EEF0] bg-rehax-surface/75 p-2.5">
              <div className="rehax-eyebrow mb-1.5">Key Specifications</div>
              <dl className="grid grid-cols-2 gap-2 @[500px]:gap-2.5">
                {specEntries.slice(0, 6).map(([label, value]) => (
                  <div
                    key={label}
                    className="min-w-0 rounded-lg border border-[#E2EEF0] bg-white px-2.5 py-1.5"
                  >
                    <dt className="text-[11px] font-medium text-rehax-slate break-words">{label}</dt>
                    <dd className="mt-0.5 font-mono text-[13px] font-medium text-rehax-navy break-words">
                      {String(value)}
                    </dd>
                  </div>
                ))}
              </dl>
            </div>
          )}

          {Array.isArray(product.indications) && product.indications.length > 0 && (
            <div className="mt-3">
              <div className="rehax-eyebrow mb-1.5">Clinical Indications</div>
              <div className="flex flex-wrap gap-1.5">
                {product.indications.slice(0, 4).map((ind) => (
                  <span
                    key={ind}
                    className="inline-flex items-center gap-1 rounded-full border border-[#E2EEF0] bg-white px-2.5 py-0.5 text-[12.5px] text-rehax-navy"
                  >
                    <CheckCircle2 className="h-3 w-3 shrink-0 text-rehax-teal" />
                    {ind}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="mt-auto flex items-center justify-end pt-3">
          <button
            type="button"
            onClick={() => onEnquire?.(product.name)}
            className="rehax-btn-chip inline-flex items-center gap-1.5 rounded-full bg-rehax-badge px-4 py-1.5 text-rehax-teal transition-colors hover:bg-rehax-teal hover:text-white cursor-pointer"
          >
            Enquire / Request Quote
            <ArrowUpRight className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
