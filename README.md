# 每日选股推送系统

自动化的股票选股系统，每天收盘后分析板块趋势，从强势板块中选出优质股票，推送到飞书。

## 功能特点

- 📊 板块分析 - 基于东方财富行业板块数据分析板块趋势
- 📈 多因子选股 - 使用趋势、动量、成交量等技术指标
- 🔔 飞书推送 - 每日自动推送到飞书
- 🤖 GitHub Actions - 支持云端自动运行

## 本地运行

```bash
# 安装依赖
pip install akshare pandas pyyaml requests schedule

# 运行分析
python run_daily.py --mode analysis

# 推送飞书
python run_daily.py --mode push
```

## 云端运行（GitHub Actions）

1. 将代码推送到GitHub仓库
2. 在仓库设置中添加Secrets:
   - `FEISHU_WEBHOOK` - 飞书Webhook地址
3. 每天16:00自动运行

## 配置说明

- `config/config.yaml` - 主配置文件
- `config/feishu_config.yaml` - 飞书配置

## 定时任务（本地）

```bash
python scheduler.py
```

## 依赖

- akshare
- pandas
- pyyaml
- requests
- schedule
