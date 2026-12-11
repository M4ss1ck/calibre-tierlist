"""The Tier label book details shows in place of the raw Tier id."""

from tierlist.calibre_ui.book_details import relabel, tier_text
from tierlist.tiers import Tier

TIER = Tier('s', 'S', '#ff7f7f', 'The best')


def _row(row_id: str, value: str) -> str:
    return f'<tr id="{row_id}" class="datatype_text"><td class="title">Tier&nbsp;</td><td class="value"><a href="x" title="y">{value}</a></td></tr>'


def test_tier_text_adds_the_description_in_parentheses() -> None:
    assert tier_text(TIER) == 'S (The best)'


def test_tier_text_is_the_label_when_the_description_is_empty() -> None:
    assert tier_text(Tier('s', 'S', '#ff7f7f')) == 'S'


def test_relabel_replaces_only_the_link_in_the_matching_row() -> None:
    html = f'<table>{_row("authors", "s")}{_row("_tier", "s")}</table>'

    got = relabel(html, '#tier', 's', 'S (The best)')

    assert got.count('>S (The best)</a>') == 1
    assert got.count('>s</a>') == 1
    assert _row('authors', 's') in got
    assert _row('_tier', 'S (The best)') in got


def test_relabel_escapes_the_label() -> None:
    html = _row('_tier', 's')

    got = relabel(html, '#tier', 's', 'S & <best>')

    assert '>S &amp; &lt;best&gt;</a>' in got


def test_relabel_leaves_html_alone_without_the_row() -> None:
    html = _row('authors', 's')

    assert relabel(html, '#tier', 's', 'S (The best)') == html


def test_relabel_leaves_html_alone_without_the_id_link() -> None:
    html = _row('_tier', 'a')

    assert relabel(html, '#tier', 's', 'S (The best)') == html
