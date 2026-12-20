import {
  buildPreviewFollowUps,
  hasExplicitContactIntent,
  PREVIEW_PRODUCTS,
  REHAX_PILLARS,
} from '../data/previewKnowledge';

const RAW_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/+$/, '');
const API_BASE_URL = RAW_BASE.endsWith('/api/chat')
  ? RAW_BASE.slice(0, -'/api/chat'.length)
  : RAW_BASE;
const CHAT_API_URL = `${API_BASE_URL}/api/chat`;
const ENQUIRY_API_URL = `${API_BASE_URL}/api/enquiry`;
const HEALTH_API_URL = `${API_BASE_URL}/api/health`;

const OFF_TOPIC_HINTS = [
  'weather',
  'recipe',
  'cook',
  'movie',
  'cricket',
  'football score',
  'bitcoin',
  'crypto',
  'stock market',
  'poem',
  'joke',
  'capital of',
  'write python',
  'javascript code',
  'laptop',
];

const PAGE_CITATION_RE = /\s*\(?\b(?:Catalogue\s+)?(?:pp?\.\s*\d+(?:\s*[-–,]\s*\d+)*|pages?\s*\d+(?:\s*[-–,]\s*\d+)*)\)?/gi;

export function stripPageCitations(text) {
  if (!text) return '';
  return String(text)
    .replace(PAGE_CITATION_RE, '')
    .replace(/[ \t]{2,}/g, ' ')
    .replace(/\s+([.,;:])/g, '$1')
    .trim();
}

function findProductById(id) {
  return PREVIEW_PRODUCTS.find((p) => p.id === id);
}

const ARITHMETIC_ONLY_RE = /^\s*(?:what\s+is\s+)?\d+\s*[+\-*/]\s*\d+\s*\??\s*$/i;

