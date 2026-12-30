import sys
from pathlib import Path

if __name__ == "__main__":
    # Support import from project root
    project_root = str(Path(__file__).parent.parent)
    sys.path.append(project_root)

from src.categorizer.categorizer import Categorizer
from src.combiner.combiner import merge_by_month
from src.parse_strategy.alipay_parse_strategy import AlipayParseStrategy
from src.parse_strategy.hsbc_parse_strategy import HsbcParseStrategy
from src.parse_strategy.wechat_parse_strategy import WechatParseStrategy, WechatPreparseStrategy
from src.parser.parser import Parser, Preparser
from src.utils.logger import logger


def main():
    print("Welcome to cashflow tracker tool!")

    # 1. preparse file if needed
    for strategy in [
        WechatPreparseStrategy,
    ]:
        preparser = Preparser(strategy)
        preparser.execute()

    # 2. parse files
    for strategy in [
        AlipayParseStrategy,
        WechatParseStrategy,
        HsbcParseStrategy,
    ]:
        parser = Parser(strategy)
        parser.execute()

    # 3. Resolve categories
    categorizer = Categorizer()

    # from src.enum.account import Account
    # accounts_for_testing = (Account.ALIPAY,)
    categorizer.process_standardized_files()

    sys.exit()

    # 4. Merge entries from accounts
    merge_by_month()

    # 4b. Generate yearly file?


if __name__ == "__main__":
    main()
