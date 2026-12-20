import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity,
  ArrowRight,
  ChevronDown,
  Eye,
  LayoutGrid,
  Maximize2,
  MessageSquare,
  X,
} from 'lucide-react';
import { PREVIEW_PRODUCTS, REHAX_CONTACT } from '../data/previewKnowledge';
import { getCanonicalProductKey, getProductImage } from '../data/productImages';
import { checkBackendHealth, sendChatMessage } from '../services/chatApi';
import {
  buildApiPageContext,
  buildPageOpeningMessage,
  getPageSimulatorOptions,
  resolvePageContext,
  resolvePageContextByKey,
} from '../utils/pageContext';
import ChatWindow from './ChatWindow';
import ImageLightboxModal from './ImageLightboxModal';

const PILLAR_FILTERS = [
  { id: 'all', label: `All (${PREVIEW_PRODUCTS.length})` },
  { id: 'Neuro Rehabilitation', label: 'Neuro' },
  { id: 'Sports & Advanced Wellness', label: 'Sports & Wellness' },
  { id: 'Spinal Rehabilitation', label: 'Spinal' },
];

const SOLUTIONS_DROPDOWN = [
  { label: 'Neuro Rehabilitation', filterId: 'Neuro Rehabilitation' },
  { label: 'Sports & Medicine', filterId: 'Sports & Advanced Wellness' },
  { label: 'Spinal Rehabilitation', filterId: 'Spinal Rehabilitation' },
];

const ECOSYSTEM_STATS = [
  { value: '19', label: 'Clinical Systems' },
  { value: '28', label: 'Product Models' },
  { value: '3', label: 'Rehab Pathways' },
];

const FLOATING_MIN_W = 340;
const FLOATING_MIN_H = 420;
const FLOATING_MAX_W = 920;
const FLOATING_EDGE_GAP = 16;
const FLOATING_TOP_GAP = 88;
const FLOATING_DEFAULT_RIGHT = 20;
const FLOATING_DEFAULT_BOTTOM = 80;

function clampNumber(val, min, max) {
  return Math.min(Math.max(val, min), Math.max(min, max));
}

function getDefaultFloatingSize(vw, vh) {
  const maxW = Math.max(FLOATING_MIN_W, Math.min(FLOATING_MAX_W, vw - FLOATING_EDGE_GAP * 2));
  const maxH = Math.max(280, vh - 104);
  const minH = Math.min(FLOATING_MIN_H, maxH);
  return {
    width: clampNumber(420, FLOATING_MIN_W, maxW),
    height: clampNumber(Math.min(600, vh - 145), minH, maxH),
  };
}

function getExpandedFloatingSize(vw, vh) {
  const maxW = Math.max(FLOATING_MIN_W, Math.min(FLOATING_MAX_W, vw - FLOATING_EDGE_GAP * 2));
  const maxH = Math.max(280, vh - 104);
  const minH = Math.min(FLOATING_MIN_H, maxH);
  return {
    width: clampNumber(Math.min(760, vw - 32), FLOATING_MIN_W, maxW),
    height: clampNumber(Math.min(780, vh - 116), minH, maxH),
  };
}

function resolveFloatingRect({ size, pos, isExpanded, vw, vh }) {
  const maxW = Math.max(FLOATING_MIN_W, Math.min(FLOATING_MAX_W, vw - FLOATING_EDGE_GAP * 2));
  const maxH = Math.max(280, vh - 104);
  const minW = Math.min(FLOATING_MIN_W, maxW);
  const minH = Math.min(FLOATING_MIN_H, maxH);

  const targetSize = isExpanded
    ? getExpandedFloatingSize(vw, vh)
    : size || getDefaultFloatingSize(vw, vh);

  const width = clampNumber(targetSize.width, minW, maxW);
  const height = clampNumber(targetSize.height, minH, maxH);

  const rawLeft = pos ? pos.x : vw - FLOATING_DEFAULT_RIGHT - width;
  const rawTop = pos ? pos.y : vh - FLOATING_DEFAULT_BOTTOM - height;

  const left = clampNumber(rawLeft, FLOATING_EDGE_GAP, vw - FLOATING_EDGE_GAP - width);
  const top = clampNumber(rawTop, FLOATING_TOP_GAP, vh - FLOATING_EDGE_GAP - height);

  return { left, top, width, height, maxW, maxH, minW, minH };
}

function collectDiscussedProducts(messages, latestUserText, responseProducts = []) {
  const seenKeys = new Set();
  const names = [];

  const addProductName = (rawName) => {
    const clean = String(rawName || '').trim();
    if (!clean) return;
    const key = getCanonicalProductKey(clean) || clean.toLowerCase();
    if (seenKeys.has(key)) return;
    seenKeys.add(key);
    names.push(clean);
  };

  for (const m of messages) {
    if (Array.isArray(m.products)) {
      for (const p of m.products) {
        if (p?.name) addProductName(p.name);
      }
    }
  }

  for (const p of responseProducts || []) {
    if (p?.name) addProductName(p.name);
  }

  const allUserText = [
    ...messages.filter((m) => m.role === 'user').map((m) => m.content),
    latestUserText,
  ]
    .join(' ')
    .toLowerCase();

  for (const prod of PREVIEW_PRODUCTS) {
    const pLower = prod.name.toLowerCase();
    if (allUserText.includes(pLower)) {
      addProductName(prod.name);
    }
  }

  return names.slice(0, 5);
}

