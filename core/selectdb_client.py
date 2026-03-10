import threading
import time

import pymysql

from utils.logger import log_exception


class SelectDBClient:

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

    def create_table(self, db, create_sql):
        conn = self._get_conn()
        cursor = conn.cursor()

        try:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db}")
            cursor.execute(f"USE {db}")
            cursor.execute(create_sql)
            conn.commit()
            cursor.close()
        except Exception as e:
            if self.logger:
                log_exception(self.logger, f"[{db}] 创建表失败", e)
            conn = self._reconnect()
            cursor = conn.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db}")
            cursor.execute(f"USE {db}")
            cursor.execute(create_sql)
            conn.commit()
            cursor.close()

    def load_data(self, db, table, oss, load_parallelism=10):
        label = f"load_{table}_{int(time.time() * 1000)}"

        sql = f"""
        LOAD LABEL {db}.{label}
        (
            DATA INFILE("s3://{oss['bucket']}/dorissyncselectdb/{db}/{table}/*")
            INTO TABLE {table}
            FORMAT AS ORC
        )
        WITH S3
        (
            "AWS_PROVIDER"="OSS",
            "AWS_REGION"="{oss['region']}",
            "AWS_ENDPOINT"="{oss['endpoint']}",
            "AWS_ACCESS_KEY"="{oss['access_key']}",
            "AWS_SECRET_KEY"="{oss['secret_key']}"
        )
        PROPERTIES
        (
            "timeout"="7200",
            "exec_mem_limit"="2147483648",
            "load_parallelism"="{load_parallelism}"
        )
        """

        conn = self._get_conn()
        cursor = conn.cursor()

        try:
            cursor.execute(f"USE {db}")
            cursor.execute(sql)
            cursor.close()
            return label
        except Exception as e:
            if self.logger:
                log_exception(self.logger, f"[{db}] 加载数据失败 {table}", e)
            conn = self._reconnect()
            cursor = conn.cursor()
            cursor.execute(f"USE {db}")
            cursor.execute(sql)
            cursor.close()
            return label