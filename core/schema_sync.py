import re

from utils.logger import log_exception


def sync_schema(doris, selectdb, db, buckets_count, logger):
    tables = doris.get_tables(db)

    total = len(tables)
    logger.info(f"[{db}] ========== 同步表结构 共{total}张表 ==========")

    for idx, table in enumerate(tables, 1):
        try:
            logger.info(f"[{db}] [{idx}/{total}] 同步 {table}")

            sql = doris.get_create_table(db, table)

            logger.info(f"[{db}] 表 {table} 结构已获取")

            sql = sql.replace(
                f"CREATE TABLE `{table}`",
                f"CREATE TABLE IF NOT EXISTS `{table}`"
            )

            if buckets_count:
                sql = re.sub(r'BUCKETS\s+\d+', f'BUCKETS {buckets_count}', sql)

            selectdb.create_table(db, sql)

            logger.info(f"[{db}] 表 {table} 结构已同步")

        except Exception as e:
            log_exception(logger, f"[{db}] [{idx}/{total}] 同步失败 {table}", e)
            raise

    logger.info(f"[{db}] ========== 表结构同步完成 ==========")