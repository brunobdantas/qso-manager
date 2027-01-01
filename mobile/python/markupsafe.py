"""The part of MarkupSafe that Mako imports, without the compiled package.

Alembic needs Mako only to write new migration files, which the app never does.
"""
from html import escape as _escape


class Markup(str):
    __slots__ = ()


def escape(value) -> Markup:
    return value if isinstance(value, Markup) else Markup(_escape(str(value)))
