# 私房菜小程序 - 后端接口对接文档

本文档基于前端当前的功能需求，整理出了需要后端配合实现的 API 接口。在开始开发后端代码前，可以先核对并完善本接口规范。

---

## 基础说明
- **Base URL**: `https://api.your-domain.com/v1` (生产环境)
- **Base URL**: `http://localhost:8000/v1` (开发环境)
- **数据格式**: 请求与响应均采用 `application/json`
- **接口鉴权**: 请求头需携带 `Authorization: Bearer <Token>`（部分公开接口如获取菜单除外）

---

## 1. 首页与菜单模块

### 1.1 获取店铺基础信息
- **接口路径**: `/store/info`
- **请求方式**: `GET`
- **接口描述**: 用于获取首页展示的店铺名称、营业状态等基础信息。
- **请求参数**: 无
- **返回示例**:
```json
{
  "code": 200,
  "msg": "success",
  "data": {
    "storeId": 1,
    "storeName": "小鸡毛大厨的私房菜",
    "isOpen": true,
    "notice": "欢迎光临！"
  }
}
```

### 1.2 获取分类与菜单列表
- **接口路径**: `/menu/list`
- **请求方式**: `GET`
- **接口描述**: 核心数据接口，一次性返回前端所需的左侧分类数据及右侧对应的所有菜品列表（包含菜品的规格和属性组，可直接替换掉前端的 `data.js`）。
- **请求参数**: 无
- **返回示例**:
```json
{
  "code": 200,
  "data": {
    "categories": [
      { "id": "pork_stir_fry", "name": "🐷猪肉小炒" },
      { "id": "pork_main", "name": "🍖猪肉硬菜" },
      { "id": "chicken", "name": "🐔鸡肉料理" },
      { "id": "beef_lamb", "name": "🐮牛羊肉类" },
      { "id": "seafood", "name": "🦐海鲜水产" },
      { "id": "egg_tofu", "name": "🥚蛋类豆制品" },
      { "id": "leafy_veggie", "name": "🥬绿叶时蔬" },
      { "id": "root_veggie", "name": "🥔根茎杂蔬" }
    ],
    "products": [
      {
        "id": 1,
        "categoryId": "pork_stir_fry",
        "name": "青椒肉丝",
        "description": "外焦里嫩，香辣下饭。",
        "image": "https://cdn.your-domain.com/images/menu/meat.jpg",
        "monthlySales": "500+",
        "specs": [
          { "name": "常规", "price": 38 }
        ],
        "propertyGroups": [
          {
            "name": "辣度",
            "options": [
              { "name": "微辣", "price": 0 },
              { "name": "中辣", "price": 0 },
              { "name": "特辣", "price": 0 }
            ]
          }
        ]
      }
    ]
  }
}
```

### 1.3 搜索商品
- **接口路径**: `/product/search`
- **请求方式**: `GET`
- **接口描述**: 用户点击搜索按钮或在搜索框输入时，根据关键词模糊查询菜品。
- **请求参数**:
  - `keyword` (String, 必填): 搜索关键词
- **返回示例**: 结构同 `1.2` 接口中的 `products` 数组。

---

## 2. 菜单后台管理模块

以下接口需要登录。任意已登录用户都可以管理菜品和上传图片。

### 2.1 上传菜单图片
- **接口路径**: `/admin/menu/images`
- **请求方式**: `POST`
- **Content-Type**: `multipart/form-data`
- **接口描述**: 上传一张菜单图片；如果带 `productId`，会直接把该图片绑定到对应菜品。
- **请求参数**:
  - `file` (File, 必填): 图片文件，支持 jpg、jpeg、png、webp、gif，大小不超过 2MB
  - `productId` (Int, 选填): 要替换图片的菜品 ID
- **返回示例**:
```json
{
  "code": 200,
  "msg": "success",
  "data": {
    "image": "/images/menu/uploads/xxxx.png",
    "product": null
  }
}
```

### 2.2 新增或更新分类
- **接口路径**: `/admin/menu/categories`
- **请求方式**: `POST`
- **请求参数 (Body)**:
```json
{
  "id": "new_category",
  "name": "🍱新菜系",
  "sortOrder": 3
}
```

### 2.3 新增菜品并可同时上传图片
- **接口路径**: `/admin/menu/products`
- **请求方式**: `POST`
- **Content-Type**: `multipart/form-data`
- **接口描述**: 新增菜品；可以指定已有分类，也可以传 `categoryName` 自动创建分类。未上传图片时会按分类使用原有默认图片作为占位符。
- **请求参数**:
  - `name` (String, 必填): 菜品名称
  - `categoryId` (String, 必填): 分类 ID
  - `categoryName` (String, 选填): 分类不存在时使用的分类名
  - `price` (Number, 选填): 默认规格价格，默认 0
  - `description` (String, 选填): 菜品描述
  - `monthlySales` (String, 选填): 月售文案
  - `image` (String, 选填): 已有图片路径
  - `file` (File, 选填): 新上传图片，大小不超过 2MB

