// Product knowledge dataset for ReHAX™ Rehabilitation Solutions

export const STARTER_PROMPTS = [
  'Explore all 3 rehabilitation pillars',
  'Compare LEVA treadmill models',
  'Spinal decompression options',
  'Pediatric gait exoskeletons',
];

export const REHAX_CONTACT = {
  company: 'ReHAX™',
  phone: '+91 9866924411',
  whatsappDigits: '919866924411',
  email: 'hello@rehax.in',
  address:
    'Shed-A, Sy No 534/P Kistapur Village, Kistapur, Hyderabad, Medchal-Malkajgiri, Telangana, 501401',
};

const EXPLICIT_CONTACT_INTENT_RE = /\b(?:contacts?|talk\s+to|speak\s+(?:to|with)|chat\s+with|connect\s+(?:with|to\s+the\s+team|me)|reach\s+(?:out|you|rehax|the\s+team)|team|people|staff|human|rep|sales|representatives?|phone|calls?|callbacks?|whatsapp|emails?|mail|address|office|location|price|pricing|costs?|how\s+much|budget|quotes?|quotations?|demos?|demonstrations?|trials?|walkthroughs?|visits?|buy|purchase|orders?|enquir(?:y|ies)|inquir(?:y|ies)|schedule)\b/i;

export function hasExplicitContactIntent(message) {
  if (!message) return false;
  return EXPLICIT_CONTACT_INTENT_RE.test(String(message));
}

export const REHAX_PILLARS = [
  {
    id: 'neuro',
    name: 'Neuro Rehabilitation',
    summary:
      '7-stage continuum from early bedside lying mobilization to seated cycling, supported standing, overhead body-weight support, robotic gait exoskeletons, OT hand training, neuromodulation, and CPET.',
    highlights: ['SUPA', 'REVA', 'ZEVYA', 'ROBOWALKER', 'ROBOMILL', 'ROBOKID', 'MOVA', 'STAND-EZ', 'ERGO', 'MAG REX-P/T', 'VHCPX'],
  },
  {
    id: 'sports',
    name: 'Sports & Advanced Wellness',
    summary:
      '3-phase Assess, Reload & Return-to-Performance pathway connecting dual force-plate testing, cardiopulmonary diagnostics, cold pneumatic compression, and anti-gravity treadmill training.',
    highlights: ['ATHLETIX FORCE', 'VHCPX', 'CRYOPUSH', 'LEVA Series'],
  },
  {
    id: 'spinal',
    name: 'Spinal Rehabilitation',
    summary:
      'Assess, Treat, and Strengthen ecosystem combining handheld 3D spine mobility diagnostics, curve-respecting TWTL lordotic decompression, and VR core strengthening.',
    highlights: ['MOBEE SPINE', 'KINETRAC DAVINCI', 'ICAROS HEALTH'],
  },
];

