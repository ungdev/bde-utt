import nh3


RICH_TEXT_TAGS = {"a", "br", "em", "li", "ol", "p", "strong", "ul"}
RICH_TEXT_ATTRIBUTES = {"a": {"href", "title"}}


def sanitize_rich_text(value: str) -> str:
    return nh3.clean(
        value,
        tags=RICH_TEXT_TAGS,
        attributes=RICH_TEXT_ATTRIBUTES,
        url_schemes={"http", "https", "mailto", "tel"},
        link_rel="noopener noreferrer",
    )
