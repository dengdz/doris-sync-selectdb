from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from core.data_migrate import migrate_table
from core.doris_client import DorisClient
from core.schema_sync import sync_schema
from core.selectdb_client import SelectDBClient
from core.task_manager import TaskManager
from utils.logger import get_logger


def print_config(config):
    env = config["migration"].get("env", "prod")
    env_display = "测试环境" if env == "test" else "正式环境"

    print("\n" + "=" * 60)
    print(f"当前环境: {env_display}")
    print("=" * 60)
    print("\n【Doris 配置】")
    print(f"  host: {config['doris']['host']}")
    print(f"  port: {config['doris']['port']}")
    print(f"  user: {config['doris']['user']}")

    print("\n【SelectDB 配置】")
    print(f"  host: {config['selectdb']['host']}")
    print(f"  port: {config['selectdb']['port']}")
    print(f"  user: {config['selectdb']['user']}")

    databases = config["database"]
    if isinstance(databases, str):
        databases = [db.strip() for db in databases.split(",")]
    print(f"\n【数据库】")
    print(f"  共 {len(databases)} 个: {', '.join(databases)}")

    print("\n【OSS 配置】")
    print(f"  bucket: {config['oss']['bucket']}")
    print(f"  endpoint: {config['oss']['endpoint']}")
    print(f"  region: {config['oss']['region']}")

    print("\n【迁移配置】")
    print(f"  env: {env}")
    print(f"  max_workers: {config['migration']['max_workers']}")
    print(f"  retry_times: {config['migration']['retry_times']}")
    print(f"  export_parallelism: {config['migration']['export_parallelism']}")
    print(f"  load_parallelism: {config['migration']['load_parallelism']}")
    print(f"  max_file_size: {config['migration']['max_file_size']}")
    buckets_count = config["migration"].get("buckets_count")
    print(f"  buckets_count: {buckets_count if buckets_count else '不修改(保持原值)'}")

    print("\n" + "=" * 60)
    print("按 Enter 键继续执行，Ctrl+C 退出程序...")
    print("=" * 60)

    try:
        input()
    except KeyboardInterrupt:
        print("\n用户取消执行")
        exit(0)


def migrate_database(doris, selectdb, db, oss, migration_config, task_manager, logger):
    env = migration_config.get("env", "prod")
    buckets_count = migration_config.get("buckets_count") if env == "test" else None
    sync_schema(doris, selectdb, db, buckets_count, logger)

    tables = doris.get_tables(db)

    total_count = len(tables)
    max_workers = migration_config["max_workers"]
    logger.info(f"[{db}] ========== 开始迁移 共{total_count}张表 并发数:{max_workers} ==========")

    finished_count = [0]

    pool = ThreadPoolExecutor(
        max_workers=max_workers
    )

    logger.info(f"线程池已启动")

    futures = []
    for table in tables:
        future = pool.submit(
            migrate_table,
            table,
            db,
            doris,
            selectdb,
            oss,
            migration_config,
            task_manager,
            total_count,
            finished_count,
            logger
        )
        futures.append(future)

    logger.info(f"[{db}] 所有迁移任务已提交，等待完成...")

    pool.shutdown(wait=True)

    logger.info(f"[{db}] ========== 迁移完成 ==========")


def main():
    config_path = Path("config.yaml")

    with config_path.open("r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    print_config(config)

    logger = get_logger()

    doris = DorisClient(config["doris"], logger)

    selectdb = SelectDBClient(config["selectdb"], logger)

    oss = config["oss"]

    task_manager = TaskManager()

    databases = config["database"]
    if isinstance(databases, str):
        databases = [db.strip() for db in databases.split(",")]

    total_dbs = len(databases)
    logger.info(f"========== 开始迁移 共{total_dbs}个数据库: {', '.join(databases)} ==========")

    for idx, db in enumerate(databases, 1):
        logger.info(f"========== 数据库 [{idx}/{total_dbs}] {db} ==========")
        migrate_database(doris, selectdb, db, oss, config["migration"], task_manager, logger)

    logger.info("========== 全部迁移完成 ==========")


if __name__ == "__main__":
    main()