export const PREVIEW_PRODUCTS = [
  {
    id: 'reva',
    name: 'REVA',
    pillar: 'Neuro Rehabilitation',
    category: 'Active-Passive Seated Cycle Trainer',
    keywords: ['reva', 'arm and leg', 'seated cycle', 'wheelchair cycle'],
    description:
      'Seated active-passive rehabilitation cycle enabling simultaneous arm and leg training for coordinated whole-body movement and cardiovascular conditioning.',
    specs: {
      'Training Modes': 'Arm, Passive, Assisting, Isokinetic',
      'Speed / Resistance': '1–60 r/min | 0–20 Gear',
      'Spasticity / Games': '1–6 Gear | 6 Interactive Games',
      'Symmetry Display': 'Numerical % chart',
    },
    indications: ['Stroke rehabilitation', 'Traumatic brain injury', 'Spinal cord injury', 'Joint dysfunction'],
  },
  {
    id: 'supa',
    name: 'SUPA',
    pillar: 'Neuro Rehabilitation',
    category: 'Bedside / Supine Cycle Trainer',
    keywords: ['supa', 'supine', 'bedside', 'icu', 'bedbound'],
    description:
      'Bedside/supine cycle trainer with an adjustable horizontal arm for ICU, acute, and postoperative patients who cannot safely transfer to a chair.',
    specs: {
      'Training Modes': 'Active, Passive, Assisting, Isokinetic',
      'Simultaneous Arm+Leg': 'No (Supine/Bedside focus)',
      'Speed / Resistance': '1–60 r/min | 0–20 Gear',
      'Protections': 'Spasm, E-stop, Overspeed, High-RPM',
    },
    indications: ['ICU & acute early mobilization', 'Stroke & TBI', 'Spinal cord injury', 'Postoperative recovery'],
  },
  {
    id: 'zevya',
    name: 'ZEVYA',
    pillar: 'Neuro Rehabilitation',
    category: 'Ceiling Body-Weight Support System',
    keywords: ['zevya', 'zeyva', 'ceiling', 'overhead', 'body weight support', 'bws', 'track'],
    description:
      'Overhead ceiling rehabilitation systems (Zevya-1..4 Static and Zevya-C Dynamic) providing continuous body-weight support for fall-safe gait and stair training.',
    specs: {
      'Models': 'Zevya-1, 2, 3, 4 (Static) | Zevya-C (Dynamic)',
      'Track Types': 'Straight, Loop, H-type (Straight on Zevya-C)',
      'Zevya-C Exclusives': 'Dynamic BWS, stair walk, sit-to-stand',
      'Weight Measure': 'Zevya-2, Zevya-3, Zevya-4, Zevya-C',
    },
    indications: ['Adult & pediatric gait training', 'Stroke & TBI', 'Spinal cord injury', 'Balance & mobility'],
  },
  {
    id: 'robowalker',
    name: 'ROBOWALKER',
    pillar: 'Neuro Rehabilitation',
    category: 'Powered Lower-Limb Gait Exoskeleton',
    keywords: ['robowalker', 'robowalk', 'wal-d1', 'wal-d2', 'exoskeleton'],
    description:
      'Powered lower-limb exoskeleton (WAL-D1, WAL-D2) paired with a stable walking frame for controlled hip and knee overground gait training.',
    specs: {
      'WAL-D1 / WAL-D2 Height': '150–170 cm / 170–190 cm',
      'Max User Weight': '≤ 120 kg (Age 18–70 yrs)',
      'Battery Capacity': '21Ah',
      'Training Modes': 'Passive, Walk-in-Place, Active, Backward, Resistance',
    },
    indications: ['Functional gait rehabilitation', 'Overground stepping', 'Strength & balance recovery'],
  },
  {
    id: 'robomill',
    name: 'ROBOMILL',
    pillar: 'Neuro Rehabilitation',
    category: 'Overground Gait-Training Exoskeleton',
    keywords: ['robomill', 'bzrh02', 'left right leg', 'unilateral'],
    description:
      'Overground lower-limb exoskeleton (BZRH02) supporting bilateral walking and targeted single-leg (Left/Right) rehabilitation.',
    specs: {
      'Model / Height': 'BZRH02 | 150–190 cm',
      'Max User Weight': '≤ 120 kg (Age 18–70 yrs)',
      'System Weight': '102 kg net / 141 kg gross',
      'Modes': 'Walking Training, Left / Right Leg Training',
    },
    indications: ['Gait & mobility programs', 'Affected-side lower-limb training', 'Functional rehabilitation'],
  },
  {
    id: 'robomill_kids',
    name: 'ROBOMILL KIDS',
    pillar: 'Neuro Rehabilitation',
    category: 'Pediatric Overground Exoskeleton',
    keywords: ['robomill kids', 'pediatric', 'kid', 'kids', 'child', 'children', 'gait'],
    description:
      'Pediatric overground gait-training exoskeleton supporting real-ground walking, bilateral gait training, and targeted single-leg practice for children.',
    specs: {
      'User Height': '110–145 cm (Pediatric)',
      'Weight Capacity': '< 100 kg',
      'Unit Weight / Length': '82 kg (125 kg gross) | 105 cm',
      'Battery / Charging': '6 hrs backup / 6 hrs charge',
    },
    indications: ['Pediatric neurological disorders', 'Inherited muscle diseases', 'Brain injury & post-surgical rehab'],
  },
  {
    id: 'robokid',
    name: 'ROBOKID (KS-YDKF1)',
    pillar: 'Neuro Rehabilitation',
    category: 'Intelligent Pediatric Lower-Limb Exoskeleton',
    keywords: ['robokid', 'ks-ydkf1', 'pediatric', 'kid', 'kids', 'child', 'children', 'exoskeleton'],
    description:
      'Pediatric lower-limb robotic exoskeleton (KS-YDKF1) designed around neuroplasticity for standardized, repetitive childhood gait therapy.',
    specs: {
      'Model / Weight': 'KS-YDKF1 | 90 kg',
      'Applicable Height': '0.8–1.6 m',
      'Inner Hip Width': '260–350 mm',
      'Endurance': '4 hours (Replaceable battery)',
    },
    indications: ['Pediatric lower-limb motor impairments', 'Balance, posture & natural gait learning'],
  },
  {
    id: 'mova',
    name: 'MOVA',
    pillar: 'Neuro Rehabilitation',
    category: 'Dynamic Standing Frame & Balance Trainer',
    keywords: ['mova', 'standing frame', 'balance', 'rehax-soft', 'postural'],
    description:
      'Fall-safe dynamic standing frame with spring resistance and Rehax-soft assessment and gaming software for postural control in clinics and home.',
    specs: {
      'User Height': '135–200 cm (53–78 in.)',
      'Max User Weight': '140 kg (309 lbs.)',
      'Software': 'Rehax-soft (Assessment, Gaming, Reports)',
      'Safety': 'Fall-safe design, spring resistance',
    },
    indications: ['Static & anticipatory postural control', 'Dual-task balance', 'Patients unable to stand'],
  },
  {
    id: 'stand_ez',
    name: 'STAND-EZ',
    pillar: 'Neuro Rehabilitation',
    category: 'Supported Standing & Sit-to-Stand Transfer',
    keywords: ['stand-ez', 'stand ez', 'sit to stand', 'transfer', 'standing'],
    description:
      'Supported standing and sit-to-stand transfer system that replaces risky manual patient lifting with safe, controlled weight-bearing mobilization.',
    specs: {
      'Key Operations': 'Transfer, Trunk & Arm Strengthening, Standing',
      'Clinical Advantage': 'Reduces manual handling & joint impact',
      'Care Access': 'Supports Clinical Care & Inspection',
    },
    indications: ['Orthopaedic rehabilitation', 'Neurological & geriatric care', 'Sports early mobilization'],
  },
  {
    id: 'ergo',
    name: 'ERGO Series',
    pillar: 'Neuro Rehabilitation',
    category: 'Upper-Limb & Hand OT Table',
    keywords: ['ergo', 'ergo lift', 'ergo vision', 'ot table', 'hand', 'upper limb', 'occupational'],
    description:
      'Mechanical and interactive upper-limb occupational therapy table family (ERGO, ERGO LIFT, ERGO VISION) for grip, forearm rotation, and fine motor dexterity.',
    specs: {
      'ERGO': 'Mechanical OT training (Fixed height)',
      'ERGO LIFT': '+ Motorized Table Height Adjustment',
      'ERGO VISION': '+ Height Adj., Interactive Games & Reports',
      'User Limits': '135–200 cm | Max 140 kg',
    },
    indications: ['Stroke & SCI hand dysfunction', 'Rheumatoid/osteoarthritis', 'Hand fractures & post-op weakness'],
  },
  {
    id: 'mag_rex_p',
    name: 'MAG REX-P',
    pillar: 'Neuro Rehabilitation',
    category: 'Peripheral Magnetic Stimulation (PMS)',
    keywords: ['mag rex-p', 'magrex-p', 'magrex p', 'pms', 'peripheral magnetic', 'urinary'],
    description:
      'Non-contact, electrode-free peripheral magnetic stimulator delivering deep tissue electromagnetic pulses for pain, musculoskeletal rehab, and uro-gynecology.',
    specs: {
      'Magnetic Intensity': 'Up to 7.5 Tesla | 1 to 150 Hz',
      'Programs / Modes': '30 Basic + 30 Custom | 4 Modulation Modes',
      'Interface / Arm': '10.1" Touchscreen | 360° Rotatable Arm',
      'Cooling': 'Water Cooling (Non-contact, Non-invasive)',
    },
    indications: ['Acute & chronic pain', 'Ligament & inflammatory injuries', 'Urinary incontinence', 'MSK rehab'],
  },
  {
    id: 'mag_rex_t',
    name: 'MAG REX-T',
    pillar: 'Neuro Rehabilitation',
    category: 'Transcranial Magnetic Stimulation (TMS)',
    keywords: ['mag rex-t', 'magrex-t', 'magrex t', 'tms', 'rtms', 'tbs', 'transcranial', 'depression', 'parkinson'],
    description:
      'Non-invasive transcranial magnetic stimulator (TMS, rTMS, TBS) delivering precise cortical neuromodulation without surgery, anesthesia, or implanted electrodes.',
    specs: {
      'Device Type': 'Transcranial Magnetic Stimulator',
      'Intensity / Freq': 'Up to 7.5 Tesla | 1 to 150 Hz',
      'Stimulation Modes': 'TMS / rTMS / TBS (30 Basic + 30 Custom)',
      'Hardware': '10.1" Touchscreen, 360° Arm, Water Cooling',
    },
    indications: ['Depression', 'Bipolar disorder', 'Dementia', "Parkinson's disease"],
  },
  {
    id: 'vhcpx',
    name: 'VHCPX (VH CPET)',
    pillar: 'Neuro Rehabilitation',
    category: 'All-in-One Cardiopulmonary Exercise Testing',
    keywords: ['vhcpx', 'vhpcx', 'vh cpet', 'cpet', 'btl', 'ecg', 'spirometry', 'cardiopulmonary'],
    description:
      'All-in-one Temporal CPET system integrating 12-lead/EASI 18-lead Bluetooth ECG, breath-by-breath O2/CO2 gas analysis, SpO2, and stress BP on a macOS interface.',
    specs: {
      'Platform / Concept': 'Apple macOS (iMacOS) | Temporal CPET',
      'ECG & Telemetry': '12-lead + EASI 18-lead | Bluetooth',
      'Collector': '3-in-1 (700 g, 2" screen, 6 hr battery)',
      'Sensors': 'NDIR CO2 (0–10%) | Electro-chem O2 (0–100%)',
    },
    indications: ['Cardiology & Respiratory', 'Rehabilitation planning', 'Pediatrics, Geriatrics & Sports CPET'],
  },
  {
    id: 'leva',
    name: 'LEVA Series',
    pillar: 'Sports & Advanced Wellness',
    category: 'Differential Air-Pressure Offloading Treadmill',
    keywords: ['leva', 'leva pro', 'froude', 'anti-gravity', 'offloading', 'treadmill', 'compare leva'],
    description:
      'Differential air-pressure bodyweight-offloading treadmill line (LEVA, LEVA PRO, LEVA FROUDE SERIES) enabling reduced-load walking and running up to 18 km/h.',
    specs: {
      'LEVA': 'Manual Static Offloading | 1–12 km/h | No sensors',
      'LEVA PRO': 'Auto Static | 1 Force Plate, 4 Load Cells | 10 Protocols',
      'LEVA FROUDE': 'Dynamic Load Locking | 2 Plates, 8 Cells | 1–18 km/h',
      'FROUDE Extras': 'Integrated Camera, Motion Diagnostics, 50 Protocols',
    },
    indications: ['Neurological & Orthopaedic rehab', 'Sports return-to-run', 'Gait & GRF/COP biomechanics'],
  },
  {
    id: 'athletix_force',
    name: 'ATHLETIX FORCE (T137)',
    pillar: 'Sports & Advanced Wellness',
    category: 'Portable Wireless Dual Force Plates',
    keywords: ['athletix', 'force plate', 't137', 'jump', 'asymmetry', 'grf'],
    description:
      'Wireless dual aluminum force plates (T137) measuring 20+ jump, balance, strength, and limb-asymmetry metrics with cloud athlete management.',
    specs: {
      'Model / Dimensions': 'T137 | 610 × 360 × 52 mm (10.5 kg × 2)',
      'Range / Accuracy': '0–10 kN | ≤ 0.1%',
      'Sampling / Display': '1000 Hz sampling | 200 Hz display',
      'Wireless / Battery': 'Bluetooth | Up to 10 hrs + Carry Case',
    },
    indications: ['Post-op & lower-limb recovery', 'Return-to-sport clearance', 'Balance & neuromuscular research'],
  },
  {
    id: 'cryopush',
    name: 'CRYOPUSH (Pulse)',
    pillar: 'Sports & Advanced Wellness',
    category: 'Cold & Intermittent Pneumatic Compression',
    keywords: ['cryopush', 'cryo', 'cold', 'compression', 'krp/myy', 'wrap', 'edema'],
    description:
      'Portable ice-water circulation and intermittent pneumatic pulse compression system (KRP/MYY) with 9 preset menus and body-part-specific wraps.',
    specs: {
      'Part Code / Power': 'KRP/MYY | AC 100–240V, 50/60Hz',
      'Therapy / Menus': 'Motorized Ice+Water + Pulse | 9 Presets',
      'Wraps': '11 body-part-specific wrap configurations',
      'Certifications': 'CE, FDA 510(k), ISO 13485:2016, MDSAP',
    },
    indications: ['Pain & swelling reduction', 'Lymphatic drainage & edema', 'Orthopaedic & sports sideline recovery'],
  },
  {
    id: 'mobee_spine',
    name: 'MOBEE SPINE',
    pillar: 'Spinal Rehabilitation',
    category: 'Digital Functional Spine Assessment',
    keywords: ['mobee', 'spine assessment', 'handheld sensor', 'spinal mobility'],
    description:
      'Compact handheld sensor and 3D visualization software for multi-plane spinal mobility assessment, preventive screening, and progress tracking.',
    specs: {
      'Hardware': 'Compact handheld wireless sensor',
      'Analysis': 'Flexion/Extension, Lateral Bending, Regional',
      'Software Outputs': '3D Spine Visual, Custom Reports, Exercise Plans',
    },
    indications: ['Preventive spine screening', 'Orthopaedic & MSK assessment', 'Progress monitoring'],
  },
  {
    id: 'kinetrac_davinci',
    name: 'KINETRAC DAVINCI',
    pillar: 'Spinal Rehabilitation',
    category: 'Spinal Decompression & Lordotic Traction',
    keywords: ['kinetrac', 'davinci', 'decompression', 'traction', 'herniation', 'lordotic', 'twtl', 'lumbar', 'cervical', 'spinal'],
    description:
      'Curve-respecting spinal decompression system (by HANMED Co., Ltd., Korea) delivering TWTL target lordotic traction, 3D spinal-axis twist, psoas release, and cervical restoration.',
    specs: {
      'Lumbar Traction': 'Target Lordosis (TWTL Dynamic Distraction)',
      'Lumbar / Hip Twist': '0° to -20° (Spinal Axis) | Hip 0° to -20°',
      'Cervical Range': '+5° to -15° Flex/Ext | 0° to ±15° Twist',
      'TWTL Evidence (IDP)': 'Lower IDP L1–S1 vs Linear (-227 to -760 mmHg)',
    },
    indications: ['Lumbar & cervical disc herniation', 'Spinal canal stenosis', 'Psoas shortening & C-curve restoration'],
  },
  {
    id: 'icaros_health',
    name: 'ICAROS HEALTH',
    pillar: 'Spinal Rehabilitation',
    category: 'Interactive VR Core & Back Rehab System',
    keywords: ['icaros', 'vr', 'virtual reality', 'core', 'lower back', 'icaros next'],
    description:
      'Interactive VR-assisted physical training system (ICAROS NEXT) targeting core, trunk, lower back, shoulder, and hip joint remobilization.',
    specs: {
      'Software': 'ICAROS NEXT interactive environment',
      'Target Areas': 'Core, back, shoulder, upper body, hip',
      'Regulatory Status': 'Class I medical device (EU MDR 2017/745)',
      'Clinical Focus': 'Balance, coordination, pain & core stability',
    },
    indications: ['Lower-back pain rehabilitation', 'Core & trunk strengthening', 'Balance & coordination'],
  },
];

