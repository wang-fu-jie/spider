import requests

# 本地代理池接口
PROXY_API = "http://localhost:5555/random"

# 可替换成任意目标网站
TARGET_URL = "https://baidu.com"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}


def get_random_proxy():
    """从代理池获取随机代理"""
    response = requests.get(PROXY_API, timeout=5)
    response.raise_for_status()
    return response.text.strip()


def get_local_ip():
    """获取本机公网IP（不走代理）"""
    response = requests.get("https://httpbin.org/ip", timeout=10)
    response.raise_for_status()
    return response.json().get("origin", "")


def detect_proxy_level(proxy):
    """
    使用 httpbin 判断代理匿名级别：
    - 高匿代理
    - 普通匿名代理
    - 透明代理
    """
    proxies = {
        "http": f"http://{proxy}",
        "https": f"http://{proxy}"
    }

    response = requests.get(
        "https://httpbin.org/get",
        headers=HEADERS,
        proxies=proxies,
        timeout=10
    )
    response.raise_for_status()

    data = response.json()
    proxy_ip = data.get("origin", "")
    request_headers = data.get("headers", {})

    local_ip = get_local_ip()

    proxy_headers = [
        "X-Forwarded-For",
        "Via",
        "Forwarded",
        "Proxy-Connection"
    ]

    found_headers = [h for h in proxy_headers if h in request_headers]

    if local_ip in proxy_ip:
        level = "透明代理（Transparent Proxy）"
    elif found_headers:
        level = "匿名代理（Anonymous Proxy）"
    else:
        level = "高匿代理（Elite Proxy）"

    return {
        "local_ip": local_ip,
        "proxy_ip": proxy_ip,
        "proxy_headers": found_headers,
        "level": level
    }


def visit_target_site(proxy):
    """通过代理访问目标网站"""
    proxies = {
        "http": f"http://{proxy}",
        "https": f"http://{proxy}"
    }

    response = requests.get(
        TARGET_URL,
        headers=HEADERS,
        proxies=proxies,
        timeout=15
    )

    return response


def main():
    try:
        # 获取代理
        proxy = get_random_proxy()
        print(f"随机代理: {proxy}")

        # 检测匿名级别
        result = detect_proxy_level(proxy)

        print("\n=== 代理检测结果 ===")
        print("本机IP:", result["local_ip"])
        print("代理出口IP:", result["proxy_ip"])
        print("代理级别:", result["level"])
        print("暴露头信息:", result["proxy_headers"] or "无")

        # 实际访问目标网站
        print(f"\n=== 访问目标网站: {TARGET_URL} ===")
        response = visit_target_site(proxy)

        print("HTTP状态码:", response.status_code)

    except requests.exceptions.ProxyError:
        print("代理不可用")

    except requests.exceptions.ConnectTimeout:
        print("连接超时")

    except requests.exceptions.RequestException as e:
        print("请求失败:", e)


if __name__ == "__main__":
    for i in range(100):
        main()