import sys
from pathlib import Path
from typing import Final, Iterable
import numpy as np
from sentence_transformers import SentenceTransformer
from torch import Tensor

project_root = str(Path(__file__).parent.parent.parent)
sys.path.append(project_root)
from src.enum.account import Account, ALL_ACTIVE_ACCOUNTS
from src.enum.category import CategoryInflow, CategoryOutflow
from src.config.config import FileConfig, PipelineConfig
from src.utils.filename_util import map_file_path
from src.utils.logger import logger, debug_log
from src.utils.file_io_util import read_csv, write_csv
from src.models.category_reference_entry_model import CategoryReferenceEntryModel
from src.models.transaction_entry_model import TransactionEntryModel
from src.utils.filename_util import get_year_month_key_from_file, is_file_ignored


EMBEDDING_THRESHOLD: Final = 0.50


class Categorizer():
    # Qwen model has 4B and 8B versions, but 0.6B is faster and uses less memory
    def __init__(self, sentence_transformer_model_name: str = "Qwen/Qwen3-Embedding-0.6B"):
        # Recommended on Hugging Face https://huggingface.co/Qwen/Qwen3-Embedding-8B:
        # Enabling flash_attention_2 for better acceleration and memory saving,
        # together with setting `padding_side` to "left":
        self.model = SentenceTransformer(
            sentence_transformer_model_name,
            # model_kwargs={"attn_implementation": "flash_attention_2", "device_map": "auto"},
            # tokenizer_kwargs={"padding_side": "left"},
        )

    def _build_category_reference_index(
        self,
        account_dir_name: str,
    ) -> tuple[list[CategoryReferenceEntryModel], np.ndarray] | None:
        """
        Load a labeled reference set in a CSV and encode it.
        The reference CSV must have columns: Description, Category
        """
        # Load file
        reference_data_dir = Path(FileConfig.CATEGORY_REFERENCE_DATA_DIR) / account_dir_name
        reference_files = list(reference_data_dir.glob("*.csv"))
        if not reference_files:
            logger.warning(f"No reference CSV files found in {reference_data_dir}")
            return None

        # Build reference
        logger.info(f"Building reference index from {len(reference_files)} files in {reference_data_dir}")
        reference_entries = [
            # NOTE: `Unknown` reference rows are intentionally kept for now. Since `Unknown` means manual input is needed,
            # and this information should be identified by the categorizer.
            # If later it makes more sense to filter them out, drop entries whose category equals `CategoryInflow.UNKNOWN.value`
            # or `CategoryOutflow.UNKNOWN.value` from this list comprehension before encoding. That shrinks the reference index:
            # rows whose best match was an `Unknown` row may then match the next-best labeled row (or stay `Unknown` if it falls
            # below the threshold). Rows whose best match is not `Unknown` are unaffected.
            entry
            for file in reference_files
            for entry in read_csv(file, CategoryReferenceEntryModel)
        ]
        descriptions = [entry.description for entry in reference_entries]
        embeddings: np.ndarray = self.model.encode(descriptions, show_progress_bar=False)

        return reference_entries, embeddings

    def _apply_embeddings(
        self,
        entries: list[TransactionEntryModel],
        reference_entries: list[CategoryReferenceEntryModel],
        reference_embeddings: np.ndarray | Tensor,
    ) -> list[TransactionEntryModel]:
        """
        For uncategorized rows, find the most similar reference entry.
        If similarity >= threshold, assign its category.
        """
        logger.info("Resolve category based on cosine similarties...")

        def get_uncategorized_entries(entries):
            return [
                entry for entry in entries
                if (not entry.category)
                or (entry.category.lower() in (CategoryInflow.UNKNOWN, CategoryOutflow.UNKNOWN))
            ]

        uncategorized_entries = get_uncategorized_entries(entries)

        if len(uncategorized_entries) == 0:
            logger.info("All rows categorized, no need to apply embedding")
            return entries

        uncategorized_entries_descriptions = [entry.description for entry in uncategorized_entries]
        uncategorized_description_embeddings = self.model.encode(
            uncategorized_entries_descriptions,
            show_progress_bar=False,
        )

        # Compute the cosine similarity between each uncategorized entry and all reference entries to resolve the category.
        # Given:
        # - uncategorized_description_embeddings has n elements,
        # - reference_embeddings has m elements,
        # Then:
        # - similarities has dimension: n (rows) * m (columns)
        similarities: Tensor = self.model.similarity(uncategorized_description_embeddings, reference_embeddings)

        best_scores: Tensor  # highest similarities for each row
        best_indices: Tensor  # indices of the reference document for the highest similarity
        best_scores, best_indices = similarities.max(axis=1)

        for i, record in enumerate(uncategorized_entries):
            score: Tensor = best_scores[i]
            if score >= EMBEDDING_THRESHOLD:
                best_idx = int(best_indices[i].item())
                record.category = reference_entries[best_idx].category
                record.category_by_categorizer = reference_entries[best_idx].category
                record.categorizer_confidence = round(float(score), 4)

        total = len(entries)
        # logger.info(f"Categorized before embedding: {total - uncategorized_mask.sum()}/{total}\n" +
        # f"Categorized after embeddings: {(~get_uncategorized_mask(df)).sum()}/{total}")
        logger.info(f"Categorized during embedding: {total - len(uncategorized_entries)}/{total}\n" +
                    f"{len(get_uncategorized_entries(entries))}/{total}")

        return entries  # maybe don't need to return, since we're mutating it

    def _map_standardized_to_categorized_file_path(self, standardized_file: Path) -> Path:
        categorized_file = map_file_path(
            standardized_file,
            FileConfig.STANDARDIZED_DATA_DIR,
            FileConfig.CATEGORIZED_DATA_DIR)
        return categorized_file

    def _categorize_file(
            self, file_path: Path | str, ref_entries: list[CategoryReferenceEntryModel], ref_embeddings: np.ndarray
    ) -> list[TransactionEntryModel]:
        """
        Reads reference data, and matches the description of uncategorized entries to the
        reference data based on embedding similarity to categorize the uncategorized entries.

        :param file_path: Path to the standardized data CSV file to be categorized. E.g. .data/standardized/.alipay/ALIPAY(202602).csv
        """
        if isinstance(file_path, str):
            file_path = Path(file_path)

        if isinstance(file_path, Path):
            entries: list[TransactionEntryModel] = read_csv(file_path, TransactionEntryModel)
        else:
            raise TypeError(f"Input must be one of these types: str, Path. Actual: {type(file_path)}")

        # Categorize based on embedding similarity based on labeled data
        logger.info(f"Applying embedding similarity to {file_path}...")
        self._apply_embeddings(entries, ref_entries, ref_embeddings)

        return entries

    def process_standardized_files(
        self,
        standardized_file_dir: str = FileConfig.STANDARDIZED_DATA_DIR,
        accounts: Iterable[Account] = ALL_ACTIVE_ACCOUNTS,
    ) -> None:
        """Read the standardized files, and categorize all using LLM."""
        for account in accounts:
            reference = self._build_category_reference_index(account.dir_name)

            if reference is None:
                logger.warning(
                    f"No reference for account {account}, skipping categorization, simply copy files to categorized directory.")

            # TODO(CG3): save the reference embeddings to a file so that we don't have to re-encode every time

            standardized_dir = Path(standardized_file_dir) / account.dir_name
            standardized_file_paths = standardized_dir.rglob("*.csv")
            for standardized_file_path in standardized_file_paths:
                if is_file_ignored(standardized_file_path) or not PipelineConfig.is_allowed_year_month(
                        get_year_month_key_from_file(standardized_file_path)):
                    continue

                # Generate the data for categorized-file; if no category reference found,
                # simply copy the standardized-file
                if reference:
                    reference_entries, reference_embeddings = reference
                    entries = (self._categorize_file(standardized_file_path, reference_entries, reference_embeddings))
                else:
                    # df = pd.read_csv(standardized_file_path, keep_default_na=False)
                    entries = read_csv(standardized_file_path, TransactionEntryModel)

                # Write categorized result to file
                categorized_file_path = self._map_standardized_to_categorized_file_path(standardized_file_path)
                # df.to_csv(categorized_file_path, index=False, encoding="utf-8", mode="w")
                write_csv(categorized_file_path, entries)
