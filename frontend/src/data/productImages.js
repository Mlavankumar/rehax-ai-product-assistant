// Maps every ReHAX product name, ID, and alias to its canonical key and extracted image asset

const PRODUCT_CANONICAL_MAP = {
  reva: 'reva',
  'reva arm and leg rehabilitation trainer': 'reva',

  supa: 'supa',
  'supa bedside/supine rehabilitation trainer': 'supa',
  'supine cycle rehabilitation trainer': 'supa',

  zevya: 'zevya',
  zeyva: 'zevya',
  'zevya-1': 'zevya',
  'zevya-2': 'zevya',
  'zevya-3': 'zevya',
  'zevya-4': 'zevya',
  'zevya-c': 'zevya',
  'rehax ceiling rehabilitation system': 'zevya',

  robowalker: 'robowalker',
  robowalk: 'robowalker',
  'wal-d1': 'robowalker',
  'wal-d2': 'robowalker',

  robomill: 'robomill',
  'robomill bzrh02': 'robomill',
  bzrh02: 'robomill',

  robomill_kids: 'robomill_kids',
  'robomill kids': 'robomill_kids',
  'robomill pediatric': 'robomill_kids',

  robokid: 'robokid',
  'robokid (ks-ydkf1)': 'robokid',
  'ks-ydkf1': 'robokid',
  'ks-ydkf1 pediatric lower limb exoskeleton': 'robokid',

  mova: 'mova',
  'trainer mova': 'mova',
  'interactive mova pro': 'mova',

  stand_ez: 'stand_ez',
  'stand-ez': 'stand_ez',
  'stand ez': 'stand_ez',

  ergo: 'ergo',
  'ergo series': 'ergo',
  'ergo ot table': 'ergo',
  'ergo lift': 'ergo',
  'ergo vision': 'ergo',

  mag_rex_p: 'mag_rex_p',
  'mag rex-p': 'mag_rex_p',
  'magrex-p': 'mag_rex_p',
  'magrex pms': 'mag_rex_p',

  mag_rex_t: 'mag_rex_t',
  'mag rex-t': 'mag_rex_t',
  'magrex-t': 'mag_rex_t',
  'magrex tms': 'mag_rex_t',

  vhcpx: 'vhcpx',
  vhpcx: 'vhcpx',
  'vh cpet': 'vhcpx',
  'vhcpx (vh cpet)': 'vhcpx',

  leva: 'leva',
  'leva series': 'leva',
  'leva pro': 'leva',
  'leva froude series': 'leva',

  athletix_force: 'athletix_force',
  'athletix force': 'athletix_force',
  'athletix force (t137)': 'athletix_force',
  'portable force plates': 'athletix_force',
  t137: 'athletix_force',

  cryopush: 'cryopush',
  'cryopush (pulse)': 'cryopush',
  'cryopush pulse': 'cryopush',
  'krp/myy': 'cryopush',

  mobee_spine: 'mobee_spine',
  'mobee spine': 'mobee_spine',

  kinetrac_davinci: 'kinetrac_davinci',
  'kinetrac davinci': 'kinetrac_davinci',
  davinci: 'kinetrac_davinci',

  icaros_health: 'icaros_health',
  'icaros health': 'icaros_health',
};

const CANONICAL_IMAGE_PATHS = {
  reva: '/products/reva.jpg',
  supa: '/products/supa.jpg',
  zevya: '/products/zevya.jpg',
  robowalker: '/products/robowalker.jpg',
  robomill: '/products/robomill.jpg',
  robomill_kids: '/products/robomill-kids.jpg',
  robokid: '/products/robokid.jpg',
  mova: '/products/mova.jpg',
  stand_ez: '/products/stand-ez.jpg',
  ergo: '/products/ergo.jpg',
  mag_rex_p: '/products/mag-rex-p.jpg',
  mag_rex_t: '/products/mag-rex-t.jpg',
  vhcpx: '/products/vhcpx.jpg',
  leva: '/products/leva.jpg',
  athletix_force: '/products/athletix-force.jpg',
  cryopush: '/products/cryopush.jpg',
  mobee_spine: '/products/mobee-spine.jpg',
  kinetrac_davinci: '/products/kinetrac-davinci.jpg',
  icaros_health: '/products/icaros-health.jpg',
};

export function getCanonicalProductKey(nameOrId) {
  if (!nameOrId) return '';
  const key = String(nameOrId).trim().toLowerCase();
  if (PRODUCT_CANONICAL_MAP[key]) return PRODUCT_CANONICAL_MAP[key];

  // Check longer aliases first so 'robomill kids' matches before 'robomill'
  const sortedAliases = Object.keys(PRODUCT_CANONICAL_MAP).sort((a, b) => b.length - a.length);
  for (const alias of sortedAliases) {
    if (key.includes(alias) || alias.includes(key)) {
      return PRODUCT_CANONICAL_MAP[alias];
    }
  }
  return key;
}

export function getProductImage(nameOrId) {
  const canonical = getCanonicalProductKey(nameOrId);
  return CANONICAL_IMAGE_PATHS[canonical] || null;
}
