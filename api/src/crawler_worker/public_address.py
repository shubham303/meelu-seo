import asyncio
import ipaddress
import socket

from src.crawler_worker.settings import crawler_settings
from src.crawler_worker.urls import hostname


class PrivateAddressError(Exception):
    pass


def _private(address: str) -> bool:
    ip = ipaddress.ip_address(address.split("%", 1)[0])
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return not ip.is_global or ip.is_multicast


class PublicAddressGuard:
    def __init__(self) -> None:
        self._verdicts: dict[str, bool] = {}

    async def is_public(self, url: str) -> bool:
        if crawler_settings().meelu_crawl_allow_private == "1":
            return True
        host = hostname(url)
        if not host:
            return False
        if host in self._verdicts:
            return self._verdicts[host]
        verdict = await self._resolve(host)
        self._verdicts[host] = verdict
        return verdict

    async def require_public(self, url: str) -> None:
        if not await self.is_public(url):
            raise PrivateAddressError(
                f"{hostname(url) or url} resolves to a private or reserved address, so it was not read."
            )

    async def _resolve(self, host: str) -> bool:
        try:
            ipaddress.ip_address(host.strip("[]"))
            return not _private(host.strip("[]"))
        except ValueError:
            pass
        try:
            infos = await asyncio.get_running_loop().getaddrinfo(
                host, None, type=socket.SOCK_STREAM
            )
        except OSError:
            return True
        addresses = {info[4][0] for info in infos}
        return bool(addresses) and not any(_private(a) for a in addresses)
