"""Host names and registered domains, using the Public Suffix List of the `publicsuffixlist` package."""

from email.utils import parseaddr
import ipaddress

from publicsuffixlist import PublicSuffixList

PSL = PublicSuffixList()


def is_ip(host):
    try:
        ipaddress.ip_address(host.strip("[]"))
        return True
    except ValueError:
        return False


def idna_host(host):
    """Lower-case ASCII (IDNA) form of a host name, or '' when it cannot be encoded."""
    host = (host or "").strip().rstrip(".").lower()
    if is_ip(host):
        return host.strip("[]")
    try:
        return host.encode("idna").decode("ascii")
    except UnicodeError:
        return ""


def is_top_level_domain(label):
    """Whether the label is a top-level domain of the Public Suffix List."""
    return PSL.publicsuffix(label, accept_unknown=False) == label


def domain_parts(host):
    """Split a host into registered domain, public suffix and subdomain."""
    host = idna_host(host)
    if not host or is_ip(host):
        return {
            "host": host,
            "registered": host,
            "suffix": "",
            "subdomain": "",
            "known": False,
            "ip": is_ip(host) if host else False,
        }
    registered = PSL.privatesuffix(host) or ""
    return {
        "host": host,
        "registered": registered,
        "suffix": PSL.publicsuffix(host),
        "subdomain": host.removesuffix(registered).removesuffix(".") if registered else "",
        "known": PSL.publicsuffix(host, accept_unknown=False) is not None,
        "ip": False,
    }


def sender_host(value):
    """Host part of a From address, or '' when there is none."""
    address = parseaddr((value or "").strip().removeprefix("mailto:"))[1]
    return idna_host(address.rsplit("@", 1)[1]) if "@" in address else ""
