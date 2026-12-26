"""The only module that opens a socket. Public web addresses only, with limits on everything."""
from dataclasses import dataclass, field
import http.client
import ipaddress
import os
import re
import socket
import ssl
import threading
import time
import urllib.request
from urllib.parse import quote, urljoin, urlsplit, urlunsplit
import zlib

from ..records import kv

AGENT = 'ResearchLoom/0.2 (checks quotations in reports)'
MAX_BYTES, CONNECT, TOTAL, MAX_REDIRECTS, INTERVAL = 25_000_000, 10, 30, 5, 1.0
BLOCKED = {401, 402, 403, 405, 406, 429, 451}


@dataclass
class Response:
    address: str
    final: str = ''
    status: int = 0
    content_type: str = ''
    body: bytes = b''
    reason: str = ''  # empty when the page was read
    detail: str = ''
    truncated: bool = False
    redirects: list = field(default_factory=list)
    guard: str = 'pinned'  # pinned: we connected to the address we checked. proxy: the proxy chose it


class Refused(Exception):
    pass


def offline():
    return os.environ.get('RLOOM_OFFLINE', '') not in ('', '0')


def public(ip):
    ip = ipaddress.ip_address(ip.split('%')[0])
    if ip.version == 6:
        for inner in (ip.ipv4_mapped, ip.sixtofour, ip.teredo and ip.teredo[1]):
            if inner:
                return public(str(inner))
        if ip in ipaddress.ip_network('64:ff9b::/96'):
            return public(str(ipaddress.ip_address(int(ip) & 0xffffffff)))
    return ip.is_global and not ip.is_multicast and not ip.is_reserved


def split(url):
    """Return (scheme, host, port, path) or raise Refused."""
    try:
        parts = urlsplit(url)
        port = parts.port
        host = (parts.hostname or '').rstrip('.').encode('idna').decode() if not re.fullmatch(r'[\d.:a-fA-F]+', parts.hostname or '') else parts.hostname
    except (ValueError, UnicodeError):
        raise Refused('malformed address')
    if parts.scheme not in ('http', 'https') or not host:
        raise Refused('only http and https addresses are read')
    if parts.username or parts.password:
        raise Refused('addresses holding a user name or password are not read')
    path = quote(urlunsplit(('', '', parts.path or '/', parts.query, '')), safe="/%:=&?~#+!$,;'@()*[]|")
    return parts.scheme, host, port or (443 if parts.scheme == 'https' else 80), path


def resolve(host, port, proxied, lookup=None):
    """Every address the name has must be public. Returns the ones to connect to."""
    if re.search(r'(?:^|\.)(?:localhost|local|internal|intranet|lan|home|corp)$', host) or ('.' not in host and ':' not in host):
        raise Refused('not a public address')
    try:
        found = [info[4][0] for info in (lookup or socket.getaddrinfo)(host, port, type=socket.SOCK_STREAM)]
    except OSError:
        if proxied:  # some networks let only the proxy look names up
            try:
                ipaddress.ip_address(host)
            except ValueError:
                return []
        raise Refused('the site name did not resolve')
    if not found or not all(public(ip) for ip in found):
        raise Refused('not a public address')
    return list(dict.fromkeys(found))


class _Pinned(http.client.HTTPConnection):
    """Connects to the address that was checked while keeping the host name for TLS."""

    def __init__(self, host, port, ips, tls, timeout):
        super().__init__(host, port, timeout=timeout)
        self.ips, self.tls = ips, tls

    def connect(self):
        error = None
        for ip in self.ips[:3]:
            try:
                self.sock = socket.create_connection((ip, self.port), self.timeout)
                break
            except OSError as problem:
                error = problem
        else:
            raise error
        if self.tls:
            self.sock = ssl.create_default_context().wrap_socket(self.sock, server_hostname=self.host)


