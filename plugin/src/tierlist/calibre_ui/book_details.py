"""The Tier label calibre's Book Details pane and popup show in place of the raw Tier id.

Qt-free at import time so tests can import it: calibre's modules load inside ``install_tier_label``.
"""

import importlib
import re
from collections.abc import Callable
from html import escape
from typing import Any

from ..app import TierList
from ..tiers import Tier

_MARK = '_tierlist_book_details_label'


def tier_text(tier: Tier) -> str:
    """The label a reader sees: the Tier label, plus its description when it has one."""
    return f'{tier.label} ({tier.description})' if tier.description else tier.label


def relabel(html: str, column: str, tier_id: str, text: str) -> str:
    """Replace the value link of the Tier column's row with this text, leaving its href intact."""
    row = re.search(rf'<tr id="{re.escape(column.replace("#", "_"))}".*?</tr>', html, re.DOTALL)
    if row is None:
        return html
    old = f'>{escape(tier_id, quote=False)}</a>'
    new = f'>{escape(text, quote=False)}</a>'
    return f'{html[: row.start()]}{row.group(0).replace(old, new, 1)}{html[row.end() :]}'


def install_tier_label(app_for: Callable[[], TierList]) -> None:
    """Wrap calibre's Book Details renderer, on the pane's module and the popup's, so it shows Tier labels."""
    book_details: Any = importlib.import_module('calibre.gui2.book_details')
    wrapper: Any = book_details.render_html
    if not getattr(wrapper, _MARK, False):
        wrapper = _labelling(wrapper, app_for)
        book_details.render_html = wrapper
    try:
        book_info: Any = importlib.import_module('calibre.gui2.dialogs.book_info')
    except Exception:  # noqa: BLE001 - a missing popup module must leave the pane's patch working
        return
    if not getattr(book_info.render_html, _MARK, False):
        book_info.render_html = wrapper


def _labelling(original: Callable[..., Any], app_for: Callable[[], TierList]) -> Callable[..., Any]:
    """One wrapper around a renderer that swaps the Tier id for its label inside the Tier row."""

    def render_html(*args: Any, **kwargs: Any) -> Any:
        result = original(*args, **kwargs)
        try:
            config = app_for().tier_config()
            tier_id = args[0].get(config.tier_column)
            tier = config.tier(tier_id) if tier_id else None
            if tier is None:
                return result
            html, table, comments = result
            text = tier_text(tier)
            return (
                relabel(html, config.tier_column, tier_id, text),
                relabel(table, config.tier_column, tier_id, text),
                comments,
            )
        except Exception:  # noqa: BLE001 - any failure must leave calibre's own result unchanged
            return result

    setattr(render_html, _MARK, True)
    return render_html
