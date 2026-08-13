"""Wire conventions: camelCase out, snake_case in the database. Every request
model inherits CamelModel so clients send camelCase and Python stays Python."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel, populate_by_name=True, extra="ignore"
    )
