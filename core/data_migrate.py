import time

from utils.logger import log_exception


def wait_export(doris, db, table, label, logger):
    while True:

        result = doris.check_export(db, label)

        if result is None:
            time.sleep(5)
            continue

        state = result["state"]
        error_msg = result.get("error_msg", "")

        if state == "FINISHED":
            return True

        if state == "CANCELLED":
            raise Exception(f"导出失败: {error_msg}")

        logger.info(f"[{db}] 导出中 {table} 状态:{state}")

        time.sleep(5)


def migrate_table(
        table,
        db,
        doris,
        selectdb,
        oss,
        config,
        task_manager,
        total_count,
        finished_count,
        logger
):
    if task_manager.is_finished(db, table):
        logger.info(f"[{db}] 跳过 {table} (已完成)")

        return

    retry = 0

    while retry < config["retry_times"]:

        try:

            logger.info(f"[{db}] 开始导出 {table}")

            label = doris.export_table(
                db,
                table,
                oss,
                config["export_parallelism"],
                config["max_file_size"]
            )

            wait_export(doris, db, table, label, logger)

            logger.info(f"[{db}] 导出完成 {table}")

            logger.info(f"[{db}] 开始加载 {table}")

            load_label = selectdb.load_data(db, table, oss, config.get("load_parallelism", 10))

            logger.info(f"[{db}] 加载完成 {table}")

            task_manager.mark_finished(db, table)

            current_finished = finished_count[0] + 1
            finished_count[0] = current_finished

            logger.info(f"[{db}] [{current_finished}/{total_count}] 迁移完成 {table}")

            return

        except Exception as e:

            retry += 1

            log_exception(logger, f"[{db}] {table} 重试第{retry}次", e)

    raise Exception(f"[{db}] 表迁移失败 {table}")