const ENTRY_PILLAR_FOLLOWUPS = [
  'Explore Neuro Rehabilitation systems',
  'Explore Sports & Wellness systems',
  'Explore Spinal Rehabilitation systems',
];

const PILLAR_FOLLOWUPS = {
  'Neuro Rehabilitation': [
    'Compare REVA and SUPA trainers',
    'Explore Zevya ceiling support systems',
    'Compare RoboWalker and RoboMill gait',
    'Explore pediatric robotic gait exoskeletons',
    'Compare MagRex-P and MagRex-T',
  ],
  'Sports & Advanced Wellness': [
    'Compare LEVA PRO and LEVA FROUDE',
    'Athletix Force T137 specifications',
    'CryoPush Pulse wraps and features',
    'VHCPX cardiopulmonary testing features',
  ],
  'Spinal Rehabilitation': [
    'Kinetrac DAVINCI TWTL traction benefits',
    'MOBEE SPINE 3D assessment features',
    'ICAROS HEALTH core & back rehab',
    'How ReHAX spinal systems work together',
  ],
};

const DISPLAY_NAMES = {
  reva: 'REVA',
  supa: 'SUPA',
  zevya: 'Zevya',
  robowalker: 'RoboWalker',
  robomill: 'RoboMill',
  robomill_kids: 'ROBOMILL KIDS',
  robokid: 'RoboKid',
  mova: 'MOVA',
  stand_ez: 'Stand-EZ',
  ergo: 'Ergo',
  mag_rex_p: 'MagRex-P',
  mag_rex_t: 'MagRex-T',
  vhcpx: 'VHCPX',
  leva: 'LEVA',
  athletix_force: 'Athletix Force',
  cryopush: 'CryoPush',
  mobee_spine: 'MOBEE SPINE',
  kinetrac_davinci: 'Kinetrac DAVINCI',
  icaros_health: 'ICAROS HEALTH',
};

