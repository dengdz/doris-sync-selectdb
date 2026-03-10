import threading
import time

import pymysql

from utils.logger import log_exception


class DorisClient:

    def __init__(self, conf, logger=None):

        self.conf = conf

        self._local = threading.local()

        self.logger = logger

    def _get_conn(self):

        if not hasattr(self._local, 'conn') or self._local.conn is None:

            self._local.conn = pymysql.connect(**self.conf)

        return self._local.conn

    def _reconnect(self):

        self._local.conn = None

        return self._get_conn()

    def get_tables(self, db):

        conn = self._get_conn()

        cursor = conn.cursor()

        try:

            cursor.execute(f"SHOW TABLES FROM {db}")

            tables = [x[0] for x in cursor.fetchall()]

            cursor.close()

            return tables

        except Exception as e:

            if self.logger:
                log_exception(self.logger, f"获取表列表失败 db={db}", e)

            conn = self._reconnect()

            cursor = conn.cursor()

            cursor.execute(f"SHOW TABLES FROM {db}")

            tables = [x[0] for x in cursor.fetchall()]

            cursor.close()

            return tables

    def get_create_table(self, db, table):

        conn = self._get_conn()

        cursor = conn.cursor()

        try:

            cursor.execute(f"SHOW CREATE TABLE {db}.{table}")

            sql = cursor.fetchone()[1]

            cursor.close()

            return sql

        except Exception as e:

            if self.logger:
                log_exception(self.logger, f"获取建表语句失败 {db}.{table}", e)

            conn = self._reconnect()

            cursor = conn.cursor()

            cursor.execute(f"SHOW CREATE TABLE {db}.{table}")

            sql = cursor.fetchone()[1]

            cursor.close()

            return sql

    def export_table(self, db, table, oss_conf, parallelism, max_file_size):

        label = f"export_{table}_{int(time.time() * 1000)}"

        sql = f"""
        EXPORT TABLE {db}.{table}
        TO "s3://{oss_conf['bucket']}/dorissyncselectdb/{db}/{table}/"
        PROPERTIES
        (
            "label"="{label}",
            "format"="orc",
            "parallelism"="{parallelism}",
            "max_file_size"="{max_file_size}"
        )
        WITH S3
        (
            "s3.endpoint"="{oss_conf['endpoint']}",
            "s3.region"="{oss_conf['region']}",
            "s3.access_key"="{oss_conf['access_key']}",
            "s3.secret_key"="{oss_conf['secret_key']}"
        )
        """

        conn = self._get_conn()

        cursor = conn.cursor()

        try:

            cursor.execute(sql)

            cursor.close()

            return label

        except Exception as e:

            if self.logger:
                log_exception(self.logger, f"导出表失败 {db}.{table} label={label}", e)

            conn = self._reconnect()

            cursor = conn.cursor()

            cursor.execute(sql)

            cursor.close()

            return label

    def check_export(self, db, label):

        conn = self._get_conn()

        cursor = conn.cursor()

        try:

            cursor.execute(f"USE {db}")

            cursor.execute("SHOW EXPORT")

            rows = cursor.fetchall()

            cursor.close()

            for r in rows:

                if r[1] == label:

                    return {"state": r[2], "error_msg": r[10] if len(r) > 10 else ""}

            return None

        except Exception as e:

            if self.logger:
                log_exception(self.logger, f"检查导出状态失败 db={db} label={label}", e)

            conn = self._reconnect()

            cursor = conn.cursor()

            cursor.execute(f"USE {db}")

            cursor.execute("SHOW EXPORT")

            rows = cursor.fetchall()

            cursor.close()

            for r in rows:

                if r[1] == label:

                    return {"state": r[2], "error_msg": r[10] if len(r) > 10 else ""}

            return None