from __future__ import annotations

import asyncio

from x_monitor.browser_layer.parser import parse_posts_from_html
from x_monitor.domain.models import FetchPlan, RawPost


async def collect_timeline_posts(page, plan: FetchPlan) -> list[RawPost]:
    posts: list[RawPost] = []
    seen: set[str] = set()
    no_growth = 0
    for _ in range(8):
        html_text = await page.content()
        batch = parse_posts_from_html(html_text, plan.handle)
        before = len(seen)
        for post in batch:
            key = post.post_id or post.text
            if key and key not in seen:
                seen.add(key)
                posts.append(post)
                if len(posts) >= plan.max_posts:
                    return posts
        no_growth = no_growth + 1 if len(seen) == before else 0
        if no_growth >= 3:
            break
        await page.mouse.wheel(0, 1800)
        await asyncio.sleep(1.0)
    return posts[: plan.max_posts]