def _connect(scheme, host, port, path, ips, proxy, timeout):
    if not proxy:
        return _Pinned(host, port, ips, scheme == 'https', timeout), path
    via = urlsplit(proxy if '://' in proxy else 'http://' + proxy)
    headers = {}
    if via.username:
        import base64
        from urllib.parse import unquote
        pair = f'{unquote(via.username)}:{unquote(via.password or "")}'
        headers['Proxy-Authorization'] = 'Basic ' + base64.b64encode(pair.encode()).decode()
    if scheme == 'https':
        connection = http.client.HTTPSConnection(via.hostname, via.port or 80, timeout=timeout)
        connection.set_tunnel(host, port, headers)
        # HTTPSConnection would speak TLS to the proxy only after the tunnel opens, which is what we want
        return connection, path
    connection = http.client.HTTPConnection(via.hostname, via.port or 80, timeout=timeout)
    connection.extra = headers
    return connection, f'http://{host}:{port}{path}'


def _proxy(scheme, host):
    if urllib.request.proxy_bypass(host):
        return None
    return urllib.request.getproxies().get(scheme)


def _once(url, deadline, accept, limit):
    scheme, host, port, path = split(url)
    proxy = _proxy(scheme, host)
    ips = resolve(host, port, bool(proxy))
    left = max(1, min(CONNECT, deadline - time.monotonic()))
    connection, target = _connect(scheme, host, port, path, ips, proxy, left)
    try:
        name = f'[{host}]' if ':' in host else host
        headers = {'Host': name if port in (80, 443) else f'{name}:{port}', 'User-Agent': AGENT, 'Accept': accept,
                   'Accept-Encoding': 'gzip', 'Connection': 'close', **getattr(connection, 'extra', {})}
        connection.request('GET', target, headers=headers)
        reply = connection.getresponse()
        body, cut = b'', False
        if reply.status not in (301, 302, 303, 307, 308):
            pieces, size, unzip = [], 0, None
            if 'gzip' in (reply.getheader('Content-Encoding') or '').lower():
                unzip = zlib.decompressobj(31)
            while True:
                if time.monotonic() > deadline:
                    cut = True
                    break
                piece = reply.read1(65536) if not reply.isclosed() else b''
                if not piece:
                    break
                if unzip:
                    piece = unzip.decompress(piece, limit - size + 1)  # a small file may unpack to a huge one
                    cut = bool(unzip.unconsumed_tail)
                pieces.append(piece)
                size += len(piece)
                if size > limit or cut:
                    cut = True
                    break
            body = b''.join(pieces)[:limit]
            cut = cut or bool(unzip and not unzip.eof)  # the connection closed before the compressed page ended
            wanted = reply.getheader('Content-Length')
            if not unzip and wanted and wanted.isdigit() and len(body) < int(wanted):
                cut = True
        return reply.status, reply.getheader('Location'), reply.getheader('Content-Type') or '', body, cut, \
            reply.getheader('Retry-After'), 'proxy' if proxy else 'pinned'
    finally:
        connection.close()