const STOPWORDS = new Set([
  'a', 'an', 'and', 'are', 'about', 'can', 'do', 'does', 'explain', 'explore',
  'for', 'how', 'i', 'in', 'is', 'it', 'its', 'me', 'of', 'on', 'or', 'tell',
  'the', 'to', 'what', 'which', 'who', 'with', 'systems', 'system', 'rehabilitation',
]);

const SUBTOPIC_PATTERNS = [
  ['indications', /\b(?:indications?|who\s+needs|patients?|conditions?|candidates?|use\s+cases?)\b/i],
  ['modes', /\b(?:modes?|protocols?|programs?|passive|active|isokinetic|assisting)\b/i],
  ['safety', /\b(?:safety|protections?|spasm|emergency|overspeed|fall)\b/i],
  ['setup', /\b(?:bedside|supine|icu|setup|power|voltage|battery|weight|dimensions?|track|space)\b/i],
  ['specs', /\b(?:specs?|specifications?|speed|resistance|range|limit|capacity|height|accuracy|sensors?|frequency)\b/i],
  ['models', /\b(?:models?|variants?|difference|compare|versus|vs)\b/i],
  ['biofeedback', /\b(?:games?|symmetry|biofeedback|display|software|report)\b/i],
  ['mechanism', /\b(?:how\s+does|work|features?|benefits?|evidence|idp|twtl|mechanism)\b/i],
];

