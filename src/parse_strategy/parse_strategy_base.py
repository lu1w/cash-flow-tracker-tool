import csv
import sys
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, ClassVar, override

# Support import from project root
project_root = str(Path(__file__).parent.parent.parent)
sys.path.append(project_root)
from src.config.config import FileConfig
from src.enum.account import Account
from src.enum.currency import Currency
from src.models.input_model import InputEntryBaseModel
from src.models.transaction_entry_model import TransactionEntryModel
from src.utils.logger import debug_log, logger

# InputEntryModelT = TypeVar("InputEntryModelT", bound=InputEntryBaseModel)


class PreparseStrategyBase[InputEntryModelT: InputEntryBaseModel](ABC):
    """Abstract class that will be inherit by preparse strategies.
    The child class need to at least implement `load_data()` and `get_output_file_path()`.
    """

    # to be replaced
    account = Account.UNKNOWN

    encoding = "utf-8"
    file_extension = "csv"
    num_skip_rows = 0

    # optional config
    # require_data_type_validation = True

    @classmethod
    @abstractmethod
    def load_data(cls, file_path: Path) -> list[InputEntryModelT]:
        """Read data from input file."""

    @classmethod
    def get_input_data_dir_path(cls) -> Path:
        return Path(f"{FileConfig.INPUT_DATA_DIR}/{cls.account.dir_name}-raw")

    @classmethod
    @abstractmethod
    def get_output_file_path(cls, filename: str) -> Path:
        pass


class ParseStrategyBase[InputEntryModelT: InputEntryBaseModel](PreparseStrategyBase):
    """Abstract class that will be inherit by preparse strategies.
    The child class need to at least implement `load_data()` and `parse_entry()`.
    """

    currency: ClassVar[Currency] = Currency.UNKNOWN
    ignored_columns: ClassVar[set] = set()

    @classmethod
    @abstractmethod
    def parse_entry(
        cls,
        input_entry_model: InputEntryModelT,
    ) -> TransactionEntryModel:
        pass

    @classmethod
    def _load_csv(
        cls,
        file_path: Path,
        encoding: str | None = None,
    ) -> list[dict[str, Any]]:
        if encoding is None:
            encoding = cls.encoding

        with open(file_path, mode="r", encoding=encoding, newline="") as f:
            # Skip the required number of rows manually
            for _ in range(cls.num_skip_rows):
                next(f, None)

            # Parse the remaining rows into a dictionary and strip any leading/trailing whitespaces
            reader = csv.DictReader(f)
            if reader.fieldnames:
                reader.fieldnames = [field.strip() for field in reader.fieldnames]

            # Build the list of rows, skipping unuseful columns
            parsed_data = [{k: v for k, v in row.items() if k not in cls.ignored_columns} for row in reader]
            logger.info(
                f"Data ({len(parsed_data)} rows, encoding {cls.encoding}) loaded successfully from file {file_path}"
            )
            return parsed_data

    @override
    @classmethod
    def get_input_data_dir_path(cls) -> Path:
        return Path(f"{FileConfig.INPUT_DATA_DIR}/{cls.account.dir_name}")

    @override
    @classmethod
    def get_output_file_path(cls, filename: str) -> Path:
        standardized_dir_path = Path(f"{FileConfig.STANDARDIZED_DATA_DIR}/{cls.account.dir_name}")
        return standardized_dir_path / filename


if __name__ == "__main__":
    from pprint import pprint

    pprint(ParseStrategyBase.__dict__)
