# Doris to SelectDB 数据迁移工具

将 Doris 数据库数据迁移到 SelectDB 的工具。

## 功能特性

- 支持多数据库批量迁移
- 自动同步表结构
- 并发迁移提高效率
- 断点续传，支持重试
- 详细进度日志

## 环境要求

- Python 3.8+
- pymysql

## 安装

```bash
pip install -r requirements.txt
```

## 配置说明

编辑 `config.yaml` 文件：

```yaml
doris:
  host: doris_host
  port: 9030
  user: root
  password: xxx

selectdb:
  host: selectdb_host
  port: 9030
  user: admin
  password: xxx

database: db1, db2, db3

oss:
  bucket: your-bucket
  endpoint: oss-cn-hangzhou-internal.aliyuncs.com
  region: oss-cn-hangzhou
  access_key: xxx
  secret_key: xxx

migration:
  env: test                    # test=测试环境, prod=正式环境
  max_workers: 5               # 并发线程数
  retry_times: 3               # 重试次数
  export_parallelism: 10       # 导出并行度
  load_parallelism: 10         # 加载并行度
  max_file_size: 1024MB        # 导出文件最大大小
  buckets_count: 1             # 测试环境BUCKETS数，正式环境不生效
```

### 配置项说明

| 配置项 | 说明 |
|--------|------|
| `env` | 环境标识：`test`=测试环境，`prod`=正式环境 |
| `max_workers` | 同时迁移的表数量 |
| `retry_times` | 每张表失败后重试次数 |
| `export_parallelism` | Doris EXPORT 任务并行度 |
| `load_parallelism` | SelectDB LOAD 任务并行度 |
| `max_file_size` | 单个导出文件最大大小 |
| `buckets_count` | 测试环境下修改表 BUCKETS 数，正式环境不生效 |

## 运行

```bash
python main.py
```

启动后会显示配置确认界面，按 Enter 继续，Ctrl+C 退出。

## 迁移流程

1. 同步表结构到 SelectDB
2. 从 Doris 导出数据到 OSS
3. 从 OSS 加载数据到 SelectDB
4. 记录迁移状态，支持断点续传

## 状态文件

`migration_status.json` 记录已完成的表：

```json
{
  "db1": {
    "table1": "FINISHED",
    "table2": "FINISHED"
  },
  "db2": {
    "table1": "FINISHED"
  }
}
```

## 注意事项

- 确保 Doris 和 SelectDB 网络连通
- 确保 OSS 配置正确，Doris 和 SelectDB 都能访问
- 测试环境会自动将 BUCKETS 改为 1，正式环境保持原值
- 如需重新迁移某张表，删除 `migration_status.json` 中对应记录即可