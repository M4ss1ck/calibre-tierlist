"""Integration test for the Tier label in calibre's Book Details pane and popup.

Run with ``calibre-debug -e plugin/itest/book_details.py`` after installing
``dist/tierlist.zip`` with ``calibre-customize -a`` into a throwaway
``CALIBRE_CONFIG_DIRECTORY``. Prints ``BOOK DETAILS OK`` and exits 0 on success.

calibre runs Python with -OO, which strips ``assert``; use ``expect``.
"""

import importlib
import re
import sys
import tempfile
from dataclasses import replace
from typing import Any

from calibre.ebooks.metadata.book.base import Metadata
from calibre.gui2 import Application
from calibre.library import db as open_db
from calibre_plugins.tierlist.calibre_ui.adapters import config_admin, tier_list
from fake_gui import FakeGui, load_action


def expect(ok: bool, message: object) -> None:
    if not ok:
        raise SystemExit(f'BOOK DETAILS FAIL: {message}')


def open_library(path: str) -> tuple[Any, list[int]]:
    """A library with a Tier column, a "The best" description on S, and one unknown Tier id."""
    db = open_db(path)
    db.create_custom_column('tier', 'Tier', 'text', False)
    db.close()
    db = open_db(path)
    app = tier_list(db)
    app.mark_tier_column_offered()
    app.mark_read_column_offered()
    admin = config_admin(db)
    config = admin.tier_config()
    tiers = tuple(replace(tier, description='The best') if tier.id == 's' else tier for tier in config.tiers)
    admin.save(replace(config, tiers=tiers))
    ids = [db.new_api.create_book_entry(Metadata(f'Book {n}', ['Author'])) for n in (1, 2)]
    db.new_api.set_field('#tier', {ids[0]: 's', ids[1]: 'z'})
    return db, ids


def metadata(db: Any, book_id: int) -> Any:
    """The book's Metadata, carrying the library's field metadata so calibre lists the Tier column."""
    mi = db.new_api.get_metadata(book_id)
    mi.field_metadata = db.field_metadata
    return mi


def tier_row(html: str) -> str:
    """The Book Details row for the Tier column."""
    match = re.search(r'<tr id="_tier".*?</tr>', html, re.DOTALL)
    if match is None:
        raise SystemExit('BOOK DETAILS FAIL: the _tier row is missing')
    return match.group(0)


def check(db: Any, ids: list[int]) -> None:
    gui = FakeGui(db, [])
    load_action(gui)  # genesis installs the patch
    book_details: Any = importlib.import_module('calibre.gui2.book_details')
    book_info: Any = importlib.import_module('calibre.gui2.dialogs.book_info')
    ui: Any = importlib.import_module('calibre.gui2.ui')

    def get_gui(*args: Any, **kwargs: Any) -> Any:
        return gui

    expect(book_info.render_html is book_details.render_html, 'the popup renderer is not the patched one')
    ui.get_gui = get_gui
    html, table, _comments = book_details.render_html(metadata(db, ids[0]), True, None)
    expect('>S (The best)</a>' in tier_row(html), f'the Tier label is not in the row: {tier_row(html)}')
    expect('>S (The best)</a>' in tier_row(table), 'the table the pane embeds still shows the raw id')
    html, _table, _comments = book_info.render_html(metadata(db, ids[1]), True, None)
    expect('>z</a>' in tier_row(html), f'an unknown Tier id is not shown raw: {tier_row(html)}')


def main() -> int:
    Application([])
    with tempfile.TemporaryDirectory() as tmp:
        db, ids = open_library(tmp + '/library')
        try:
            check(db, ids)
        finally:
            db.close()
    print('BOOK DETAILS OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