export default function RehaxShowcaseWrapper({ initialPageContext = null }) {
  const initialResolvedCtx = useMemo(
    () => resolvePageContext({ initialPageContext }),
    [initialPageContext]
  );

  const [layoutMode, setLayoutMode] = useState('floating'); // 'split' | 'floating'
  const [currentPageContext, setCurrentPageContext] = useState(initialResolvedCtx);
  const [pageSwitchNotice, setPageSwitchNotice] = useState(null);
  const [activeNav, setActiveNav] = useState(
    initialResolvedCtx.type === 'home' ? 'Home' : 'Solutions'
  );
  const [activePillar, setActivePillar] = useState(
    initialResolvedCtx.type === 'home' ? 'all' : initialResolvedCtx.pillar || 'all'
  );
  const [solutionsOpen, setSolutionsOpen] = useState(false);
  const [isFloatingOpen, setIsFloatingOpen] = useState(true);
  const [brokenImages, setBrokenImages] = useState({});
  const [lightboxImage, setLightboxImage] = useState(null);

  // Floating drawer viewport, position, size, and expand state (preserved across minimize/reopen)
  const [viewport, setViewport] = useState(() => ({
    width: typeof window !== 'undefined' ? window.innerWidth : 1280,
    height: typeof window !== 'undefined' ? window.innerHeight : 800,
  }));
  const [floatingSize, setFloatingSize] = useState(null);
  const [floatingPos, setFloatingPos] = useState(null);
  const [isExpanded, setIsExpanded] = useState(false);
  const [preExpandState, setPreExpandState] = useState(null);
  const [isInteracting, setIsInteracting] = useState(false);

  // Lifted conversation state (in React state only — preserved across Split View <-> Floating Widget)
  const [messages, setMessages] = useState(() => [buildPageOpeningMessage(initialResolvedCtx)]);
  const [inputText, setInputText] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [enquiryMap, setEnquiryMap] = useState({});
  const shownProductKeysRef = useRef(
    new Set(initialResolvedCtx.type === 'product' ? [initialResolvedCtx.productId] : [])
  );
  const pointerCleanupRef = useRef(null);

  const pageSimulatorGroups = useMemo(() => getPageSimulatorOptions(), []);

  const ecosystemRef = useRef(null);

  useEffect(() => {
    checkBackendHealth();
  }, []);

  useEffect(() => {
    const onResize = () => {
      setViewport({ width: window.innerWidth, height: window.innerHeight });
    };
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);

  useEffect(() => {
    return () => {
      pointerCleanupRef.current?.();
    };
  }, []);

  useEffect(() => {
    if (layoutMode !== 'floating' || !isFloatingOpen) return undefined;
    const onKeyDown = (e) => {
      if (e.key === 'Escape' && !lightboxImage) {
        setIsFloatingOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [layoutMode, isFloatingOpen, lightboxImage]);

  const isDesktop = viewport.width >= 640;

  const resolvedFloatingRect = useMemo(
    () =>
      resolveFloatingRect({
        size: floatingSize,
        pos: floatingPos,
        isExpanded,
        vw: viewport.width,
        vh: viewport.height,
      }),
    [floatingSize, floatingPos, isExpanded, viewport.width, viewport.height]
  );

  const hasActiveChat = messages.length > 1;

  const handleToggleExpandFloating = useCallback(() => {
    if (!isExpanded) {
      setPreExpandState({ size: floatingSize, pos: floatingPos });
      setIsExpanded(true);
    } else {
      setFloatingSize(preExpandState?.size ?? null);
      setFloatingPos(preExpandState?.pos ?? null);
      setIsExpanded(false);
    }
  }, [isExpanded, floatingSize, floatingPos, preExpandState]);

  const handleResetFloatingBounds = useCallback(() => {
    setIsExpanded(false);
    setFloatingSize(null);
    setFloatingPos(null);
    setPreExpandState(null);
  }, []);

  const startFloatingDrag = useCallback(
    (e) => {
      if (!isDesktop) return;
      e.preventDefault();
      pointerCleanupRef.current?.();

      const startX = e.clientX;
      const startY = e.clientY;
      const startRect = resolvedFloatingRect;
      setIsInteracting(true);

      const onPointerMove = (moveEvent) => {
        const dx = moveEvent.clientX - startX;
        const dy = moveEvent.clientY - startY;
        const nextLeft = clampNumber(
          startRect.left + dx,
          FLOATING_EDGE_GAP,
          viewport.width - FLOATING_EDGE_GAP - startRect.width
        );
        const nextTop = clampNumber(
          startRect.top + dy,
          FLOATING_TOP_GAP,
          viewport.height - FLOATING_EDGE_GAP - startRect.height
        );
        setFloatingPos({ x: nextLeft, y: nextTop });
      };

      const stop = () => {
        window.removeEventListener('pointermove', onPointerMove);
        window.removeEventListener('pointerup', stop);
        window.removeEventListener('pointercancel', stop);
        pointerCleanupRef.current = null;
        setIsInteracting(false);
      };

      window.addEventListener('pointermove', onPointerMove);
      window.addEventListener('pointerup', stop);
      window.addEventListener('pointercancel', stop);
      pointerCleanupRef.current = stop;
    },
    [isDesktop, resolvedFloatingRect, viewport.width, viewport.height]
  );

  const startFloatingResize = useCallback(
    (edge, e) => {
      if (!isDesktop || e.button !== 0) return;
      e.preventDefault();
      e.stopPropagation();
      pointerCleanupRef.current?.();

      const startX = e.clientX;
      const startY = e.clientY;
      const startRect = resolvedFloatingRect;
      const startRight = startRect.left + startRect.width;
      const startBottom = startRect.top + startRect.height;
      setIsInteracting(true);

      const onPointerMove = (moveEvent) => {
        const dx = moveEvent.clientX - startX;
        const dy = moveEvent.clientY - startY;

        let nextW = startRect.width;
        let nextLeft = startRect.left;
        if (edge === 'left' || edge === 'top-left') {
          const maxAllowedW = Math.min(startRect.maxW, startRight - FLOATING_EDGE_GAP);
          nextW = clampNumber(startRect.width - dx, startRect.minW, maxAllowedW);
          nextLeft = startRight - nextW;
        }

        let nextH = startRect.height;
        let nextTop = startRect.top;
        if (edge === 'top' || edge === 'top-left') {
          const maxAllowedH = Math.min(startRect.maxH, startBottom - FLOATING_TOP_GAP);
          nextH = clampNumber(startRect.height - dy, startRect.minH, maxAllowedH);
          nextTop = startBottom - nextH;
        }

        setIsExpanded(false);
        setFloatingSize({ width: nextW, height: nextH });
        setFloatingPos({ x: nextLeft, y: nextTop });
      };

      const stop = () => {
        window.removeEventListener('pointermove', onPointerMove);
        window.removeEventListener('pointerup', stop);
        window.removeEventListener('pointercancel', stop);
        pointerCleanupRef.current = null;
        setIsInteracting(false);
      };

      window.addEventListener('pointermove', onPointerMove);
      window.addEventListener('pointerup', stop);
      window.addEventListener('pointercancel', stop);
      pointerCleanupRef.current = stop;
    },
    [isDesktop, resolvedFloatingRect]
  );

  const filteredProducts = useMemo(() => {
    if (activePillar === 'all') return PREVIEW_PRODUCTS;
    return PREVIEW_PRODUCTS.filter((prod) => prod.pillar === activePillar);
  }, [activePillar]);

  const handleResetChat = useCallback(() => {
    setMessages([buildPageOpeningMessage(currentPageContext)]);
    setPageSwitchNotice(null);
    setInputText('');
    setIsLoading(false);
    setEnquiryMap({});
    shownProductKeysRef.current = new Set(
      currentPageContext.type === 'product' ? [currentPageContext.productId] : []
    );
  }, [currentPageContext]);

  const handleSimulatePage = useCallback(
    (targetKey) => {
      const nextCtx = resolvePageContextByKey(targetKey);
      if (typeof window !== 'undefined' && window.history?.replaceState) {
        window.history.replaceState(null, '', nextCtx.urlPath);
      }

      setCurrentPageContext(nextCtx);
      setActiveNav(nextCtx.type === 'home' ? 'Home' : 'Solutions');
      setActivePillar(nextCtx.type === 'home' ? 'all' : nextCtx.pillar || 'all');
      setSolutionsOpen(false);

      const hasUserMessages = messages.some((m) => m.role === 'user');
      if (!hasUserMessages) {
        setMessages([buildPageOpeningMessage(nextCtx)]);
        shownProductKeysRef.current = new Set(
          nextCtx.type === 'product' ? [nextCtx.productId] : []
        );
        setPageSwitchNotice(null);
      } else if (nextCtx.key !== currentPageContext.key) {
        setPageSwitchNotice(nextCtx);
      }
    },
    [messages, currentPageContext.key]
  );

  const handleShowPageGuide = useCallback(() => {
    if (!pageSwitchNotice) return;
    const isDup =
      pageSwitchNotice.type === 'product' &&
      shownProductKeysRef.current.has(pageSwitchNotice.productId);
    if (pageSwitchNotice.type === 'product') {
      shownProductKeysRef.current.add(pageSwitchNotice.productId);
    }
    const introMsg = buildPageOpeningMessage(pageSwitchNotice, {
      asMidChatIntro: true,
      omitDuplicateProductCard: isDup,
    });
    setMessages((prev) => [...prev, introMsg]);
    setPageSwitchNotice(null);
  }, [pageSwitchNotice]);

  const handleSendChat = useCallback(
    async (rawText) => {
      const text = (rawText || '').trim();
      if (!text || isLoading) return;

      const userMsg = {
        id: `user-${Date.now()}`,
        role: 'user',
        content: text,
      };
      setInputText('');

      const historyPayload = messages
        .filter((m) => !m.id.startsWith('welcome-') && !m.id.startsWith('page-guide-') && m.id !== 'welcome')
        .map((m) => ({ role: m.role, content: m.content }));

      setMessages((prev) => [...prev, userMsg]);
      setIsLoading(true);

      const res = await sendChatMessage(
        text,
        historyPayload,
        buildApiPageContext(currentPageContext)
      );

      // Deduplicate recommended products against cards already shown in this session
      const freshProducts = [];
      for (const prod of res.products || []) {
        const key = getCanonicalProductKey(prod.id || prod.name);
        if (!key || shownProductKeysRef.current.has(key)) {
          continue;
        }
        shownProductKeysRef.current.add(key);
        freshProducts.push(prod);
      }

      const showContact = Boolean(res.showContactCard);
      const discussedLabel = showContact
        ? collectDiscussedProducts(messages, text, res.products).join(', ')
        : '';

      const assistantMsg = {
        id: `assistant-${Date.now()}`,
        role: 'assistant',
        content: res.reply,
        products: freshProducts,
        showContactCard: showContact,
        prefilledProduct: res.prefilledProduct || discussedLabel,
        followUpQuestions: res.followUpQuestions,
      };

      setMessages((prev) => [...prev, assistantMsg]);
      setIsLoading(false);
    },
    [isLoading, messages, currentPageContext]
  );

  const triggerRiyaPrompt = (prompt) => {
    if (layoutMode === 'floating') {
      setIsFloatingOpen(true);
    }
    handleSendChat(prompt);
  };

  const handleNavSolutionPick = (filterId) => {
    setActiveNav('Solutions');
    setActivePillar(filterId);
    setSolutionsOpen(false);
    if (layoutMode === 'floating' && ecosystemRef.current) {
      ecosystemRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  const handleEnquirySaved = useCallback((msgId, val) => {
    setEnquiryMap((prev) => ({ ...prev, [msgId]: val }));
  }, []);

  const renderProductCard = (product) => {
    const imgSrc = getProductImage(product.id || product.name);
    const showImg = imgSrc && !brokenImages[product.id];

    return (
      <article
        key={product.id}
        role="button"
        tabIndex={0}
        onClick={() =>
          triggerRiyaPrompt(`Tell me about ${product.name} and its clinical applications.`)
        }
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            triggerRiyaPrompt(`Tell me about ${product.name} and its clinical applications.`);
          }
        }}
        className="flex flex-col overflow-hidden rounded-2xl border border-[#E2EEF0] bg-white transition hover:border-[#0D6E7E] hover:shadow-md cursor-pointer"
      >
        {/* Fixed-Height Image Container */}
        <div
          onClick={
            showImg
              ? (e) => {
                  e.stopPropagation();
                  setLightboxImage({ src: imgSrc, alt: product.name });
                }
              : undefined
          }
          className={`group relative h-40 w-full shrink-0 overflow-hidden border-b border-[#E2EEF0]/70 bg-[#F2F8F9] ${
            showImg ? 'cursor-zoom-in' : ''
          }`}
        >
          {showImg ? (
            <>
              <img
                src={imgSrc}
                alt={product.name}
                loading="lazy"
                onError={() => setBrokenImages((prev) => ({ ...prev, [product.id]: true }))}
                className="h-full w-full object-contain p-2.5 transition-transform duration-200 group-hover:scale-105"
              />
              <button
                type="button"
                aria-label={`Zoom ${product.name} image`}
                onClick={(e) => {
                  e.stopPropagation();
                  setLightboxImage({ src: imgSrc, alt: product.name });
                }}
                className="absolute right-2.5 bottom-2.5 inline-flex h-7 w-7 items-center justify-center rounded-lg border border-[#E2EEF0] bg-white/90 text-rehax-teal opacity-85 shadow-xs transition hover:bg-rehax-teal hover:text-white group-hover:opacity-100 cursor-zoom-in"
              >
                <Maximize2 className="h-3.5 w-3.5" />
              </button>
            </>
          ) : (
            <div className="flex h-full w-full items-center justify-center text-rehax-teal">
              <Activity className="h-7 w-7 opacity-60" />
            </div>
          )}
        </div>

        {/* Card Body */}
        <div className="flex min-w-0 flex-1 flex-col p-3.5 text-left">
          <h3 className="shrink-0 font-heading text-[15.5px] font-bold leading-snug text-[#0E2431]">
            {product.name}
          </h3>

          <span className="mt-1.5 w-fit shrink-0 rounded-full bg-[#E6F6F8] px-2.5 py-0.5 text-[11.5px] font-medium text-[#0D6E7E]">
            {product.pillar}
          </span>

          <p className="mt-2 shrink-0 line-clamp-2 text-[13px] leading-relaxed text-[#556673]">
            {product.description}
          </p>

          <div className="mt-auto flex shrink-0 items-center justify-between gap-2 pt-3 text-[13px] font-semibold text-[#0D6E7E]">
            <span className="inline-flex items-center gap-1">
              <span>Ask Riya</span>
              <ArrowRight className="h-4 w-4" />
            </span>
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                handleSimulatePage(`product:${product.id}`);
              }}
              aria-label={`View ${product.name} page`}
              title={`Preview ${product.name} page`}
              className="inline-flex items-center gap-1 rounded-full border border-[#E2EEF0] bg-[#F2F8F9] px-2.5 py-1 text-[11.5px] font-medium text-rehax-navy transition-colors hover:border-rehax-teal hover:bg-rehax-badge hover:text-rehax-teal cursor-pointer"
            >
              <Eye className="h-3.5 w-3.5" />
              <span>View page</span>
            </button>
          </div>
        </div>
      </article>
    );
  };

  const renderEcosystemHeader = () => (
    <div ref={ecosystemRef} className="shrink-0 space-y-3 border-b border-[#E2EEF0] pb-4">
      <div>
        <div className="rehax-eyebrow flex items-center gap-2">
          <span className="h-2 w-2 rounded-full bg-rehax-teal" />
          THE REHAX ECOSYSTEM
        </div>
        <h2 className="rehax-section-h2 mt-1.5">
          <span className="text-rehax-navy">One ecosystem. </span>
          <span className="text-rehax-teal">Multiple recovery possibilities.</span>
        </h2>
      </div>

      {/* Compact 3-Stat Strip */}
      <div className="grid grid-cols-3 gap-2.5">
        {ECOSYSTEM_STATS.map((stat) => (
          <div
            key={stat.label}
            className="rounded-xl border border-[#E2EEF0] bg-[#F2F8F9]/60 px-3.5 py-2"
          >
            <div className="font-heading text-xl font-bold text-rehax-navy">{stat.value}</div>
            <div className="text-xs font-medium text-rehax-slate">{stat.label}</div>
          </div>
        ))}
      </div>

      {/* Single-Row Pillar Filter Pills */}
      <div className="flex flex-wrap items-center gap-2">
        {PILLAR_FILTERS.map((filter) => {
          const isActive = activePillar === filter.id;
          return (
            <button
              key={filter.id}
              type="button"
              onClick={() => setActivePillar(filter.id)}
              className={`whitespace-nowrap rounded-full border px-3.5 py-1.5 text-[13px] font-medium transition-colors cursor-pointer ${
                isActive
                  ? 'border-rehax-teal bg-rehax-teal text-white shadow-2xs'
                  : 'border-[#E2EEF0] bg-white text-rehax-navy hover:border-rehax-teal hover:text-rehax-teal'
              }`}
            >
              {filter.label}
            </button>
          );
        })}
      </div>
    </div>
  );

  const renderPageSimulatorSelect = () => (
    <label className="inline-flex items-center gap-1.5 text-xs text-rehax-slate">
      <span className="hidden sm:inline font-medium text-rehax-navy">Preview as page:</span>
      <select
        aria-label="Preview as page"
        value={currentPageContext.key}
        onChange={(e) => handleSimulatePage(e.target.value)}
        className="max-w-[180px] rounded-full border border-[#E2EEF0] bg-white px-2.5 py-1 text-xs font-medium text-rehax-navy focus:border-rehax-teal focus:outline-none cursor-pointer"
      >
        <optgroup label="General">
          {pageSimulatorGroups.general.map((item) => (
            <option key={item.key} value={item.key}>
              {item.label}
            </option>
          ))}
        </optgroup>
        <optgroup label="Clinical Pillars">
          {pageSimulatorGroups.pillars.map((item) => (
            <option key={item.key} value={item.key}>
              {item.label}
            </option>
          ))}
        </optgroup>
        <optgroup label="All 19 Products">
          {pageSimulatorGroups.products.map((item) => (
            <option key={item.key} value={item.key}>
              {item.label}
            </option>
          ))}
        </optgroup>
      </select>
    </label>
  );

  const navLinkCls = (name) =>
    `relative py-2 text-[15px] font-medium transition-colors cursor-pointer ${
      activeNav === name
        ? 'text-[#0D6E7E] border-b-2 border-[#0D6E7E]'
        : 'text-[#0E2431] hover:text-[#0D6E7E]'
    }`;

  return (
    <div className="min-h-screen bg-rehax-surface text-rehax-navy flex flex-col">
      {/* Sticky White Top Navbar matching rehax.in */}
      <header className="sticky top-0 z-30 flex h-[76px] shrink-0 items-center justify-between border-b border-[#E2EEF0] bg-white px-5 lg:px-10">
        {/* Left: Clean ReHAX™ wordmark ONLY */}
        <button
          type="button"
          onClick={() => {
            setActiveNav('Home');
            setActivePillar('all');
            setSolutionsOpen(false);
          }}
          className="flex items-center gap-1 text-left cursor-pointer focus:outline-none"
        >
          <span className="font-heading text-2xl font-bold tracking-tight text-[#03141A]">
            ReHAX<sup className="ml-0.5 text-xs font-semibold text-[#0D6E7E]">™</sup>
          </span>
        </button>

        {/* Right: Single Clean rehax.in Navigation Row */}
        <nav aria-label="Primary navigation" className="flex items-center gap-4 md:gap-7">
          <div className="hidden md:flex items-center gap-6">
            <button
              type="button"
              onClick={() => {
                setActiveNav('Home');
                setActivePillar('all');
                setSolutionsOpen(false);
              }}
              className={navLinkCls('Home')}
            >
              Home
            </button>

            <button
              type="button"
              onClick={() => {
                setActiveNav('About Us');
                setSolutionsOpen(false);
              }}
              className={navLinkCls('About Us')}
            >
              About Us
            </button>

            {/* Solutions Dropdown */}
            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setActiveNav('Solutions');
                  setSolutionsOpen((open) => !open);
                }}
                aria-expanded={solutionsOpen}
                className={`${navLinkCls('Solutions')} inline-flex items-center gap-1`}
              >
                <span>Solutions</span>
                <ChevronDown
                  className={`h-4 w-4 transition-transform ${solutionsOpen ? 'rotate-180' : ''}`}
                />
              </button>

              {solutionsOpen && (
                <div className="absolute top-full right-0 z-50 mt-2 w-60 rounded-2xl border border-[#E2EEF0] bg-white p-1.5 shadow-lg">
                  {SOLUTIONS_DROPDOWN.map((item) => (
                    <button
                      key={item.label}
                      type="button"
                      onClick={() => handleNavSolutionPick(item.filterId)}
                      className={`flex w-full items-center justify-between rounded-xl px-3.5 py-2.5 text-left text-[14px] font-medium transition-colors cursor-pointer ${
                        activePillar === item.filterId
                          ? 'bg-rehax-badge text-[#0D6E7E]'
                          : 'text-[#0E2431] hover:bg-rehax-surface hover:text-[#0D6E7E]'
                      }`}
                    >
                      <span>{item.label}</span>
                      <ArrowRight className="h-3.5 w-3.5 opacity-70" />
                    </button>
                  ))}
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={() => {
                setActiveNav('Experience');
                setSolutionsOpen(false);
              }}
              className={navLinkCls('Experience')}
            >
              Experience
            </button>

            <button
              type="button"
              onClick={() => {
                setActiveNav('Catalogue');
                setSolutionsOpen(false);
              }}
              className={navLinkCls('Catalogue')}
            >
              Catalogue
            </button>
          </div>

          <button
            type="button"
            onClick={() => {
              setSolutionsOpen(false);
              triggerRiyaPrompt('Request a quote or contact the ReHAX team');
            }}
            className="rounded-full bg-gradient-to-r from-[#4ECDC4] to-[#0D6E7E] px-6 py-2.5 text-[15px] font-semibold text-white shadow-sm transition-opacity hover:opacity-95 cursor-pointer"
          >
            Contact Us
          </button>
        </nav>
      </header>

      {layoutMode === 'split' ? (
        /* Split View: Locked Viewport Height on Desktop, Stacks Gracefully < 1024px */
        <main className="flex flex-col lg:h-[calc(100vh-76px)] lg:overflow-hidden">
          <div className="grid w-full flex-1 min-h-0 grid-cols-1 gap-4 px-4 py-3 lg:grid-cols-[minmax(360px,45%)_minmax(0,1fr)] lg:px-6">
            {/* Left Column: Full-Height Ecosystem Explorer */}
            <section
              aria-label="ReHAX Ecosystem Explorer"
              className="flex min-h-[540px] min-w-0 flex-col lg:h-full lg:min-h-0"
            >
              <div className="flex h-full min-h-0 flex-col overflow-hidden rounded-2xl border border-[#E2EEF0] bg-white p-4 shadow-sm sm:p-5">
                {renderEcosystemHeader()}
                <div className="rehax-scroll mt-4 flex-1 min-h-0 overflow-y-auto overscroll-contain pr-2 pb-6">
                  <div className="grid grid-cols-[repeat(auto-fill,minmax(220px,1fr))] items-stretch gap-4">
                    {filteredProducts.map(renderProductCard)}
                  </div>
                </div>
              </div>
            </section>

            {/* Right Column: Full-Height Chat Window */}
            <section
              aria-label="ReHAX Product Specialist Chat"
              className="flex min-h-[540px] min-w-0 flex-col lg:h-full lg:min-h-0"
            >
              <ChatWindow
                messages={messages}
                inputText={inputText}
                onInputChange={setInputText}
                isLoading={isLoading}
                onSend={handleSendChat}
                onReset={handleResetChat}
                onPreviewImage={setLightboxImage}
                enquiryMap={enquiryMap}
                onEnquirySaved={handleEnquirySaved}
                pageSwitchNotice={pageSwitchNotice}
                onShowPageGuide={handleShowPageGuide}
                onDismissPageNotice={() => setPageSwitchNotice(null)}
              />
            </section>
          </div>

          {/* Compact Utility Footer Strip (Zero Card Overlap) */}
          <footer className="flex h-11 shrink-0 items-center justify-between gap-3 border-t border-[#E2EEF0] bg-white px-5 text-[12.5px] text-[#556673]">
            <div className="flex items-center gap-3">
              <div className="inline-flex rounded-full border border-[#E2EEF0] bg-[#F2F8F9] p-0.5">
                <button
                  type="button"
                  onClick={() => setLayoutMode('split')}
                  className="inline-flex items-center gap-1.5 rounded-full bg-rehax-teal px-3 py-1 text-xs font-medium text-white transition-colors cursor-pointer"
                >
                  <LayoutGrid className="h-3.5 w-3.5" />
                  <span>Split View</span>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setLayoutMode('floating');
                    setIsFloatingOpen(true);
                  }}
                  className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium text-rehax-slate transition-colors hover:text-rehax-navy cursor-pointer"
                >
                  <MessageSquare className="h-3.5 w-3.5" />
                  <span>Floating Widget</span>
                </button>
              </div>
              {renderPageSimulatorSelect()}
            </div>
            <span className="hidden font-mono text-[12px] text-rehax-teal md:inline">
              {REHAX_CONTACT.phone} · {REHAX_CONTACT.email}
            </span>
          </footer>
        </main>
      ) : (
        /* Floating Widget Mode */
        <>
          <section className="relative overflow-hidden bg-rehax-dark text-white">
            <div className="pointer-events-none absolute -top-24 right-0 h-72 w-72 rounded-full bg-rehax-cyan/15 blur-3xl" />
            <div className="pointer-events-none absolute -bottom-24 left-12 h-64 w-64 rounded-full bg-rehax-teal/25 blur-3xl" />

            <div className="w-full px-5 py-10 sm:px-6 lg:px-10 lg:py-12">
              <div className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
                <div className="max-w-3xl">
                  <span className="rehax-eyebrow inline-flex items-center gap-2 rounded-full border border-rehax-cyan/30 bg-rehax-teal/30 px-3 py-1 !text-rehax-aqua">
                    <span className="h-1.5 w-1.5 rounded-full bg-rehax-cyan" />
                    REHAX™ REHABILITATION SOLUTIONS • 19 CLINICAL SYSTEMS
                  </span>
                  <h1 className="rehax-hero-title mt-3 text-white">
                    Connected Rehabilitation Ecosystems for{' '}
                    <span className="bg-gradient-to-r from-[#4ECDC4] to-[#9CE6F0] bg-clip-text text-transparent">
                      Modern Clinics
                    </span>
                  </h1>
                  <p className="rehax-chat-body mt-3 text-slate-300">
                    Explore robotics, body-weight support, neuromodulation, cardiopulmonary
                    exercise testing, and spinal decompression systems with guidance from our
                    product team.
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-3">
                  <button
                    type="button"
                    onClick={() => {
                      setIsFloatingOpen(true);
                      triggerRiyaPrompt('Explore all 3 rehabilitation pillars');
                    }}
                    className="rehax-btn-chip inline-flex items-center gap-2 rounded-full bg-rehax-aqua px-5 py-2.5 text-rehax-dark shadow-md transition-opacity hover:opacity-95 cursor-pointer"
                  >
                    Speak with Riya
                    <ArrowRight className="h-4 w-4" />
                  </button>
                  <a
                    href={`mailto:${REHAX_CONTACT.email}`}
                    className="rehax-btn-chip inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/5 px-4 py-2.5 text-rehax-aqua transition-colors hover:bg-white/10"
                  >
                    {REHAX_CONTACT.email}
                  </a>
                </div>
              </div>
            </div>
          </section>

          <main className="w-full flex-1 px-5 py-6 lg:px-10">
            <div className="rounded-2xl border border-[#E2EEF0] bg-white p-5 shadow-sm">
              {renderEcosystemHeader()}
              <div className="mt-4 grid grid-cols-1 items-stretch gap-4 pb-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                {filteredProducts.map(renderProductCard)}
              </div>
            </div>
          </main>

          <footer className="border-t border-[#E2EEF0] bg-white px-5 py-4 pb-20 text-sm text-rehax-slate lg:px-10">
            <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
              <span>
                <strong className="text-rehax-navy">ReHAX™</strong> • {REHAX_CONTACT.address}
              </span>
              <span className="font-mono text-rehax-teal">
                {REHAX_CONTACT.phone} • {REHAX_CONTACT.email}
              </span>
            </div>
          </footer>

          {/* Floating Chat Drawer (Resizable/Draggable on Desktop >= 640px, Bottom Sheet < 640px) */}
          {isFloatingOpen && (
            <div
              style={
                isDesktop
                  ? {
                      left: resolvedFloatingRect.left,
                      top: resolvedFloatingRect.top,
                      width: resolvedFloatingRect.width,
                      height: resolvedFloatingRect.height,
                    }
                  : undefined
              }
              className={
                isDesktop
                  ? `fixed z-40 ${
                      isInteracting
                        ? 'select-none transition-none'
                        : 'transition-[left,top,width,height] duration-200 ease-out'
                    }`
                  : 'fixed inset-x-3 bottom-20 z-40 h-[min(78vh,620px)]'
              }
            >
              {isDesktop && (
                <>
                  {/* Left Edge Resize Handle */}
                  <div
                    role="separator"
                    aria-orientation="vertical"
                    aria-label="Resize chat width"
                    onPointerDown={(e) => startFloatingResize('left', e)}
                    className="group absolute top-5 bottom-4 -left-1.5 z-20 flex w-3 items-center justify-center cursor-ew-resize"
                  >
                    <span className="h-12 w-1 rounded-full bg-transparent transition-colors group-hover:bg-[#4ECDC4]" />
                  </div>

                  {/* Top Edge Resize Handle */}
                  <div
                    role="separator"
                    aria-orientation="horizontal"
                    aria-label="Resize chat height"
                    onPointerDown={(e) => startFloatingResize('top', e)}
                    className="group absolute right-4 left-5 -top-1.5 z-20 flex h-3 items-center justify-center cursor-ns-resize"
                  >
                    <span className="h-1 w-12 rounded-full bg-transparent transition-colors group-hover:bg-[#4ECDC4]" />
                  </div>

                  {/* Top-Left Corner Resize Handle & Diagonal Grip */}
                  <div
                    role="separator"
                    aria-label="Resize chat corner"
                    onPointerDown={(e) => startFloatingResize('top-left', e)}
                    className="group absolute -top-1 -left-1 z-30 h-6 w-6 cursor-nwse-resize"
                  >
                    <svg
                      viewBox="0 0 12 12"
                      aria-hidden="true"
                      className="pointer-events-none absolute top-2 left-2 h-3 w-3 text-[#9CE6F0]/75 transition-colors group-hover:text-[#4ECDC4]"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.5"
                      strokeLinecap="round"
                    >
                      <path d="M2 7L7 2M2 10.5L10.5 2" />
                    </svg>
                  </div>
                </>
              )}

              <ChatWindow
                isFloating
                isDesktop={isDesktop}
                isExpanded={isExpanded}
                isWideInput={!isDesktop || resolvedFloatingRect.width >= 460}
                onToggleExpand={handleToggleExpandFloating}
                onHeaderPointerDown={isDesktop ? startFloatingDrag : undefined}
                onHeaderDoubleClick={isDesktop ? handleResetFloatingBounds : undefined}
                messages={messages}
                inputText={inputText}
                onInputChange={setInputText}
                isLoading={isLoading}
                onSend={handleSendChat}
                onReset={handleResetChat}
                onPreviewImage={setLightboxImage}
                enquiryMap={enquiryMap}
                onEnquirySaved={handleEnquirySaved}
                pageSwitchNotice={pageSwitchNotice}
                onShowPageGuide={handleShowPageGuide}
                onDismissPageNotice={() => setPageSwitchNotice(null)}
                onCloseFloating={() => setIsFloatingOpen(false)}
              />
            </div>
          )}

          <button
            type="button"
            onClick={() => setIsFloatingOpen((open) => !open)}
            aria-label={isFloatingOpen ? 'Minimize chat' : 'Chat with Riya'}
            className="rehax-btn-chip fixed right-5 bottom-4 z-40 inline-flex items-center gap-2 rounded-full border border-rehax-teal bg-rehax-dark px-5 py-2.5 text-white shadow-xl transition-transform hover:scale-105 cursor-pointer"
          >
            {isFloatingOpen ? (
              <>
                <X className="h-4 w-4 text-rehax-cyan" />
                Close Chat
              </>
            ) : (
              <>
                <span className="relative inline-flex h-2.5 w-2.5 shrink-0">
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />
                  <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-emerald-400" />
                </span>
                <MessageSquare className="h-4 w-4 text-rehax-cyan" />
                <span>{hasActiveChat ? 'Continue Chat' : 'Chat with Riya'}</span>
              </>
            )}
          </button>
        </>
      )}

      {/* Subtle Bottom-Left Demo Mode & Page Simulator Switcher (Floating mode only) */}
      {layoutMode === 'floating' && (
        <div className="fixed bottom-4 left-4 z-40 flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-full border border-[#E2EEF0] bg-white/95 p-0.5 shadow-md backdrop-blur">
            <button
              type="button"
              onClick={() => setLayoutMode('split')}
              className="inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium text-rehax-slate transition-colors hover:text-rehax-navy cursor-pointer"
            >
              <LayoutGrid className="h-3.5 w-3.5" />
              <span>Split View</span>
            </button>
            <button
              type="button"
              onClick={() => {
                setLayoutMode('floating');
                setIsFloatingOpen(true);
              }}
              className="inline-flex items-center gap-1.5 rounded-full bg-rehax-teal px-3 py-1 text-xs font-medium text-white transition-colors cursor-pointer"
            >
              <MessageSquare className="h-3.5 w-3.5" />
              <span>Floating Widget</span>
            </button>
          </div>
          <div className="rounded-full border border-[#E2EEF0] bg-white/95 px-2.5 py-1 shadow-md backdrop-blur">
            {renderPageSimulatorSelect()}
          </div>
        </div>
      )}

      {/* Full-Screen Zoom Lightbox */}
      {lightboxImage && (
        <ImageLightboxModal
          key={lightboxImage.src}
          image={lightboxImage}
          onClose={() => setLightboxImage(null)}
        />
      )}
    </div>
  );
}
