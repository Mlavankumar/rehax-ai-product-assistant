import { buildPreviewFollowUps, PREVIEW_PRODUCTS } from '../data/previewKnowledge.js';

export const PILLAR_PAGES = [
  {
    key: 'pillar:neuro',
    type: 'pillar',
    slug: 'neuro-rehabilitation',
    urlPath: '/neuro-rehabilitation',
    pillar: 'Neuro Rehabilitation',
    displayPillar: 'Neuro Rehabilitation',
    label: 'Neuro Rehabilitation',
    introText:
      "You're exploring **Neuro Rehabilitation**—our 7-stage continuum from early bedside mobilization (**SUPA**) and seated cycling (**REVA**) to overhead support (**Zevya**), robotic gait exoskeletons (**RoboWalker**, **RoboMill**, **ROBOMILL KIDS**, **RoboKid**), OT robotics (**MOVA**, **Stand-EZ**, **Ergo**), neuromodulation (**MagRex-P**, **MagRex-T**), and **VHCPX**.\n\nWhich system or comparison would you like to explore first?",
    starterPills: [
      'Compare REVA and SUPA trainers',
      'Explore Zevya ceiling support systems',
      'Compare RoboWalker and RoboMill gait',
      'Explore all 3 pillars',
    ],
  },
  {
    key: 'pillar:sports',
    type: 'pillar',
    slug: 'sports-medicine',
    urlPath: '/sports-medicine',
    pillar: 'Sports & Advanced Wellness',
    displayPillar: 'Sports & Medicine',
    label: 'Sports & Medicine',
    introText:
      "You're exploring **Sports & Medicine** (**Sports & Advanced Wellness**)—our 3-phase Assess, Reload & Return-to-Performance pathway uniting **Athletix Force (T137)** dual force plates, **VHCPX** cardiopulmonary testing, **CryoPush Pulse** cold compression, and **LEVA Series** offloading treadmills.\n\nWhich system would you like to look at?",
    starterPills: [
      'Compare LEVA PRO and LEVA FROUDE',
      'Athletix Force T137 specifications',
      'CryoPush Pulse wraps and features',
      'Explore all 3 pillars',
    ],
  },
  {
    key: 'pillar:spinal',
    type: 'pillar',
    slug: 'spinal-rehabilitation',
    urlPath: '/spinal-rehabilitation',
    pillar: 'Spinal Rehabilitation',
    displayPillar: 'Spinal Rehabilitation',
    label: 'Spinal Rehabilitation',
    introText:
      "You're exploring **Spinal Rehabilitation**—our Assess, Treat & Strengthen ecosystem combining **MOBEE SPINE** 3D mobility diagnostics, **Kinetrac DAVINCI** TWTL lordotic decompression, and **ICAROS HEALTH** VR core training.\n\nWhere would you like to begin?",
    starterPills: [
      'Kinetrac DAVINCI TWTL traction benefits',
      'MOBEE SPINE 3D assessment features',
      'ICAROS HEALTH core & back rehab',
      'Explore all 3 pillars',
    ],
  },
];

