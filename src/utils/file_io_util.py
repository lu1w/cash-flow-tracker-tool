import csv
from pathlib import Path
from pydantic import BaseModel
from collections.abc import Iterable
from src.utils.logger import logger


def read_csv[T: BaseModel](file_path: Path, model_cls: type[T], encoding="utf-8") -> list[T]:
    try:
        with open(file_path, mode="r", newline="", encoding=encoding) as f:
            reader = csv.DictReader(f)
            return [model_cls.model_validate(row) for row in reader]
    except Exception:
        logger.exception(f"Failed to read CSV {file_path} as model {model_cls}.")
        raise


# Using Iterable instead of list to make the input as generic as possible
def write_csv[T: BaseModel](file_path: Path, entries: Iterable[T]):
    """Write CSV of `entries` to `file_path`. Create the directory of `file_path` if not yet exists."""
    if not entries:
        return

    try:
        entries_iterator = iter(entries)
        first_entry = next(entries_iterator)

        fieldnames = list(
            field.alias or name
            for name, field in type(first_entry).model_fields.items()
        )

        file_path.parent.mkdir(parents=True, exist_ok=True)

        # newline="" leaves the line-ending return as-is; \r\n stays \r\n, and \n as \n
        with open(file_path, mode="w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)

            # Write the header row (id, name, price, is_available)
            writer.writeheader()

            # .model_dump() converts the Pydantic object into a clean Python dict
            writer.writerow(first_entry.model_dump(by_alias=True))
            for entry in entries_iterator:
                writer.writerow(entry.model_dump(by_alias=True))
    except Exception:
        logger.exception(f"Failed to write CSV {file_path} from entry models.")
        raise
