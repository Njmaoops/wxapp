import json
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import HTTPException

from .config import settings


def _read_json(url: str, request: Request | None = None):
    try:
        target = request or url
        with urlopen(target, timeout=8) as response:
            return json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError("调用微信服务失败") from exc


def exchange_code_for_session(code: str):
    app_id = (settings.WECHAT_APP_ID or "").strip()
    app_secret = (settings.WECHAT_APP_SECRET or "").strip()
    if not app_id or not app_secret:
        raise HTTPException(status_code=500, detail="未配置微信小程序 AppID/AppSecret")

    params = urlencode({
        "appid": app_id,
        "secret": app_secret,
        "js_code": code,
        "grant_type": "authorization_code",
    })

    try:
        payload = _read_json(f"https://api.weixin.qq.com/sns/jscode2session?{params}")
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail="调用微信登录服务失败") from exc

    if payload.get("errcode"):
        raise HTTPException(
            status_code=400,
            detail=f"微信登录失败: {payload.get('errcode')} {payload.get('errmsg', '')}".strip(),
        )

    if not payload.get("openid"):
        raise HTTPException(status_code=400, detail="微信登录失败：未获取到 openid")

    return payload


def is_order_notification_configured():
    required = (
        settings.WECHAT_APP_ID,
        settings.WECHAT_APP_SECRET,
        settings.WECHAT_ORDER_TEMPLATE_ID,
        settings.WECHAT_ORDER_NO_FIELD,
        settings.WECHAT_ORDER_USER_FIELD,
        settings.WECHAT_ORDER_TIME_FIELD,
    )
    return all((value or "").strip() for value in required)


def is_order_confirmation_notification_configured():
    required = (
        settings.WECHAT_APP_ID,
        settings.WECHAT_APP_SECRET,
        settings.WECHAT_CONFIRM_TEMPLATE_ID,
        settings.WECHAT_CONFIRM_ORDER_NO_FIELD,
        settings.WECHAT_CONFIRM_STATUS_FIELD,
        settings.WECHAT_CONFIRM_TIME_FIELD,
    )
    return all((value or "").strip() for value in required)


def get_access_token():
    params = urlencode({
        "grant_type": "client_credential",
        "appid": settings.WECHAT_APP_ID,
        "secret": settings.WECHAT_APP_SECRET,
    })
    payload = _read_json(f"https://api.weixin.qq.com/cgi-bin/token?{params}")
    if payload.get("errcode") or not payload.get("access_token"):
        raise RuntimeError(
            f"获取微信 access_token 失败: {payload.get('errcode')} {payload.get('errmsg', '')}".strip()
        )
    return payload["access_token"]


def send_order_notification(openid: str, order, user, ingredient_shortages=None):
    if not is_order_notification_configured():
        raise RuntimeError("订阅消息模板未配置")

    access_token = get_access_token()
    contact_name = (user.nickname or "").strip()
    if (
        not contact_name
        or contact_name.startswith("微信用户 #")
        or contact_name.startswith("微信用户#")
    ):
        contact_name = "微信用户"

    data = {
        settings.WECHAT_ORDER_NO_FIELD: {"value": order.order_no},
        settings.WECHAT_ORDER_USER_FIELD: {"value": contact_name},
        settings.WECHAT_ORDER_TIME_FIELD: {
            "value": (order.created_at or datetime.now()).strftime("%Y-%m-%d %H:%M")
        },
    }
    if (settings.WECHAT_ORDER_AMOUNT_FIELD or "").strip():
        data[settings.WECHAT_ORDER_AMOUNT_FIELD] = {"value": f"{order.total_amount:.2f}元"}
    if (settings.WECHAT_ORDER_INGREDIENT_FIELD or "").strip():
        has_shortages = bool(ingredient_shortages)
        data[settings.WECHAT_ORDER_INGREDIENT_FIELD] = {
            "value": "有待采购食材" if has_shortages else "食材充足"
        }

    payload = {
        "touser": openid,
        "template_id": settings.WECHAT_ORDER_TEMPLATE_ID,
        "page": f"pages/admin/orders/detail/index?orderNo={order.order_no}",
        "miniprogram_state": settings.WECHAT_MINIPROGRAM_STATE,
        "lang": "zh_CN",
        "data": data,
    }
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(
        f"https://api.weixin.qq.com/cgi-bin/message/subscribe/send?access_token={access_token}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    result = _read_json(request.full_url, request=request)
    if result.get("errcode") != 0:
        raise RuntimeError(
            f"发送微信订阅消息失败: {result.get('errcode')} {result.get('errmsg', '')}".strip()
        )

    return result


def send_order_confirmation_notification(openid: str, order):
    if not is_order_confirmation_notification_configured():
        raise RuntimeError("订单确认通知模板未配置")

    access_token = get_access_token()
    confirmed_at = order.merchant_confirmed_at or datetime.now()
    data = {
        settings.WECHAT_CONFIRM_ORDER_NO_FIELD: {"value": order.order_no},
        settings.WECHAT_CONFIRM_STATUS_FIELD: {"value": "已确认需求"},
        settings.WECHAT_CONFIRM_TIME_FIELD: {
            "value": confirmed_at.strftime("%Y-%m-%d %H:%M")
        },
    }

    payload = {
        "touser": openid,
        "template_id": settings.WECHAT_CONFIRM_TEMPLATE_ID,
        "page": f"pages/orders/detail/index?orderNo={order.order_no}",
        "miniprogram_state": settings.WECHAT_MINIPROGRAM_STATE,
        "lang": "zh_CN",
        "data": data,
    }
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(
        f"https://api.weixin.qq.com/cgi-bin/message/subscribe/send?access_token={access_token}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    result = _read_json(request.full_url, request=request)
    if result.get("errcode") != 0:
        raise RuntimeError(
            f"发送订单确认通知失败: {result.get('errcode')} {result.get('errmsg', '')}".strip()
        )

    return result