function generateLocalResponse(message, history = [], pageContext = null) {
  const raw = (message || '').trim();
  const q = raw.toLowerCase();

  if (OFF_TOPIC_HINTS.some((kw) => q.includes(kw)) || ARITHMETIC_ONLY_RE.test(message || '')) {
    return {
      reply:
        "I'm **Riya** from the ReHAX™ team, and I specialize exclusively in ReHAX™ rehabilitation equipment, clinical pathways, and facility enquiries.\n\nI can't assist with unrelated topics, but I'd be happy to help you compare our **19 rehabilitation systems** across Neuro, Sports & Advanced Wellness, and Spinal Rehabilitation.",
      products: [],
      showContactCard: false,
      followUpQuestions: buildPreviewFollowUps({ scope: 'off_topic', message, history }),
    };
  }

  if (hasExplicitContactIntent(message)) {
    const matchedInQuery = PREVIEW_PRODUCTS.filter(
      (prod) => prod.keywords.some((kw) => q.includes(kw)) || q.includes(prod.name.toLowerCase())
    ).slice(0, 2);
    return {
      reply:
        `Pricing depends on your facility configuration, clinical setup, and selected options, so we prepare tailored quotes for each center.\n\nOur direct phone, WhatsApp, email, and callback options are right below, and you can continue chatting with me here anytime.`,
      products: [],
      showContactCard: true,
      followUpQuestions: matchedInQuery.length
        ? buildPreviewFollowUps({
            scope: 'single_product',
            activeProducts: [matchedInQuery[0]],
            message,
            history,
          })
        : buildPreviewFollowUps({ scope: 'overview', message, history }),
    };
  }

  const matchedDirect = PREVIEW_PRODUCTS.filter(
    (prod) => q.includes(prod.name.toLowerCase()) || prod.keywords.some((kw) => q.includes(kw))
  );
  if (matchedDirect.length >= 2 && (q.includes('compare') || q.includes(' vs ') || q.includes('difference'))) {
    const pair = matchedDirect.slice(0, 2);
    const lines = pair
      .map((p) => `• **${p.name}** (*${p.category}*): ${p.description}`)
      .join('\n');
    return {
      reply: `Here is how **${pair[0].name}** and **${pair[1].name}** compare for clinical setup:\n\n${lines}`,
      products: pair,
      showContactCard: false,
      followUpQuestions: buildPreviewFollowUps({
        scope: 'comparison',
        activeProducts: pair,
        message,
        history,
      }),
    };
  }

  if (
    q.includes('what is rehax') ||
    q.includes('pillar') ||
    q.includes('all 3') ||
    q.includes('overview') ||
    q.includes('ecosystem')
  ) {
    const pillarBullets = REHAX_PILLARS.map((p) => `• **${p.name}**: ${p.summary}`).join('\n');
    return {
      reply: `The **ReHAX™** rehabilitation portfolio spans **19 clinical systems (28 models)** organized across three core pillars:\n\n${pillarBullets}\n\nSelect a clinical pillar below to explore specific systems.`,
      products: [
        findProductById('reva'),
        findProductById('leva'),
        findProductById('kinetrac_davinci'),
      ].filter(Boolean),
      showContactCard: false,
      followUpQuestions: buildPreviewFollowUps({ scope: 'overview', message, history }),
    };
  }

  if (q.includes('neuro rehabilitation') || q === 'neuro') {
    const neuroProds = PREVIEW_PRODUCTS.filter((p) => p.pillar === 'Neuro Rehabilitation').slice(0, 3);
    return {
      reply:
        'Our **Neuro Rehabilitation** continuum spans **7 clinical recovery stages**—from early ICU bedside mobilization (`SUPA`) and seated simultaneous cycling (`REVA`) to ceiling body-weight support (`Zevya`), robotic gait exoskeletons (`RoboWalker`, `RoboMill`, `ROBOMILL KIDS`, `RoboKid`), OT robotics (`MOVA`, `Stand-EZ`, `Ergo`), neuromodulation (`MagRex-P`, `MagRex-T`), and `VHCPX`.',
      products: neuroProds,
      showContactCard: false,
      followUpQuestions: buildPreviewFollowUps({
        scope: 'pillar',
        activePillar: 'Neuro Rehabilitation',
        message,
        history,
      }),
    };
  }

  if (q.includes('sports') || q.includes('wellness')) {
    const sportsProds = PREVIEW_PRODUCTS.filter(
      (p) => p.pillar === 'Sports & Advanced Wellness'
    ).slice(0, 3);
    return {
      reply:
        'Our **Sports & Advanced Wellness** pathway connects **3 phases (Assess, Reload & Return-to-Performance)** using `Athletix Force (T137)` dual force plates, `VHCPX` cardiopulmonary testing, `CryoPush Pulse` cold pneumatic compression, and `LEVA Series` differential air-pressure treadmills.',
      products: sportsProds,
      showContactCard: false,
      followUpQuestions: buildPreviewFollowUps({
        scope: 'pillar',
        activePillar: 'Sports & Advanced Wellness',
        message,
        history,
      }),
    };
  }

  if (q.includes('reva') && q.includes('supa')) {
    const reva = findProductById('reva');
    const supa = findProductById('supa');
    return {
      reply:
        'Here is how **REVA** and **SUPA** complement each other across early Neuro Rehabilitation:\n\n• **REVA:** Seated active-passive trainer for chair/wheelchair patients enabling **simultaneous arm and leg cycling**.\n• **SUPA:** Bedside/supine ICU cycle with adjustable horizontal over-bed arm for lower-limb therapy (`Arm and leg exercise simultaneously: NO`).',
      products: [reva, supa].filter(Boolean),
      showContactCard: false,
      followUpQuestions: buildPreviewFollowUps({
        scope: 'comparison',
        activeProducts: [reva, supa].filter(Boolean),
        message,
        history,
      }),
    };
  }

  if (q.includes('leva') || q.includes('froude') || q.includes('treadmill') || q.includes('offloading')) {
    const leva = findProductById('leva');
    const isComparison = q.includes('leva pro') && q.includes('froude');
    return {
      reply:
        'The **LEVA Series** uses differential air-pressure bodyweight offloading across three clinical tiers:\n\n• **LEVA (Standard):** Manual pressure regulator, static offloading, `1–12 km/h` speed range.\n• **LEVA PRO:** Automatic static offloading, height adjustment, `1` force plate + `4` load cells for GRF/COP/cadence/step-length reporting, `10` custom protocols, `1–12 km/h`.\n• **LEVA FROUDE SERIES:** **Dynamic Load Locking**, `2` force plates + `8` load cells, integrated camera, motion diagnostics, `50` custom protocols, and speeds up to `18 km/h`.',
      products: leva ? [leva] : [],
      showContactCard: false,
      followUpQuestions: buildPreviewFollowUps({
        scope: isComparison ? 'comparison' : 'single_product',
        activeProducts: leva ? [leva] : [],
        activeModels: isComparison ? ['LEVA PRO', 'LEVA FROUDE'] : [],
        message,
        history,
      }),
    };
  }

  if (
    q.includes('pediatric') ||
    q.includes('kid') ||
    q.includes('child') ||
    q.includes('robokid') ||
    q.includes('ks-ydkf1')
  ) {
    const rmk = findProductById('robomill_kids');
    const rk = findProductById('robokid');
    return {
      reply:
        'ReHAX offers two dedicated pediatric robotic gait-training exoskeletons:\n\n• **ROBOMILL KIDS**: Overground real-ground walking trainer for children `110–145 cm` tall (`<100 kg` capacity, `82 kg` unit weight, `105 cm` length, `6 hrs` battery backup, bilateral or left/right leg training).\n• **ROBOKID (KS-YDKF1)**: Pediatric exoskeleton for `0.8–1.6 m` height (`260–350 mm` inner hip width, `90 kg` unit weight, `4 hrs` replaceable battery) designed around neuroplasticity.',
      products: [rmk, rk].filter(Boolean),
      showContactCard: false,
      followUpQuestions: buildPreviewFollowUps({
        scope: 'comparison',
        activeProducts: [rmk, rk].filter(Boolean),
        message,
        history,
      }),
    };
  }

  if (
    q.includes('spinal') ||
    q.includes('decompression') ||
    q.includes('kinetrac') ||
    q.includes('davinci') ||
    q.includes('twtl') ||
    q.includes('disc') ||
    q.includes('mobee') ||
    q.includes('icaros')
  ) {
    const mobee = findProductById('mobee_spine');
    const davinci = findProductById('kinetrac_davinci');
    const icaros = findProductById('icaros_health');
    const isSpecificDavinci = q.includes('kinetrac') || q.includes('davinci') || q.includes('twtl');

    return {
      reply: isSpecificDavinci
        ? '**Kinetrac DAVINCI** (manufactured by HANMED Co., Ltd., Korea) is a curve-respecting spinal decompression & traction system:\n\n• **TWTL Target Lordosis Decompression:** Follows the natural S-curve of the human spine, achieving lower intradiscal pressure (`L1–L2`: `-2435` vs `-2208` mmHg; `L4–L5`: `-2620` vs `-1903` mmHg; `L5–S1`: `-1981` vs `-1221` mmHg) versus linear traction (Elsevier, 2014).\n• **4 Therapy Modules:** Lumbar twist (`0° to -20°` on spinal axis), Psoas hip flexion/extension (`0° to -20°`), 3D cervical restoration (`+5° to -15°` flex/ext, `±15°` twist), and smart auto-locking leg adjustment.'
        : 'Our **Spinal Rehabilitation** pathway pairs objective assessment, targeted decompression, and core strengthening:\n\n• **1. MOBEE SPINE**: Handheld 3D spine mobility sensor for multi-plane screening & progress tracking.\n• **2. KINETRAC DAVINCI**: TWTL lordotic decompression (`L1–S1` verified IDP reduction), psoas release, and 3D cervical restoration.\n• **3. ICAROS HEALTH**: Class I EU MDR VR system (`ICAROS NEXT`) for core, trunk, and lower-back stabilization.',
      products: isSpecificDavinci ? [davinci].filter(Boolean) : [mobee, davinci, icaros].filter(Boolean),
      showContactCard: false,
      followUpQuestions: isSpecificDavinci
        ? buildPreviewFollowUps({
            scope: 'single_product',
            activeProducts: davinci ? [davinci] : [],
            message,
            history,
          })
        : buildPreviewFollowUps({
            scope: 'pillar',
            activePillar: 'Spinal Rehabilitation',
            message,
            history,
          }),
    };
  }

  if (q.includes('vhcpx') || q.includes('cpet') || q.includes('btl')) {
    const vhcpx = findProductById('vhcpx');
    return {
      reply:
        '**VHCPX (VH CPET)** is ReHAX’s all-in-one Cardiopulmonary Exercise Testing system. Compared against the **BTL CPET** benchmark:\n\n• **Platform & Concept:** VH CPET runs on **Apple macOS (iMacOS)** with HD 5000 display support and **Temporal (time-axis) CPET**, whereas BTL CPET uses Windows Classic CPET.\n• **ECG & Collector:** VH CPET includes **12-lead + EASI 18-lead** via **Bluetooth** and a **3-in-1 collector** (ECG, respiration, calibrator, `2"` color screen, `700 g`, replaceable `6 hr` battery); BTL uses separate Wi-Fi ECG (`150 g`, `8 hr`) and respiration sensors.\n• **Note:** *BTL CPET is referenced strictly as a competitor benchmark, not a ReHAX product.*',
      products: vhcpx ? [vhcpx] : [],
      showContactCard: false,
      followUpQuestions: buildPreviewFollowUps({
        scope: 'single_product',
        activeProducts: vhcpx ? [vhcpx] : [],
        message,
        history,
      }),
    };
  }

  const matched = PREVIEW_PRODUCTS.filter(
    (prod) => prod.keywords.some((kw) => q.includes(kw)) || q.includes(prod.name.toLowerCase())
  ).slice(0, 3);

  const isVagueQuery =
    matched.length === 0 &&
    (/\b(?:this|it|its|that|these|those|the device|the system|features?|specs?|indications?|who needs)\b/i.test(raw) ||
      raw.split(/\s+/).length <= 7);

  if (matched.length === 0 && isVagueQuery && pageContext) {
    if (pageContext.type === 'product') {
      const ctxProd = PREVIEW_PRODUCTS.find(
        (p) =>
          p.id === pageContext.productId ||
          p.name.toLowerCase() === String(pageContext.name || '').toLowerCase()
      );
      if (ctxProd) {
        const specsSummary = Object.entries(ctxProd.specs || {})
          .map(([k, v]) => `• **${k}:** ${v}`)
          .join('\n');
        const indSummary = Array.isArray(ctxProd.indications) && ctxProd.indications.length
          ? `\n\n**Clinical Indications:** ${ctxProd.indications.join(', ')}`
          : '';
        return {
          reply: `Here are the details for **${ctxProd.name}** (*${ctxProd.category}*):\n\n${ctxProd.description}\n\n${specsSummary}${indSummary}`,
          products: [ctxProd],
          showContactCard: false,
          followUpQuestions: buildPreviewFollowUps({
            scope: 'single_product',
            activeProducts: [ctxProd],
            message,
            history,
          }),
        };
      }
    } else if (pageContext.type === 'pillar' && pageContext.pillar) {
      const pillarProds = PREVIEW_PRODUCTS.filter((p) => p.pillar === pageContext.pillar).slice(0, 3);
      return {
        reply: `Within **${pageContext.label || pageContext.pillar}**, our systems include ${pillarProds.map((p) => `**${p.name}**`).join(', ')}.`,
        products: pillarProds,
        showContactCard: false,
        followUpQuestions: buildPreviewFollowUps({
          scope: 'pillar',
          activePillar: pageContext.pillar,
          message,
          history,
        }),
      };
    }
  }

  if (matched.length > 0) {
    const lines = matched
      .map((p) => `• **${p.name}** (*${p.category}*): ${p.description}`)
      .join('\n');
    return {
      reply: `Here are the details for the ReHAX™ rehabilitation systems matching your query:\n\n${lines}`,
      products: matched,
      showContactCard: false,
      followUpQuestions: buildPreviewFollowUps({
        scope: matched.length >= 2 ? 'comparison' : 'single_product',
        activeProducts: matched,
        message,
        history,
      }),
    };
  }

  return {
    reply:
      "I'd be happy to help you explore any of ReHAX™'s **19 rehabilitation systems (28 models)** across **Neuro Rehabilitation**, **Sports & Advanced Wellness**, and **Spinal Rehabilitation**.",
    products: [findProductById('mag_rex_p'), findProductById('athletix_force')].filter(Boolean),
    showContactCard: false,
    followUpQuestions: buildPreviewFollowUps({ scope: 'overview', message, history }),
  };
}