### 2.4 冰箱看板食材
以下接口需要登录，单位仅支持 `个`、`份`。

- `GET /admin/fridge/items`: 获取冰箱食材列表
- `POST /admin/fridge/items`: 新增食材；同名同单位已存在时更新数量和备注
- `PUT /admin/fridge/items/{itemId}`: 更新食材
- `DELETE /admin/fridge/items/{itemId}`: 删除食材
- `GET /admin/fridge/recommended-products?ingredientName=青椒`: 根据看板食材反向推荐菜品，返回 `canCook` 和 `almostCook`

请求示例：
```json
{
  "name": "青椒",
  "unit": "个",
  "quantity": 3,
  "remark": "冷藏"
}
```

### 2.5 菜品配方
以下接口需要登录。配方保存后才会参与下单后的待购买食材计算。

- `GET /admin/menu/products/{productId}/ingredients`: 获取菜品配方
- `PUT /admin/menu/products/{productId}/ingredients`: 保存菜品配方

配方保存请求示例：
```json
{
  "ingredients": [
    { "name": "青椒", "unit": "个", "quantity": 2 },
    { "name": "猪肉丝", "unit": "份", "quantity": 1 }
  ]
}
```

---

## 3. 订单与结算模块

### 3.1 提交订单 (下单)
- **接口路径**: `/order/submit`
- **请求方式**: `POST`
- **接口描述**: 对应前端购物袋内的“下单”按钮，将购物车数据提交给后端生成正式订单。
- **请求参数 (Body)**:
```json
{
  "totalAmount": 133.00,
  "remark": "不要香菜，多加点辣",
  "items": [
    {
      "productId": 1,
      "productName": "青椒肉丝",
      "specName": "常规",
      "properties": ["中辣"],
      "price": 38.00,
      "quantity": 1
    },
    {
      "productId": 4,
      "productName": "土鸡汤",
      "specName": "大份",
      "properties": [],
      "price": 88.00,
      "quantity": 1
    }
  ]
}
```
- **返回示例**:
```json
{
  "code": 200,
  "msg": "下单成功",
  "data": {
    "orderId": "ORD202604250001",
    "status": "pending_payment",
    "payParams": {
      "timeStamp": "...",
      "nonceStr": "...",
      "package": "prepay_id=...",
      "signType": "RSA",
      "paySign": "..."
    }
  }
}
```

### 3.2 获取订单列表
- **接口路径**: `/order/list`
- **请求方式**: `GET`
- **接口描述**: 获取当前用户的历史订单列表（待付款、已完成等）。
- **请求参数**:
  - `status` (String, 选填): 订单状态筛选，不传则查所有
  - `page` (Int): 页码，默认 1
  - `size` (Int): 每页数量，默认 10
- **返回补充**: 订单详情会包含 `ingredientShortages`，用于展示待购买食材；下单不会自动扣减冰箱库存。

### 3.3 订单确认提醒
用户下单后可授权一次“订单确认通知”，管理员确认需求后会尝试发送；未授权或模板未配置时，不影响订单确认状态。

- `GET /order/confirmation-notifications/config`: 获取用户确认提醒模板配置
- `POST /order/confirmation-notifications/subscriptions`: 用户授权后绑定到订单
- `POST /admin/orders/{orderNo}/confirm`: 管理员确认已看到需求

授权绑定请求示例：
```json
{
  "orderNo": "ORD202604250001",
  "accepted": true
}
```

---

## 4. 用户模块（微信登录）

### 4.1 微信快捷登录
- **接口路径**: `/user/wx-login`
- **请求方式**: `POST`
- **接口描述**: 前端通过 `wx.login()` 获取 code，后端换取 openid 并返回业务 Token。
- **请求参数**:
```json
{
  "code": "微信登录临时凭证"
}
```
- **返回示例**:
```json
{
  "code": 200,
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIsInR5...",
    "userInfo": {
      "userId": 10001,
      "openid": "微信 openid",
      "nickname": "微信用户#1",
      "avatar": "/images/avatars/uploads/xxxx.png",
      "isAdmin": true
    }
  }
}
```

首次登录时，后端会按 `微信用户#用户ID` 生成默认昵称。昵称存储在 `users.nickname` 字段中。

### 4.2 修改昵称
- **接口路径**: `/user/nickname`
- **请求方式**: `PUT`
- **接口鉴权**: 需要登录
- **请求参数**:
```json
{
  "nickname": "小毛大厨"
}
```
- **接口描述**: 更新当前用户昵称并持久化保存，后续登录继续返回新昵称。

### 4.3 上传头像
- **接口路径**: `/user/avatar`
- **请求方式**: `POST`
- **Content-Type**: `multipart/form-data`
- **接口鉴权**: 需要登录
- **请求参数**:
  - `file` (File, 必填): 图片文件，支持 jpg、jpeg、png、webp、gif，大小不超过 2MB
- **接口描述**: 上传当前用户头像并持久化保存，后续登录会在 `userInfo.avatar` 返回图片路径。
