from pydantic import BaseModel


class BaseSchema(BaseModel):
    """Common base for all Pydantic schemas — enables ORM mode + clean config."""

    model_config = {"from_attributes": True, "populate_by_name": True}
