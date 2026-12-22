from core.models import Page
from typing import NotRequired, TypedDict

class PageInfos(TypedDict):
    seo_title: NotRequired[str]
    seo_description: NotRequired[str]
    seo_canonical_url: NotRequired[str]
    seo_og_title: NotRequired[str]
    seo_og_description: NotRequired[str]
    seo_og_type: NotRequired[str]
    seo_og_image: NotRequired[str]
    page: NotRequired[dict[str, str]]
    under_construction: NotRequired[bool]


def _page_content(page: Page) -> dict[str, str]:
	return {
		"path": page.path,
		"title": page.title,
		"description": page.description,
	}


def get_page_infos(page_path: str) -> PageInfos | None:
	page = Page.objects.filter(path=page_path).first()
	if page is None:
		return None

	return {
		"seo_title": page.seo_title,
		"seo_description": page.seo_description,
		"seo_canonical_url": page.seo_canonical_url,
		"seo_og_title": page.seo_og_title,
		"seo_og_description": page.seo_og_description,
		"seo_og_type": page.seo_og_type,
		"seo_og_image": page.seo_og_image,
		"page": _page_content(page),
		"under_construction": page.under_construction,
	}


def get_pages_infos() -> dict[str, dict[str, str]]:
	return {
		page.path.replace("/", "_"): _page_content(page)
		for page in Page.objects.all()
	}
