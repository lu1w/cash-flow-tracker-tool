import sys
from pathlib import Path
from enum import StrEnum
import pandas as pd
from typing import List

project_root = str(Path(__file__).parent.parent.parent)
sys.path.append(project_root)
from src.enum.cashflow_direction import CashflowDirection


# NOTE: need to inherit from `StrEnum` so that Column.X can resolve to Column.X.value directly
class ColumnDeprecated(StrEnum):
    """Output columns"""
    DATE = "Date"

    # Category columns
    CATEGORY = "Category"
    CATEGORY_BY_RULES = "Category (Rules)"
    CATEGORY_BY_CATEGORIZER = "Category (Categorizer)"
    CATEGORIZER_CONFIDENCE = "Categorizer Confidence"
    CATEGORY_BY_HUMAN = "Category (Manual)"
    CATEGORY_RAW = "Raw Category"  # Category from the report files without changes

    # deprecated fields
    # TODO(PL20): remove resolver, and assert on the category under the categorizer column
    CATEGORY_RESOLVER = "Category Resolver"  # deprecated

    # Monetary columns
    CURRENCY = "Currency"
    CASHFLOW_DIRECTION = f"{CashflowDirection.INFLOW.display_name}(+)/{CashflowDirection.OUTFLOW.display_name}(-)"
    AMOUNT_ABSOLUTE = "Absolute Amount"
    AMOUNT_NET = "Net Amount"
    ACCOUNT = "Account"
    ACCOUNT_BALANCE = "Account Balance"

    # Notes/text columns
    REMARK = "Remark"  # User notes for oneself
    DESCRIPTION = "Description"  # Used as the context and description of the entry for LLM

    # Means user need to manually split the record into multiple records, and
    # the aggregated record should not be used in analysis
    IS_AGGREGATED = "Is Aggregated"

    # Refunded records that indicate the original record has been refunded,
    # and the refunded record should be treated as no money spent, and not be used in analysis
    IS_REFUNDED = "Refunded"

    @staticmethod
    def verify_columns_data_type(df: pd.DataFrame) -> None:
        if not pd.api.types.is_datetime64_any_dtype(df[ColumnDeprecated.DATE.value]):
            raise TypeError(f"DATE should have datetime64 type, but has type {df[ColumnDeprecated.DATE.value].dtype}")


if __name__ == "__main__":
    print()
    assert ColumnDeprecated.DATE.name == "DATE"
    assert ColumnDeprecated.ACCOUNT.value == "Account"
    assert str(ColumnDeprecated.ACCOUNT) == "Account"
    assert ColumnDeprecated.CATEGORY_RESOLVER == "Category Resolver"

    print(ColumnDeprecated._member_names_)
