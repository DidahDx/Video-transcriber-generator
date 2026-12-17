"""Normalize public post URLs before giving them to a site-specific extractor."""

import re
from urllib.parse import parse_qsl, urlencode

from transcriber.diagnostics.messages import SOURCE_UNSUPPORTED
from transcriber.errors import TranscriptionError
from transcriber.ingestion.constants import MAX_REDIRECTS
from transcriber.ingestion.locations import parse_remote_url
from transcriber.ingestion.platform_links import clean_platform_link, share_destination
from transcriber.ingestion.social_sites import SOCIAL_SITES

SHORT_PATH = re.compile(r"/[a-zA-Z0-9_-]+/?")
FACEBOOK_WATCH = re.compile(r"/(?:watch|video\.php|story\.php|permalink\.php)/?")
WEIBO_MOBILE = re.compile(r"/(?:status|detail)/[a-zA-Z0-9]+/?")
REDDIT_POST = re.compile(r"(/(?:(?:r|user)/[\w-]+/)?comments/[a-zA-Z0-9]+)")


def numeric_selector(query):
    pairs = parse_qsl(query)
    if len(pairs) != 1 or not re.fullmatch(r"[0-9]+", pairs[0][1]):
        raise TranscriptionError(SOURCE_UNSUPPORTED)
    return urlencode(pairs)


def video_url(provider, site, parsed):
    path = parsed.path
    host = site.hosts[0]
    query = ""
    if provider == "facebook" and FACEBOOK_WATCH.fullmatch(path):
        query = numeric_selector(parsed.query)
    elif parsed.hostname == "m.weibo.cn":
        if not WEIBO_MOBILE.fullmatch(path):
            raise TranscriptionError(SOURCE_UNSUPPORTED)
        host = parsed.hostname
    elif not re.fullmatch(site.video, path, re.ASCII):
        raise TranscriptionError(SOURCE_UNSUPPORTED)
    elif provider == "reddit":
        # Slugs and comment IDs are unnecessary and can expose personal information.
        path = REDDIT_POST.match(path).group(1) + "/"
    elif provider == "bilibili" and parsed.query:
        query = numeric_selector(parsed.query)
    return parsed._replace(netloc=host, path=path, query=query).geturl()


def social_video_link(url, provider):
    site = SOCIAL_SITES[provider]
    for hop in range(MAX_REDIRECTS + 1):
        parsed = parse_remote_url(clean_platform_link(url))._replace(scheme="https")
        if parsed.port not in (None, 80, 443):
            break
        if parsed.hostname == "redd.it" and provider == "reddit":
            post_id = parsed.path.strip("/")
            if not re.fullmatch(r"[a-zA-Z0-9]+", post_id):
                break
            return f"https://{site.hosts[0]}/comments/{post_id}/"
        if parsed.hostname in site.short_hosts:
            if not SHORT_PATH.fullmatch(parsed.path):
                break
        elif parsed.hostname not in site.hosts:
            break
        elif not site.share or not re.fullmatch(site.share, parsed.path, re.ASCII):
            return video_url(provider, site, parsed)
        if hop == MAX_REDIRECTS:
            break
        # Never forward a destination's query string or fragment on a share hop.
        clean = parsed._replace(netloc=parsed.hostname, query="", fragment="").geturl()
        url = share_destination(clean, failure=SOURCE_UNSUPPORTED)
    raise TranscriptionError(SOURCE_UNSUPPORTED)
