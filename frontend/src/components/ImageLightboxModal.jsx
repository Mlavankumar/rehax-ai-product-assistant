import { useEffect, useState } from 'react';
import { createPortal } from 'react-dom';
import { RotateCcw, X, ZoomIn, ZoomOut } from 'lucide-react';

const MIN_ZOOM = 0.75;
const MAX_ZOOM = 3;
const ZOOM_STEP = 0.25;

export default function ImageLightboxModal({ image, onClose }) {
  const [zoom, setZoom] = useState(1);

  useEffect(() => {
    if (!image) return undefined;
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        onClose?.();
      } else if (e.key === '+' || e.key === '=') {
        setZoom((z) => Math.min(MAX_ZOOM, Number((z + ZOOM_STEP).toFixed(2))));
      } else if (e.key === '-') {
        setZoom((z) => Math.max(MIN_ZOOM, Number((z - ZOOM_STEP).toFixed(2))));
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [image, onClose]);

  if (!image) return null;

  const handleWheel = (e) => {
    e.preventDefault();
    const delta = e.deltaY < 0 ? ZOOM_STEP : -ZOOM_STEP;
    setZoom((z) => Math.min(MAX_ZOOM, Math.max(MIN_ZOOM, Number((z + delta).toFixed(2)))));
  };

  return createPortal(
    <div
      role="dialog"
      aria-modal="true"
      aria-label={image.alt || 'Product image preview'}
      onClick={() => onClose?.()}
      className="fixed inset-0 z-[100] flex flex-col bg-[#03141A]/90 backdrop-blur-sm"
    >
      {/* Top Toolbar */}
      <div
        onClick={(e) => e.stopPropagation()}
        className="flex shrink-0 items-center justify-between gap-3 border-b border-white/10 px-4 py-3 text-white sm:px-6"
      >
        <h3 className="font-heading text-base font-bold tracking-tight text-white truncate">
          {image.alt}
        </h3>

        <div className="flex items-center gap-2">
          <div className="inline-flex items-center gap-1 rounded-full border border-white/15 bg-white/10 p-1">
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(MIN_ZOOM, Number((z - ZOOM_STEP).toFixed(2))))}
              aria-label="Zoom out"
              className="rounded-full p-1.5 text-white transition-colors hover:bg-white/15 cursor-pointer"
            >
              <ZoomOut className="h-4 w-4" />
            </button>
            <span className="min-w-[52px] text-center font-mono text-xs text-rehax-aqua">
              {Math.round(zoom * 100)}%
            </span>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(MAX_ZOOM, Number((z + ZOOM_STEP).toFixed(2))))}
              aria-label="Zoom in"
              className="rounded-full p-1.5 text-white transition-colors hover:bg-white/15 cursor-pointer"
            >
              <ZoomIn className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => setZoom(1)}
              aria-label="Reset zoom"
              title="Reset zoom (100%)"
              className="rounded-full p-1.5 text-white transition-colors hover:bg-white/15 cursor-pointer"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
          </div>

          <button
            type="button"
            onClick={() => onClose?.()}
            aria-label="Close image preview"
            className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-white/15 bg-white/10 text-white transition-colors hover:bg-white/20 cursor-pointer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
      </div>

      {/* Centered Zoomable Image Stage */}
      <div
        onWheel={handleWheel}
        className="flex flex-1 min-h-0 items-center justify-center overflow-auto p-4 sm:p-8"
      >
        <img
          src={image.src}
          alt={image.alt}
          onClick={(e) => e.stopPropagation()}
          style={{ transform: `scale(${zoom})`, transformOrigin: 'center center' }}
          className="max-h-[82vh] max-w-[90vw] rounded-2xl bg-white object-contain shadow-2xl transition-transform duration-150 select-none"
        />
      </div>
    </div>,
    document.body
  );
}
