function getAssetBaseUrl() {
  if (typeof wx === 'undefined' || typeof wx.getAccountInfoSync !== 'function' || typeof wx.getSystemInfoSync !== 'function') {
    return 'https://njmaoops.online';
  }

  const envInfo = wx.getAccountInfoSync();
  const isPC = wx.getSystemInfoSync().platform === 'devtools';

  if (envInfo && envInfo.miniProgram) {
    const envVersion = envInfo.miniProgram.envVersion;
    if (envVersion === 'release' || envVersion === 'trial') {
      return 'https://njmaoops.online';
    }
  }

  // 默认 develop (真机调试走线上，PC开发者工具走本地)
  return isPC ? 'http://localhost:8000' : 'https://njmaoops.online';
}

function toAssetUrl(assetPath = '') {
  if (!assetPath || /^https?:\/\//i.test(assetPath)) {
    return assetPath;
  }

  const normalizedPath = assetPath.startsWith('/') ? assetPath : `/${assetPath}`;
  return `${getAssetBaseUrl()}${normalizedPath}`;
}

const CATEGORIES = [
  {
    id: 'pork_stir_fry',
    name: '🐷猪肉小炒'
  },
  {
    id: 'pork_main',
    name: '🍖猪肉硬菜'
  },
  {
    id: 'chicken',
    name: '🐔鸡肉料理'
  },
  {
    id: 'beef_lamb',
    name: '🐮牛羊肉类'
  },
  {
    id: 'seafood',
    name: '🦐海鲜水产'
  },
  {
    id: 'egg_tofu',
    name: '🥚蛋类豆制品'
  },
  {
    id: 'leafy_veggie',
    name: '🥬绿叶时蔬'
  },
  {
    id: 'root_veggie',
    name: '🥔根茎杂蔬'
  }
];

// 菜品 ID 必须保持稳定，不能根据数组位置重新生成。
const DISH_DEFINITIONS = [
  [1, '青椒肉丝', 'pork_stir_fry'],
  [2, '辣椒炒肉', 'pork_stir_fry'],
  [3, '洋葱炒肉', 'pork_stir_fry'],
  [4, '土豆片炒肉', 'pork_stir_fry'],
  [5, '宫保鸡丁', 'chicken'],
  [6, '鱼香肉丝', 'pork_stir_fry'],
  [7, '豆腐牛肉', 'beef_lamb'],
  [8, '水煮肉片', 'pork_stir_fry'],
  [9, '辣子鸡', 'chicken'],
  [10, '红烧肉', 'pork_main'],
  [11, '咖喱鸡', 'chicken'],
  [12, '香菜牛肉', 'beef_lamb'],
  [13, '菠萝牛肉', 'beef_lamb'],
  [14, '蒜苔炒腊肠', 'pork_stir_fry'],
  [15, '话梅排骨', 'pork_main'],
  [16, '糖醋排骨', 'pork_main'],
  [17, '孜然排骨', 'pork_main'],
  [18, '香辣虾', 'seafood'],
  [19, '香辣蟹', 'seafood'],
  [20, '木须肉', 'pork_stir_fry'],
  [21, '椒麻手撕鸡', 'chicken'],
  [22, '蒜蓉粉丝虾', 'seafood'],
  [23, '京酱肉丝', 'pork_stir_fry'],
  [24, '糖醋里脊', 'pork_stir_fry'],
  [25, '毛血旺', 'pork_main'],
  [26, '猪肉炖粉条', 'pork_main'],
  [27, '爆炒鱿鱼花', 'seafood'],
  [28, '排骨年糕', 'pork_main'],
  [29, '菠萝咕咾肉', 'pork_main'],
  [30, '口水鸡', 'chicken'],
  [31, '柠檬手撕鸡', 'chicken'],
  [32, '番茄牛肉滑蛋', 'beef_lamb'],
  [33, '什锦炒虾仁', 'seafood'],
  [34, '番茄炖牛腩', 'beef_lamb'],
  [35, '溜肉段', 'pork_main'],
  [36, '锅包肉', 'pork_main'],
  [37, '油焖大虾', 'seafood'],
  [38, '葱爆羊肉', 'beef_lamb'],
  [39, '梅菜扣肉', 'pork_main'],
  [40, '青椒土豆丝', 'root_veggie'],
  [41, '青椒土豆片', 'root_veggie'],
  [42, '干锅花菜', 'leafy_veggie'],
  [43, '蒜蓉西兰花', 'leafy_veggie'],
  [44, '肉末茄子', 'pork_stir_fry'],
  [45, '芹菜炒豆干', 'egg_tofu'],
  [46, '番茄炒蛋', 'egg_tofu'],
  [47, '黄瓜炒鸡蛋', 'egg_tofu'],
  [48, '韭菜炒鸡蛋', 'egg_tofu'],
  [49, '蒜蓉空心菜', 'leafy_veggie'],
  [50, '蚝油生菜', 'leafy_veggie'],
  [51, '蒜蓉油麦菜', 'leafy_veggie'],
  [52, '日本豆腐', 'egg_tofu'],
  [53, '莴笋炒鸡蛋', 'egg_tofu'],
  [54, '红烧腐竹', 'egg_tofu'],
  [55, '白菜油豆腐', 'egg_tofu'],
  [56, '红烧冬瓜', 'root_veggie'],
  [57, '酸辣卷心菜', 'leafy_veggie'],
  [58, '泡椒藕片', 'root_veggie'],
  [59, '糖醋藕丁', 'root_veggie'],
  [60, '泡菜水晶粉', 'root_veggie'],
  [61, '地三鲜', 'root_veggie'],
  [62, '清炒荷兰豆', 'leafy_veggie'],
  [63, '麻婆豆腐', 'egg_tofu'],
  [64, '大力水手菠菜', 'leafy_veggie'],
  [65, '清炒豆芽', 'leafy_veggie']
];

const MENU_PLACEHOLDER_IMAGE = '/images/menu/dog-placeholder.png';

function buildMenuItem([id, name, categoryId]) {
  return {
    id,
    name,
    description: '',
    image: MENU_PLACEHOLDER_IMAGE,
    tags: [],
    monthlySales: '',
    categoryId,
    specs: [
      { name: '常规', price: 0 }
    ]
  };
}

const RAW_MENU_ITEMS = DISH_DEFINITIONS.map(buildMenuItem);

const MENU_ITEMS = RAW_MENU_ITEMS.map(item => ({
  ...item,
  image: toAssetUrl(item.image)
}));

function getMenuItemById(id) {
  return MENU_ITEMS.find(item => item.id === id);
}

function getMenuItemsByCategory(categoryId) {
  return MENU_ITEMS.filter(item => item.categoryId === categoryId);
}

function getCategories() {
  return CATEGORIES;
}

module.exports = {
  CATEGORIES,
  MENU_ITEMS,
  getMenuItemById,
  getMenuItemsByCategory,
  getCategories
};
