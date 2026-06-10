import random
import requests
from core.config import Config


def get_proxy_url():
    """Return a single proxy URL to use for requests.

    Supports explicit HTTP/HTTPS proxy settings as well as a comma-separated
    proxy list in PROXY_LIST.
    """
    if Config.PROXY_LIST:
        proxies = [p.strip() for p in Config.PROXY_LIST.split(',') if p.strip()]
        if proxies:
            if Config.PROXY_CHAIN and len(proxies) > 1:
                # For proxy chaining, use PySocks or similar
                # For now, rotate through proxies
                return random.choice(proxies)
            return random.choice(proxies)

    if Config.HTTP_PROXY or Config.HTTPS_PROXY:
        return Config.HTTP_PROXY or Config.HTTPS_PROXY

    if Config.ALL_PROXY:
        return Config.ALL_PROXY

    if Config.SOCKS_PROXY:
        return Config.SOCKS_PROXY

    return None


def get_proxy_chain():
    """Get list of proxies for chaining."""
    if Config.PROXY_LIST:
        return [p.strip() for p in Config.PROXY_LIST.split(',') if p.strip()]
    
    proxies = []
    if Config.HTTP_PROXY:
        proxies.append(Config.HTTP_PROXY)
    if Config.HTTPS_PROXY:
        proxies.append(Config.HTTPS_PROXY)
    if Config.ALL_PROXY:
        proxies.append(Config.ALL_PROXY)
    
    return proxies if proxies else []


def get_proxies():
    """Get proxies dict for requests session."""
    if Config.PROXY_CHAIN:
        # Try to use PySocks for chaining (requires pip install pysocks)
        try:
            import socks
            proxies = get_proxy_chain()
            if len(proxies) > 1:
                # Chain through first proxy, rest as fallback
                return {
                    'http': f'socks5://{proxies[0]}',
                    'https': f'socks5://{proxies[0]}',
                }
        except ImportError:
            pass
    
    proxy_url = get_proxy_url()
    if not proxy_url:
        return {}
    return {
        'http': proxy_url,
        'https': proxy_url,
    }


def make_session():
    session = requests.Session()
    session.headers.update({
        'User-Agent': Config.USER_AGENT,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    })
    session.verify = Config.SSL_VERIFY
    if Config.SSL_CERT_PATH:
        session.verify = Config.SSL_CERT_PATH
    
    session.trust_env = True
    session.proxies.update(get_proxies())
    return session


def request(method, url, **kwargs):
    kwargs.setdefault('timeout', Config.REQUEST_TIMEOUT)
    kwargs.setdefault('allow_redirects', True)
    kwargs.setdefault('verify', Config.SSL_VERIFY)
    kwargs.setdefault('headers', {})
    if 'User-Agent' not in kwargs['headers']:
        kwargs['headers']['User-Agent'] = Config.USER_AGENT

    if 'proxies' not in kwargs:
        kwargs['proxies'] = get_proxies()

    return requests.request(method, url, **kwargs)


def get(url, **kwargs):
    return request('GET', url, **kwargs)


def post(url, **kwargs):
    return request('POST', url, **kwargs)