class Net:
    """Fetches pages politely: one request a second to each host, robots.txt respected."""

    def __init__(self, interval=INTERVAL, robots=True, once=_once, shared=None):
        self.shared = shared  # a file, so several Loom processes together still ask a site once a second
        self.interval, self.use_robots, self.once = interval, robots, once
        self.lock, self.next, self.rules, self.rule_locks = threading.Lock(), {}, {}, {}

    def wait(self, host, deadline):
        with self.lock:
            at = max(time.monotonic(), self.next.get(host, 0))
            if self.shared:
                with kv.locked(self.shared) as values:  # wall-clock time is the only clock processes share
                    clock, now = values.setdefault('hosts', {}), time.time()
                    for name in [n for n, t in clock.items() if not now - 60 < t < now + 300]:
                        del clock[name]
                    at = max(at, time.monotonic() + clock.get(host, 0) - now)
                    clock[host] = now + at - time.monotonic() + self.interval
            self.next[host] = at + self.interval
        time.sleep(max(0, min(at - time.monotonic(), max(0, deadline - time.monotonic()))))

    def get(self, url, accept='text/html,application/pdf;q=0.9,*/*;q=0.8', limit=MAX_BYTES, robots=None):
        if offline():
            return Response(url, reason='offline')
        out = Response(url, final=url)
        current, retried = url, False
        try:
            # Waiting our turn is not the site being slow, so the clock starts after a long queue is cleared.
            deadline = time.monotonic() + TOTAL + self.queue(url)
            for _ in range(MAX_REDIRECTS + 2):
                scheme, host, port, path = split(current)
                if (self.use_robots if robots is None else robots) and not self.allowed(scheme, host, port, path, deadline):
                    out.reason, out.final = 'robots', current
                    return out
                self.wait(host, deadline)
                status, location, kind, body, cut, after, guard = self.once(current, deadline, accept, limit)
                out.guard = 'proxy' if 'proxy' in (guard, out.guard) else guard
                if status in (429, 503) and not retried:
                    retried = True
                    pause = min(int(after), 60) if (after or '').isdigit() else 2
                    if time.monotonic() + pause < deadline:
                        time.sleep(pause)
                        continue
                if status in (301, 302, 303, 307, 308) and location:
                    if len(out.redirects) >= MAX_REDIRECTS:
                        raise Refused('too many redirects')
                    current = urljoin(current, location).split('#')[0]
                    out.redirects.append(current)
                    continue
                out.final, out.status, out.content_type, out.body, out.truncated = current, status, kind, body, cut
                if status != 200:
                    out.reason, out.detail = 'blocked' if status in BLOCKED else 'fetch_failed', f'HTTP {status}'
                return out
            out.reason, out.detail = 'fetch_failed', 'no final answer'
        except Refused as error:
            out.reason, out.detail = 'fetch_failed', str(error)
        except (OSError, http.client.HTTPException, zlib.error, ValueError) as error:
            out.reason, out.detail = 'fetch_failed', type(error).__name__
        return out

    def queue(self, url):
        with self.lock:
            return min(120, max(0, self.next.get(urlsplit(url).hostname or '', 0) - time.monotonic()))

    def allowed(self, scheme, host, port, path, deadline):
        site = (scheme, host, port)
        with self.lock:
            lock = self.rule_locks.setdefault(site, threading.Lock())
        with lock:
            if site not in self.rules:
                self.rules[site] = self.read_robots(scheme, host, port, deadline)
        return permits(self.rules[site], path)

    def read_robots(self, scheme, host, port, deadline):
        name = f'[{host}]' if ':' in host else host
        url = f'{scheme}://{name}:{port}/robots.txt'
        try:
            for _ in range(3):
                status, location, _, body, *_ = self.once(url, deadline, 'text/plain,*/*', 500_000)
                if status in (301, 302, 303, 307, 308) and location:
                    url = urljoin(url, location)
                    continue
                return robots_rules(body.decode('utf-8', 'replace')) if status == 200 else []
        except (Refused, OSError, http.client.HTTPException, zlib.error, ValueError):
            pass
        return []  # no readable rules; the page request itself will show whether the site is up


def robots_rules(text, agent='researchloom'):
    """Rules for our agent, or for everyone when we are not named."""
    groups, names, rules, open_group = {}, [], None, False
    for line in text.splitlines():
        key, _, value = line.split('#')[0].partition(':')
        key, value = key.strip().lower(), value.strip()
        if key == 'user-agent':
            if not open_group:
                names, open_group = [], True
            names.append(value.lower())
            for name in names:
                groups.setdefault(name, [])
        elif key in ('allow', 'disallow'):
            open_group = False
            for name in names:
                if value:
                    groups[name].append((key == 'allow', value))
    ours = [rules for name, rules in groups.items() if name != '*' and name and agent.startswith(name.split('/')[0])]
    return [rule for rules in ours for rule in rules] if ours else groups.get('*', [])


def permits(rules, path):
    best = (0, True)
    for allow, pattern in rules:
        if (len(pattern), allow) > best and fits(pattern, path):
            best = (len(pattern), allow)
    return best[1]


def fits(pattern, path):
    """`*` stands for anything, a final `$` for the end. Plain search, so a hostile pattern costs nothing."""
    ends = pattern.endswith('$')
    first, *rest = (pattern[:-1] if ends else pattern).split('*')
    if not path.startswith(first):
        return False
    if not rest:
        return not ends or path == first
    at = len(first)
    for piece in rest[:-1] if ends else rest:
        found = path.find(piece, at)
        if found < 0:
            return False
        at = found + len(piece)
    return not ends or (path.endswith(rest[-1]) and len(path) - len(rest[-1]) >= at)
