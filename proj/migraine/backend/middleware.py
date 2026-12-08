"""API 限流与访问审计中间件。

页面保持公开访问，仅对 /api/ 数据接口按客户端 IP 限流，
阻断脚本化的批量爬取/枚举，并记录访问日志供事后追溯。

计数使用 Django 默认缓存（LocMemCache，进程内）。
若日后改为多进程部署（如 gunicorn -w 4），各进程计数独立、
实际阈值会放宽数倍，届时需在 settings 中改用共享缓存后端
（如数据库缓存 django.core.cache.backends.db.DatabaseCache）。
"""

import logging
import time

from django.core.cache import cache
from django.http import JsonResponse

logger = logging.getLogger('api_access')

# 限流阈值（按客户端 IP），可按实际使用情况调整
API_RATE_LIMIT_PER_MINUTE = 100   # 每分钟上限：防突发高频抓取
API_RATE_LIMIT_PER_DAY = 3000     # 每日上限：防批量拖库


def get_client_ip(request):
    """获取真实客户端 IP。

    请求经 Apache 反向代理转发，REMOTE_ADDR 恒为 127.0.0.1；
    真实 IP 由 Apache 追加到 X-Forwarded-For 末尾，故取最后一段。
    （前置的值客户端可自行伪造，不可信）
    """
    xff = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if xff:
        return xff.split(',')[-1].strip()
    return request.META.get('REMOTE_ADDR', 'unknown')


class ApiRateLimitMiddleware:
    """对 /api/ 接口限流并记录访问日志。"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith('/api/'):
            return self.get_response(request)

        ip = get_client_ip(request)
        now = time.time()

        minute_count = self._bump('rl:min:%s:%d' % (ip, int(now // 60)), 60)
        day_count = self._bump('rl:day:%s:%s' % (ip, time.strftime('%Y%m%d')), 86400)

        if minute_count > API_RATE_LIMIT_PER_MINUTE:
            return self._deny(request, ip, '请求过于频繁，请稍后再试')
        if day_count > API_RATE_LIMIT_PER_DAY:
            return self._deny(request, ip, '今日访问量已达上限，请明日再试')

        start = time.time()
        response = self.get_response(request)
        logger.info('%s %s %s -> %s %.3fs',
                    ip, request.method, request.get_full_path(),
                    response.status_code, time.time() - start)
        return response

    @staticmethod
    def _bump(key, timeout):
        """计数 +1 并返回当前值。"""
        if cache.add(key, 1, timeout):
            return 1
        try:
            return cache.incr(key)
        except ValueError:  # 键在 add 与 incr 之间过期
            cache.set(key, 1, timeout)
            return 1

    @staticmethod
    def _deny(request, ip, msg):
        logger.warning('RATE LIMIT %s %s %s', ip, request.method, request.get_full_path())
        response = JsonResponse({'respMsg': msg, 'respCode': '429001'}, status=429)
        response['Retry-After'] = '60'
        return response
