"""Pydantic schemas — the public JSON contract of the API.

Schemas are split from the ORM models on purpose:

* **Models** (``app.models``) describe how data is *stored*.
* **Schemas** (``app.schemas``) describe how data is *exchanged* over HTTP, and
  what is allowed in/out. For example, a team owner may edit a player's name but
  not its market value, so the "owner update" schema simply omits that field —
  the rule is expressed by the schema's shape.

Read-schemas set ``from_attributes=True`` so FastAPI can build them directly from
ORM objects.
"""
