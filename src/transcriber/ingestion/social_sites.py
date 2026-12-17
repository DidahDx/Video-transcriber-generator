"""Exact public hosts, supported single-video paths and yt-dlp extractor names."""

from dataclasses import dataclass


@dataclass(frozen=True)
class SocialSite:
    hosts: tuple[str, ...]
    extractors: tuple[str, ...]
    video: str
    share: str | None = None
    short_hosts: tuple[str, ...] = ()
    selectors: tuple[str, ...] = ()


SOCIAL_SITES = {
    "facebook": SocialSite(
        ("www.facebook.com", "facebook.com", "m.facebook.com", "web.facebook.com"),
        ("facebook", "facebook:reel"),
        r"/(?:reel/[0-9]+|[\w.-]+/(?:videos/(?:[\w.-]+/)?|posts/)(?:[0-9]+|pfbid\w+))/?",
        r"/share/(?:[vrp]/)?[\w-]+/?",
        ("fb.watch",),
        ("v", "video_id", "story_fbid"),
    ),
    "instagram": SocialSite(
        ("www.instagram.com", "instagram.com", "m.instagram.com"),
        ("Instagram",),
        r"/(?:[\w.]+/)?(?:reels?|p|tv)/[\w-]+/?",
        r"/share/(?:reel/|p/)?[\w-]+/?",
    ),
    "reddit": SocialSite(
        ("www.reddit.com", "reddit.com", "old.reddit.com", "m.reddit.com", "new.reddit.com"),
        ("Reddit",),
        r"/(?:(?:r|user)/[\w-]+/)?comments/[a-zA-Z0-9]+(?:/[^/?#]+){0,2}/?",
        r"/(?:r/[\w-]+/)?s/[\w-]+/?",
        ("v.redd.it", "redd.it"),
    ),
    "x": SocialSite(
        (
            "x.com",
            "www.x.com",
            "mobile.x.com",
            "twitter.com",
            "www.twitter.com",
            "mobile.twitter.com",
            "m.twitter.com",
        ),
        ("twitter",),
        r"/(?:(?:i/web|\w+)/status|statuses)/[0-9]+(?:/video/[0-9]+)?/?",
    ),
    "linkedin": SocialSite(
        ("www.linkedin.com", "linkedin.com"),
        ("LinkedIn",),
        r"/(?:posts/[^/?#]+-[0-9]+-\w{4}|feed/update/urn:li:activity:[0-9]+)/?",
    ),
    "snapchat": SocialSite(
        ("www.snapchat.com", "snapchat.com"),
        ("SnapchatSpotlight",),
        r"/spotlight/\w+/?",
    ),
    "pinterest": SocialSite(
        ("www.pinterest.com", "pinterest.com", "www.pinterest.co.uk", "pinterest.co.uk"),
        ("Pinterest",),
        r"/pin/(?:[\w-]+--)?[0-9]+/?",
        short_hosts=("pin.it",),
    ),
    "douyin": SocialSite(
        ("www.douyin.com", "douyin.com"),
        ("Douyin",),
        r"/video/[0-9]+/?",
        short_hosts=("v.douyin.com",),
    ),
    "weibo": SocialSite(
        ("weibo.com", "www.weibo.com", "m.weibo.cn"),
        ("Weibo", "WeiboVideo"),
        r"/(?:[0-9]+/[a-zA-Z0-9]+|tv/show/[0-9]+:(?:[0-9a-f]{32}|[0-9]{16,}))/?",
    ),
    "bilibili": SocialSite(
        ("www.bilibili.com", "bilibili.com", "m.bilibili.com"),
        ("BiliBili",),
        r"/video/(?:[Bb][Vv][a-zA-Z0-9]+|[Aa][Vv][0-9]+)/?",
        short_hosts=("b23.tv",),
        selectors=("p",),
    ),
}
