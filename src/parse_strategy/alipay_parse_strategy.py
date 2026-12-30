import sys
from collections.abc import Callable
from pathlib import Path
from typing import override

# Support import from project root
project_root = str(Path(__file__).parent.parent.parent)
sys.path.append(project_root)
from src.enum.account import Account
from src.enum.cashflow_direction import CashflowDirection
from src.enum.category import Category
from src.enum.currency import Currency
from src.models.input_model import AlipayInputEntryModel
from src.models.transaction_entry_model import TransactionEntryModel
from src.parse_strategy.parse_strategy_base import ParseStrategyBase
from src.utils.logger import debug_log, logger


class AlipayParseStrategy(ParseStrategyBase[AlipayInputEntryModel]):
    """Parsing strategy for handling Alipay transaction history data."""

    account = Account.ALIPAY
    currency = Currency.CNY
    file_extension = "csv"
    encoding = "gbk"

    # refund_category = "退款"

    num_skip_rows = 23
    # ignored_columns = AlipayInputEntryModel.get_ignored_columns()

    ALIPAY_CASHFLOW_DIRECTION: dict[str, CashflowDirection] = {
        "收入": CashflowDirection.INFLOW,
        "支出": CashflowDirection.OUTFLOW,
        "不计收支": CashflowDirection.UNKNOWN,  # TODO(PL24): check why does this show up in the data
    }

    ALIPAY_CATEGORY_MAPPING: dict[str, Callable[[AlipayInputEntryModel], Category]] = {
        # Inflow
        "退款": lambda _: Category.REFUND,
        "转账红包": lambda entry_model: Category.TRANSFER if entry_model.item_detail == "转账" else Category.GIFT,
        # Outflow
        "交通出行": lambda _: Category.TRANSPORTATION,
        "日用百货": lambda _: Category.LIVING,
        "家居家装": lambda _: Category.LIVING,
        "生活服务": lambda _: Category.LIVING,
        "餐饮美食": lambda _: Category.FOOD,
        "酒店旅游": lambda _: Category.HOUSING,
        "教育培训": lambda _: Category.PERSONAL_GROWTH,
        "运动户外": lambda _: Category.FITNESS,
        "服饰装扮": lambda _: Category.CLOTHING_AND_ACCESSORIES,
        "美容美发": lambda _: Category.BEAUTY,
        "数码电器": lambda _: Category.ELECTRONICS,
        "充值缴费": lambda entry_model: (
            Category.TELECOMMUNICATION if entry_model.counterparty == "中国移动" else Category.UNKNOWN
        ),
        "住房物业": lambda _: Category.UNKNOWN,
        "医疗健康": lambda _: Category.UNKNOWN,
        "文化休闲": lambda _: Category.UNKNOWN,
        "商业服务": lambda _: Category.UNKNOWN,
        "其他": lambda _: Category.UNKNOWN,
    }

    @override
    @classmethod
    def load_data(cls, file_path: Path) -> list[AlipayInputEntryModel]:
        try:
            data_rows = cls._load_csv(file_path, cls.encoding)
        except UnicodeDecodeError:
            # If the original encoding fails (e.g. GBK), fallback to utf-8
            cls.encoding = "utf-8"
            data_rows = cls._load_csv(file_path, cls.encoding)

        entry_models = [AlipayInputEntryModel.model_validate(row) for row in data_rows]
        return entry_models

    @override
    @classmethod
    def parse_entry(
        cls,
        input_entry_model: AlipayInputEntryModel,
    ) -> TransactionEntryModel:
        raw_amount = input_entry_model.amount
        cashflow_direction = AlipayParseStrategy.ALIPAY_CASHFLOW_DIRECTION[input_entry_model.cashflow_direction]

        def derive_category() -> Category:
            category: str = input_entry_model.category

            if cashflow_direction == CashflowDirection.UNKNOWN:
                return Category.UNKNOWN

            return cls.ALIPAY_CATEGORY_MAPPING.get(
                category, lambda row: logger.warning(f"Unknown Alipay category: \n{row}") or Category.UNKNOWN
            )(input_entry_model)

        category = derive_category()
        return TransactionEntryModel(
            date=input_entry_model.date_time,
            category=category,
            category_by_rules=category,
            category_raw=input_entry_model.category,
            currency=cls.currency,
            account=cls.account,
            cashflow_direction=cashflow_direction,
            amount_absolute=raw_amount,
            amount_net=cashflow_direction * raw_amount,
            description=input_entry_model.item_detail,
            is_aggregated=None,  # TODO(PAB1): implement aggregation entry identificaiton
        )