export const PRODUCT_PAGE_SLUGS = [
  { productId: 'mag_rex_p', slug: 'mag-rex', label: 'MAG REX', aliases: ['mag-rex', 'mag-rex-p', 'mag rex', 'mag rex-p', 'mag_rex_p'] },
  { productId: 'mag_rex_t', slug: 'mag-rex-t', label: 'MAG REX-T', aliases: ['mag-rex-t', 'mag rex-t', 'mag_rex_t'] },
  { productId: 'robowalker', slug: 'robowalker', label: 'ROBO WALKER', aliases: ['robowalker', 'robo-walker', 'robowalk'] },
  { productId: 'reva', slug: 'reva', label: 'REVA', aliases: ['reva'] },
  { productId: 'supa', slug: 'supa', label: 'SUPA', aliases: ['supa'] },
  { productId: 'zevya', slug: 'zevya', label: 'ZEVYA', aliases: ['zevya', 'zeyva'] },
  { productId: 'robomill', slug: 'robomill', label: 'ROBO MILL', aliases: ['robomill', 'robo-mill'] },
  { productId: 'robomill_kids', slug: 'robomill-kids', label: 'ROBO MILL KIDS', aliases: ['robomill-kids', 'robo-mill-kids', 'robomill_kids', 'robomill kids'] },
  { productId: 'robokid', slug: 'robokid', label: 'ROBOKID', aliases: ['robokid', 'ks-ydkf1'] },
  { productId: 'mova', slug: 'mova', label: 'MOVA', aliases: ['mova'] },
  { productId: 'stand_ez', slug: 'stand-ez', label: 'STAND-EZ', aliases: ['stand-ez', 'stand_ez', 'stand ez'] },
  { productId: 'ergo', slug: 'ergo', label: 'ERGO', aliases: ['ergo', 'ergo-series'] },
  { productId: 'leva', slug: 'leva', label: 'LEVA', aliases: ['leva', 'leva-series'] },
  { productId: 'vhcpx', slug: 'vhcpx', label: 'VHCPX', aliases: ['vhcpx', 'vhpcx', 'vh-cpet', 'vh cpet'] },
  { productId: 'athletix_force', slug: 'athletix-force', label: 'ATHLETIX FORCE', aliases: ['athletix-force', 'athletix_force', 'athletix force', 'athletix', 't137'] },
  { productId: 'cryopush', slug: 'cryopush', label: 'CRYOPUSH', aliases: ['cryopush', 'cryopush-pulse', 'cryopush pulse'] },
  { productId: 'kinetrac_davinci', slug: 'davinci', label: 'Kinetrac DAVINCI', aliases: ['davinci', 'kinetrac-davinci', 'kinetrac_davinci', 'kinetrac davinci', 'kinetrac'] },
  { productId: 'mobee_spine', slug: 'mobee-spine', label: 'MOBEE SPINE', aliases: ['mobee-spine', 'mobee_spine', 'mobee spine', 'mobee'] },
  { productId: 'icaros_health', slug: 'icaros-health', label: 'ICAROS HEALTH', aliases: ['icaros-health', 'icaros_health', 'icaros health', 'icaros'] },
];

export const HOME_PAGE_CONTEXT = {
  key: 'home',
  type: 'home',
  slug: '',
  urlPath: '/',
  pillar: null,
  label: 'Home',
};

const PRODUCT_BY_ID = Object.fromEntries(PREVIEW_PRODUCTS.map((p) => [p.id, p]));

const HOME_STARTER_PILLS = [
  'Neuro Rehabilitation',
  'Sports & Wellness',
  'Spinal Rehabilitation',
  'What is ReHAX?',
];

