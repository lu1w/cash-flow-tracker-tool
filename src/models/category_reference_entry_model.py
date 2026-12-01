from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field

from src.enum.category import CategoryInflow, CategoryOutflow
from src.enum.column import Column


class CategoryReferenceEntryModel(BaseModel):
    """A labeled reference row used to classify entries by embedding similarity.

    Reference CSVs must contain `Description` and `Category` columns. Extra
    columns are ignored.

    `use_enum_values` keeps `category` as its display string, matching how
    `TransactionEntryModel` stores validated enum fields.
    """
    model_config = ConfigDict(use_enum_values=True, validate_by_name=True)

    description: Annotated[str, Field(alias=Column.DESCRIPTION)]
    category: Annotated[CategoryInflow | CategoryOutflow, Field(alias=Column.CATEGORY)]