function coreTokens(text) {
  const words = String(text || '').toLowerCase().match(/[a-z0-9]+/g) || [];
  return new Set(words.filter((w) => !STOPWORDS.has(w) && w.length > 1));
}

function extractSubtopics(text) {
  const tags = new Set();
  for (const [tag, pat] of SUBTOPIC_PATTERNS) {
    if (pat.test(String(text || ''))) tags.add(tag);
  }
  return tags;
}

function detectPillarName(text) {
  const s = String(text || '');
  if (/\bneuro(?:logical)?(?:\s+rehab(?:ilitation)?)?\b/i.test(s)) return 'Neuro Rehabilitation';
  if (/\b(?:sports(?:\s*&\s*(?:advanced\s+)?wellness|\s+rehab(?:ilitation)?)?|advanced\s+wellness)\b/i.test(s)) {
    return 'Sports & Advanced Wellness';
  }
  if (/\bspinal(?:\s+rehab(?:ilitation)?)?\b|\bspine\s+rehab\b/i.test(s)) return 'Spinal Rehabilitation';
  return null;
}

function isRepeatedFollowUp(candidate, askedTexts, scopedAskedTexts = [], ignoreTokens = new Set()) {
  const candNorm = candidate.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  const candToks = new Set([...coreTokens(candidate)].filter((t) => !ignoreTokens.has(t)));
  const candTags = extractSubtopics(candidate);

  for (const prev of askedTexts) {
    const prevNorm = String(prev || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
    if (!prevNorm) continue;
    if (candNorm === prevNorm) return true;
    const prevToks = new Set([...coreTokens(prev)].filter((t) => !ignoreTokens.has(t)));
    if (candToks.size > 0 && prevToks.size > 0) {
      let common = 0;
      for (const t of candToks) {
        if (prevToks.has(t)) common += 1;
      }
      if (common / Math.max(1, Math.min(candToks.size, prevToks.size)) >= 0.8) return true;
    }
  }

  if (candTags.size > 0 && scopedAskedTexts.length > 0) {
    for (const prev of scopedAskedTexts) {
      const prevTags = extractSubtopics(prev);
      for (const tag of candTags) {
        if (prevTags.has(tag)) return true;
      }
    }
  }
  return false;
}

function buildSingleProductFollowUps(prod) {
  const name = DISPLAY_NAMES[prod.id] || prod.name;
  const specBlob = Object.entries(prod.specs || {})
    .map(([k, v]) => `${k} ${v}`)
    .join(' ')
    .toLowerCase();
  const fullBlob = `${specBlob} ${(prod.description || '').toLowerCase()}`;

  const pool = [`Who needs ${name}?`];
  if (/\b(?:mode|protocol|program)\b/.test(fullBlob)) {
    pool.push(`${name} training modes & protocols`);
  }
  if (/\b(?:spasm|safety|protection|fall|overspeed|emergency)\b/.test(fullBlob)) {
    pool.push(`${name} safety & protection features`);
  }
  if (/\b(?:bedside|supine|icu|over-bed)\b/.test(fullBlob)) {
    pool.push(`${name} bedside & ICU positioning`);
  }
  pool.push(`${name} technical specifications`);
  if (/\b(?:power|voltage|battery|weight|dimension|height)\b/.test(specBlob)) {
    pool.push(`${name} power, weight & dimensions`);
  }
  if (/\b(?:game|symmetry|display|feedback|software|report)\b/.test(fullBlob)) {
    pool.push(`${name} biofeedback & symmetry tracking`);
  }
  pool.push(`How does ${name} work?`);
  return pool;
}

export function buildPreviewFollowUps({
  message = '',
  history = [],
  scope = 'overview',
  activeProducts = [],
  activeModels = [],
  activePillar = null,
}) {
  const askedTexts = [
    ...history
      .filter((m) => m && m.role === 'user' && m.content)
      .map((m) => String(m.content).trim()),
  ];
  if (String(message).trim()) askedTexts.push(String(message).trim());

  if (scope === 'off_topic') {
    return [...ENTRY_PILLAR_FOLLOWUPS];
  }

  if (scope === 'overview') {
    const askedPillars = new Set(askedTexts.map(detectPillarName).filter(Boolean));
    const list = ENTRY_PILLAR_FOLLOWUPS.filter((q) => !askedPillars.has(detectPillarName(q)));
    for (const [pill, deep] of Object.entries(PILLAR_FOLLOWUPS)) {
      if (list.length >= 3) break;
      if (!askedPillars.has(pill) && deep[0]) list.push(deep[0]);
    }
    for (const deep of Object.values(PILLAR_FOLLOWUPS)) {
      for (const q of deep) {
        if (list.length >= 3) break;
        if (!list.includes(q) && !isRepeatedFollowUp(q, askedTexts)) list.push(q);
      }
    }
    return list.slice(0, 3);
  }

  const ignoreTokens = new Set();
  for (const p of activeProducts) {
    for (const t of coreTokens(DISPLAY_NAMES[p.id] || p.name)) ignoreTokens.add(t);
  }
  for (const m of activeModels) {
    for (const t of coreTokens(m)) ignoreTokens.add(t);
  }
  if (activePillar) {
    for (const t of coreTokens(activePillar)) ignoreTokens.add(t);
  }

  const scopedAskedTexts = askedTexts.filter((txt) => {
    const lower = txt.toLowerCase();
    if (scope === 'pillar' && activePillar) return detectPillarName(txt) === activePillar;
    return activeProducts.some(
      (p) =>
        lower.includes((DISPLAY_NAMES[p.id] || p.name).toLowerCase()) ||
        (p.keywords || []).some((kw) => lower.includes(kw))
    );
  });

  let pool = [];
  if (scope === 'single_product' && activeProducts.length >= 1) {
    pool = buildSingleProductFollowUps(activeProducts[0]);
  } else if (scope === 'comparison') {
    if (activeModels.length >= 2) {
      const m1 = activeModels[0];
      const m2 = activeModels[1];
      pool = [
        `${m1} vs ${m2} sensor differences`,
        `${m1} vs ${m2} speed & protocols`,
        `Clinical fit: ${m1} vs ${m2}`,
        `When to choose ${m1} vs ${m2}?`,
      ];
    } else if (activeProducts.length >= 2) {
      const n1 = DISPLAY_NAMES[activeProducts[0].id] || activeProducts[0].name;
      const n2 = DISPLAY_NAMES[activeProducts[1].id] || activeProducts[1].name;
      pool = [
        `${n1} vs ${n2} clinical use cases`,
        `${n1} vs ${n2} key tech specs`,
        `Patient positioning: ${n1} vs ${n2}`,
        `${n1} vs ${n2} safety & therapy modes`,
      ];
    }
  } else if (scope === 'pillar' && activePillar) {
    pool = [...(PILLAR_FOLLOWUPS[activePillar] || ENTRY_PILLAR_FOLLOWUPS)];
  } else {
    pool = [...ENTRY_PILLAR_FOLLOWUPS];
  }

  const chosen = [];
  const chosenTags = new Set();
  for (const q of pool) {
    if (chosen.length >= 3) break;
    if (isRepeatedFollowUp(q, askedTexts, scopedAskedTexts, ignoreTokens)) continue;
    const tags = extractSubtopics(q);
    if (scope === 'single_product' && tags.size > 0 && [...tags].every((t) => chosenTags.has(t))) {
      continue;
    }
    chosen.push(q);
    for (const t of tags) chosenTags.add(t);
  }

  for (const q of pool) {
    if (chosen.length >= 3) break;
    if (!chosen.includes(q) && q.toLowerCase() !== String(message).trim().toLowerCase()) {
      chosen.push(q);
    }
  }
  return chosen.slice(0, 3);
}
