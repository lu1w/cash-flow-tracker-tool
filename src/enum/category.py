from enum import StrEnum, auto


class Category(StrEnum):
    UNKNOWN = auto()

    # Both inflow and outflow
    TRANSFER = auto()  # moving money from one account to another, including exchanging currency
    GIFT = auto()

    # Inflow only
    SALARY = auto()
    INTEREST = auto()
    CASH_REBATE = auto()
    PART_TIME = auto()
    REFUND = (
        auto()
    )  # there should be human intervene to revert the original expenditure, or handle it automatically in TODO(PAB2)?

    # Outflow only
    TAX = auto()
    BILL = auto()
    GOVERNMENT_SERVICE = auto()

    HOUSING = auto()
    TRANSPORTATION = auto()
    TELECOMMUNICATION = auto()
    DELIVERY = auto()

    LIVING = auto()
    FOOD = auto()
    ELECTRONICS = auto()

    PERSONAL_GROWTH = auto()
    CAREER = auto()
    HEALTH = auto()
    FITNESS = auto()

    HOBBIES = auto()
    STATIONERY = auto()
    CLOTHING_AND_ACCESSORIES = auto()
    BEAUTY = auto()
    ENTERTAINMENT = auto()

    @property
    def value(
        self,
    ):  # NOTE: pydantic model matches enum by value by default, thus using the value property as the string in CSV
        name = self._name_.replace("_AND_", "_&_")
        return " ".join(name.title().split("_"))


class CategoryDeprecated(StrEnum):
    @property
    def value(self):  # NOTE: pydantic model matches enum by value by default, thus using the .value as the reference
        name = self._name_.replace("_AND_", "_&_")
        return " ".join(name.title().split("_"))


class CategoryInflowDeprecated(CategoryDeprecated):
    UNKNOWN = auto()
    TRANSACTION = auto()
    SALARY = auto()
    GIFT = auto()
    INTEREST = auto()
    CASH_REBATE = auto()
    PART_TIME_JOB = auto()
    REFUND = auto()  # means there should be human intervene to revert the original expenditure


class CategoryOutflowDeprecated(CategoryDeprecated):
    UNKNOWN = auto()

    TRANSACTION = auto()

    HOUSING = auto()
    BILL = auto()
    TRANSPORTATION = auto()
    TELECOMMUNICATION = auto()
    DELIVERY = auto()

    GOVERNMENT_SERVICE = auto()
    TAX = auto()
    LIVING = auto()
    HEALTH = auto()

    PERSONAL_GROWTH = auto()
    CAREER = auto()
    HOBBIES = auto()

    FITNESS = auto()
    FOOD = auto()
    ELECTRONICS = auto()
    STATIONERY = auto()
    CLOTHING_AND_ACCESSORIES = auto()
    BEAUTY = auto()
    ENTERTAINMENT = auto()

    GIFT = auto()

    def __repr__(self):
        return super().__repr__()


if __name__ == "__main__":
    assert CategoryOutflowDeprecated.UNKNOWN == "unknown"
    print(repr(CategoryOutflowDeprecated.TAX))
    assert CategoryOutflowDeprecated.TAX == "tax"
    assert CategoryOutflowDeprecated.CLOTHING_AND_ACCESSORIES == "clothing_and_accessories"
    assert CategoryOutflowDeprecated.ENTERTAINMENT.name == "ENTERTAINMENT"
    assert CategoryOutflowDeprecated.CLOTHING_AND_ACCESSORIES.name == "CLOTHING_AND_ACCESSORIES"
    assert CategoryOutflowDeprecated.GOVERNMENT_SERVICE.value == "Government Service"
    assert CategoryOutflowDeprecated.PERSONAL_GROWTH.value == "Personal Growth"
