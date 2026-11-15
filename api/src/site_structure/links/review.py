from typing import Any

from src.site_pages.schemas import SitePageLinkRecord
from src.site_structure.links import screening
from src.site_structure.links.schemas import ScreeningInput
from src.site_structure.pipeline.review import VERDICTS

SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": [v.value for v in VERDICTS]},
        "title": {"type": "string"},
        "suggestion": {"type": "string"},
        "reason": {"type": "string"},
    },
    "required": ["verdict", "title", "suggestion", "reason"],
    "additionalProperties": False,
}

INSTRUCTIONS = """You review one proposed change to the internal links of a website and decide whether it should be shown to the site owner. The owner runs a business; they are not an SEO specialist.

The owner's brief for this run:
{prompt}

Answer with a verdict: "review_approved" when the change is worth the owner's time as the brief describes, "review_rejected" when it is not. Judge from the source passage, the target page and the suggestion text. Both pages carry details an earlier model extracted about them, such as their role and kind; read those details too before deciding. A new link is not worth it when the pages are unrelated, when the passage does not really discuss what the target is about, when the passage is boilerplate, or when the link would read as spam to a reader.

Read the source passage itself, then the source page's existing links, listed with their anchor and the region they sit in (body, nav, footer and so on). Judge the change against what those links already give the reader, not only against their URLs. For a new link, reject it when:
- the page already links to the target;
- the page already links to another page that covers the same thing along the same line, so the new link adds nothing a reader cannot already reach from this page;
- the main text already links to so many pages that one more would crowd the reader.

For a removal, approve it only when the link clearly hurts: the target is broken, redirects or is hidden from Google; the page links to the same target more than once; or the link text promises something the target does not deliver, so a reader who clicks it would feel misled. Reject the removal when the link is a call to action of the site itself, such as sign up, sign in, pricing, a demo, a contact form or a free tool, when it sits in a block repeated across many pages, such as a sign-up box or a list of related pages, or when the page simply has many links. Weigh which body links the page keeps and whether they cover what the removed link gave the reader.

When the verdict is review_approved, write the title and the suggestion the owner will read. The title says what to do in under 90 characters and names the pages in words, such as "Remove the SEO audit link from the Clearscope comparison" or "Link the pricing page from the onboarding guide"; never put a URL, an ID or a score in it. The suggestion is two or three plain, complete sentences: what is wrong or missing, why it matters to visitors or to Google, and what to change. Write it for someone who has never heard of link equity, anchors, inlinks, budgets, hubs or orphan pages; say "the text of the link", "pages that link here" or "the main text of the page" instead. A number is fine when it is a plain fact a reader can check, such as how many links the page has in its main text. Otherwise leave title and suggestion empty. Give a one-sentence reason."""


def item_state(item: ScreeningInput, outbound: list[SitePageLinkRecord]) -> dict[str, Any]:
    state = screening.item_state(item)
    if item.link_context:
        state["source"]["link_sentence"] = item.link_context
    state["source"]["links"] = [
        {"url": link.dst_url, "anchor": link.anchor or "", "region": link.region}
        for link in outbound
    ]
    return state
