from enum import Enum, StrEnum, auto


class Category(StrEnum):
    @property
    def value(self):  # NOTE: pydantic model matches enum by value by default, thus using the .value as the reference
        name = self._name_.replace('_AND_', '_&_')
        return ' '.join(name.title().split('_'))
    pass


class CategoryInflow(Category):
    UNKNOWN = auto()
    TRANSACTION = auto()
    SALARY = auto()
    GIFT = auto()
    INTEREST = auto()
    CASH_REBATE = auto()
    PART_TIME_JOB = auto()
    REFUND = auto()  # means there should be human intervene to revert the original expenditure


class CategoryOutflow(Category):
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
    assert CategoryOutflow.UNKNOWN == "unknown"
    print(repr(CategoryOutflow.TAX))
    assert CategoryOutflow.TAX == "tax"
    assert CategoryOutflow.CLOTHING_AND_ACCESSORIES == "clothing_and_accessories"
    assert CategoryOutflow.ENTERTAINMENT.name == "ENTERTAINMENT"
    assert CategoryOutflow.CLOTHING_AND_ACCESSORIES.name == "CLOTHING_AND_ACCESSORIES"
    assert CategoryOutflow.GOVERNMENT_SERVICE.value == "Government Service"
    assert CategoryOutflow.PERSONAL_GROWTH.value == "Personal Growth"