/**
 * Quietly verify backend availability on mount without exposing technical status.
 */
export async function checkBackendHealth() {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 2000);
  try {
    const res = await fetch(HEALTH_API_URL, { signal: controller.signal });
    clearTimeout(timer);
    if (!res.ok) return { reachable: false };
    const data = await res.json();
    return {
      reachable: true,
      ready: Boolean(data.gemini_configured && Number(data.indexed_documents) > 0),
    };
  } catch {
    clearTimeout(timer);
    return { reachable: false, ready: false };
  }
}

/**
 * Submit a B2B quote/callback request to /api/enquiry.
 */
export async function submitEnquiry(payload) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 5000);
  try {
    const res = await fetch(ENQUIRY_API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: payload.name,
        organization: payload.organization || '',
        contact: payload.contact,
        product_interest: payload.productInterest || payload.product_interest || '',
        notes: payload.notes || '',
      }),
      signal: controller.signal,
    });
    clearTimeout(timer);
    if (!res.ok) {
      throw new Error('Enquiry request unavailable');
    }
    const data = await res.json();
    return { saved: true, ...data };
  } catch {
    clearTimeout(timer);
    return {
      saved: false,
      status: 'recorded',
      enquiry_id: null,
      message: 'Your request has been prepared for our team.',
    };
  }
}

/**
 * Send a visitor message and return Riya's grounded product specialist reply.
 */
export async function sendChatMessage(message, history = [], pageContext = null) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30000);

  try {
    const response = await fetch(CHAT_API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message,
        history,
        ...(pageContext ? { page_context: pageContext } : {}),
      }),
      signal: controller.signal,
    });
    clearTimeout(timer);

    if (!response.ok) {
      return generateLocalResponse(message, history, pageContext);
    }

    const data = await response.json();
    const rawProducts = data.recommended_products || data.products || [];
    return {
      reply: stripPageCitations(data.reply || data.answer || ''),
      products: Array.isArray(rawProducts) ? rawProducts : [],
      showContactCard: Boolean(data.showContactCard ?? data.show_contact_card),
      followUpQuestions: Array.isArray(data.followUpQuestions ?? data.follow_up_questions)
        ? data.followUpQuestions ?? data.follow_up_questions
        : [],
    };
  } catch {
    clearTimeout(timer);
    await new Promise((resolve) => setTimeout(resolve, 450));
    return generateLocalResponse(message, history, pageContext);
  }
}