export function findProductSlugEntry(rawSlugOrId) {
  const clean = String(rawSlugOrId || '')
    .trim()
    .toLowerCase()
    .replace(/^\/+products\//, '')
    .replace(/\/+$/, '');
  if (!clean) return null;

  return (
    PRODUCT_PAGE_SLUGS.find(
      (entry) =>
        entry.slug === clean ||
        entry.productId === clean ||
        entry.aliases.includes(clean)
    ) || null
  );
}

export function buildProductPageContext(entry) {
  if (!entry) return HOME_PAGE_CONTEXT;
  const product = PRODUCT_BY_ID[entry.productId];
  if (!product) return HOME_PAGE_CONTEXT;
  return {
    key: `product:${entry.productId}`,
    type: 'product',
    productId: entry.productId,
    slug: entry.slug,
    urlPath: `/products/${entry.slug}`,
    name: product.name,
    displayName: entry.label,
    pillar: product.pillar,
    label: entry.label,
  };
}

export function getPageSimulatorOptions() {
  return {
    general: [HOME_PAGE_CONTEXT],
    pillars: PILLAR_PAGES,
    products: PRODUCT_PAGE_SLUGS.map(buildProductPageContext),
  };
}

export function resolvePageContextByKey(key) {
  if (!key || key === 'home') return HOME_PAGE_CONTEXT;
  const pillarHit = PILLAR_PAGES.find((p) => p.key === key);
  if (pillarHit) return pillarHit;
  if (key.startsWith('product:')) {
    const pid = key.slice('product:'.length);
    const entry = PRODUCT_PAGE_SLUGS.find((e) => e.productId === pid);
    if (entry) return buildProductPageContext(entry);
  }
  return HOME_PAGE_CONTEXT;
}

export function resolvePageContext({
  initialPageContext = null,
  pathname = typeof window !== 'undefined' ? window.location.pathname : '/',
  search = typeof window !== 'undefined' ? window.location.search : '',
} = {}) {
  // 1. Optional explicit prop override
  if (initialPageContext && typeof initialPageContext === 'object') {
    if (initialPageContext.key) return resolvePageContextByKey(initialPageContext.key);
    if (initialPageContext.type === 'product') {
      const entry = findProductSlugEntry(
        initialPageContext.slug || initialPageContext.productId || initialPageContext.name
      );
      if (entry) return buildProductPageContext(entry);
    }
    if (initialPageContext.type === 'pillar') {
      const pName = String(initialPageContext.pillar || initialPageContext.slug || '').toLowerCase();
      const pillarHit = PILLAR_PAGES.find(
        (p) => p.slug === pName || p.pillar.toLowerCase() === pName
      );
      if (pillarHit) return pillarHit;
    }
    if (initialPageContext.type === 'home') return HOME_PAGE_CONTEXT;
  }

  // 2. Query params (?product=... or ?page=...)
  const params = new URLSearchParams(search || '');
  const productParam = params.get('product');
  if (productParam) {
    const entry = findProductSlugEntry(productParam);
    if (entry) return buildProductPageContext(entry);
  }

  const pageParam = (params.get('page') || '').trim().toLowerCase();
  if (pageParam) {
    if (pageParam === 'home' || pageParam === 'solutions') return HOME_PAGE_CONTEXT;
    if (pageParam === 'neuro' || pageParam === 'neuro-rehabilitation') return PILLAR_PAGES[0];
    if (pageParam === 'sports' || pageParam === 'sports-medicine' || pageParam === 'wellness') {
      return PILLAR_PAGES[1];
    }
    if (pageParam === 'spinal' || pageParam === 'spinal-rehabilitation') return PILLAR_PAGES[2];
    const prodFallback = findProductSlugEntry(pageParam);
    if (prodFallback) return buildProductPageContext(prodFallback);
  }

  // 3. Pathname matching real rehax.in routes
  const cleanPath = String(pathname || '/').trim().toLowerCase().replace(/\/+$/, '') || '/';
  if (cleanPath === '/' || cleanPath === '/solutions') {
    return HOME_PAGE_CONTEXT;
  }

  const pillarMatch = PILLAR_PAGES.find((p) => cleanPath === p.urlPath);
  if (pillarMatch) return pillarMatch;

  if (cleanPath.startsWith('/products/')) {
    const slugPart = cleanPath.slice('/products/'.length);
    const entry = findProductSlugEntry(slugPart);
    if (entry) return buildProductPageContext(entry);
  }

  // 4. Default Home fallback
  return HOME_PAGE_CONTEXT;
}

export function buildApiPageContext(ctx) {
  if (!ctx || ctx.type === 'home') {
    return { type: 'home', label: 'Home' };
  }
  if (ctx.type === 'pillar') {
    return {
      type: 'pillar',
      pillar: ctx.pillar,
      slug: ctx.slug,
      label: ctx.label,
    };
  }
  if (ctx.type === 'product') {
    return {
      type: 'product',
      name: ctx.name,
      slug: ctx.slug,
      pillar: ctx.pillar,
      label: ctx.label,
    };
  }
  return { type: 'home', label: 'Home' };
}

export function buildPageOpeningMessage(
  ctx,
  { asMidChatIntro = false, omitDuplicateProductCard = false } = {}
) {
  const safeCtx = ctx || HOME_PAGE_CONTEXT;
  const msgId = asMidChatIntro ? `page-guide-${Date.now()}` : `welcome-${safeCtx.key}`;

  if (safeCtx.type === 'pillar') {
    return {
      id: msgId,
      role: 'assistant',
      content: safeCtx.introText,
      products: [],
      showContactCard: false,
      followUpQuestions: [...safeCtx.starterPills],
    };
  }

  if (safeCtx.type === 'product') {
    const prod = PRODUCT_BY_ID[safeCtx.productId];
    if (prod) {
      const followUps = buildPreviewFollowUps({
        scope: 'single_product',
        activeProducts: [prod],
        message: '',
        history: [],
      });
      return {
        id: msgId,
        role: 'assistant',
        content: `You're viewing **${prod.name}** (*${prod.category}*).\n\n${prod.description}`,
        products: omitDuplicateProductCard ? [] : [prod],
        showContactCard: false,
        followUpQuestions: followUps,
      };
    }
  }

  return {
    id: msgId,
    role: 'assistant',
    content:
      "Hi, I'm Riya from the ReHAX team.\nI can help you explore our rehabilitation systems, clinical pathways, and technical specifications—where would you like to start?",
    products: [],
    showContactCard: false,
    followUpQuestions: [...HOME_STARTER_PILLS],
  };
}
