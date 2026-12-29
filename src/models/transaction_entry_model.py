from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Any
from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.enum.account import Account
from src.enum.cashflow_direction import CashflowDirection
from src.enum.category import Category, CategoryOutflow, CategoryInflow
from src.enum.currency import Currency

# TODO(PL4): use enum class for pydantic model column alias


class TransactionEntryFieldAlias(StrEnum):
    """CSV column aliases for the fields of `TransactionEntryModel`."""

    DATE = "Date"

    # Category columns
    CATEGORY = "Category"
    CATEGORY_BY_RULES = "Category (Rules)"  # by hand written rules from user
    CATEGORY_BY_CATEGORIZER = "Category (Categorizer)"  # by LLM
    CATEGORIZER_CONFIDENCE = "Categorizer Confidence"
    CATEGORY_BY_HUMAN = "Category (Manual)"  # by user manually
    CATEGORY_RAW = "Raw Category"  # from the input transction summary report

    # Monetary columns
    ACCOUNT = "Account"
    CURRENCY = "Currency"
    CASHFLOW_DIRECTION = f"{CashflowDirection.INFLOW}(+)/{CashflowDirection.OUTFLOW}(-)"
    AMOUNT_ABSOLUTE = "Absolute Amount"
    AMOUNT_NET = "Net Amount"
    ACCOUNT_BALANCE = "Account Balance"

    # Notes/text columns
    TRANSACTION_STATUS = "Transaction Status"
    DESCRIPTION = "Description"
    REMARK = "Remark"

    # Status flags
    IS_AGGREGATED = "Is Aggregated"
    REFUNDED = "Refunded"


class TransactionEntryModel(BaseModel):
    """Represents a standardized cashflow entry."""

    # Date
    date: Annotated[datetime, Field(alias=TransactionEntryFieldAlias.DATE)]

    # Category columns
    category: Annotated[CategoryInflow | CategoryOutflow, Field(alias=TransactionEntryFieldAlias.CATEGORY)]
    category_by_rules: Annotated[
        CategoryInflow | CategoryOutflow | None,
        Field(alias=TransactionEntryFieldAlias.CATEGORY_BY_RULES)
    ] = None
    category_by_categorizer: Annotated[
        CategoryInflow | CategoryOutflow | None,
        Field(alias=TransactionEntryFieldAlias.CATEGORY_BY_CATEGORIZER)
    ] = None
    categorizer_confidence: Annotated[
        float, Field(alias=TransactionEntryFieldAlias.CATEGORIZER_CONFIDENCE)
    ] = 0
    category_by_human: Annotated[
        CategoryInflow | CategoryOutflow | None,
        Field(alias=TransactionEntryFieldAlias.CATEGORY_BY_HUMAN)
    ] = None
    category_raw: Annotated[str, Field(alias=TransactionEntryFieldAlias.CATEGORY_RAW)]

    # Monetary columns
    account: Annotated[Account, Field(alias=TransactionEntryFieldAlias.ACCOUNT)]
    currency: Annotated[Currency, Field(alias=TransactionEntryFieldAlias.CURRENCY)]
    cashflow_direction: Annotated[
        CashflowDirection,
        Field(alias=TransactionEntryFieldAlias.CASHFLOW_DIRECTION)
    ]
    amount_absolute: Annotated[Decimal, Field(alias=TransactionEntryFieldAlias.AMOUNT_ABSOLUTE)]
    amount_net: Annotated[Decimal, Field(alias=TransactionEntryFieldAlias.AMOUNT_NET)]
    # TODO(PL23): support account balance computation; populate the data for the line below
    account_balance: Annotated[
        Decimal, Field(alias=TransactionEntryFieldAlias.ACCOUNT_BALANCE)
    ] = Decimal(0)

    # Notes/text columns (Optional)
    transaction_status: Annotated[
        str, Field(alias=TransactionEntryFieldAlias.TRANSACTION_STATUS)
    ] = ""  # TODO(PL25): use this field
    description: Annotated[str, Field(alias=TransactionEntryFieldAlias.DESCRIPTION)] = ""  # The context for LLM
    remark: Annotated[str, Field(alias=TransactionEntryFieldAlias.REMARK)] = ""  # User's own notes

    # Whether the trasaction needs to be break down into multiple items
    # TODO(PAB1): currently None represent not manually checked; later we can
    # support identify aggregation entries automatically? by then we just
    # need a bool
    is_aggregated: Annotated[
        bool | None, Field(alias=TransactionEntryFieldAlias.IS_AGGREGATED)
    ] = None

    # Whether the transaction is reverted
    refunded: Annotated[bool, Field(alias=TransactionEntryFieldAlias.REFUNDED)] = False

    # `use_enum_values`
    #   - display the enum typed fields with only the enum value, not a key-value pair of enum.name and enum.value https://www.prefect.io/blog/pydantic-enums-introduction
    #   - forces model.model_dump() to output the underlying raw values instead of the raw Enum objects
    # `validate_by_name`
    #   - allows model constructor __init__() to accept the field name instead of just the alias
    model_config = ConfigDict(use_enum_values=True, validate_by_name=True)

    @model_validator(mode="before")  # Runs before Pydantic’s internal parsing and validation
    @classmethod
    def strip_empty_strings(cls, values: Any) -> Any:
        if isinstance(values, dict):
            # Drops the key entirely if the value is an empty string, support default values to fill in
            return {k: v for k, v in values.items() if v != ""}
        return values
