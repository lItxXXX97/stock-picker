# coding=utf-8
"""
统一Token配置管理
在此文件中配置所有API Token
"""

# ==================== 掘金量化平台配置 ====================
GM_TOKEN = "68b7f50a8ea251944e96b58afef7693aa8d3b96c"  # 填入你的掘金Token，例如: "your_gm_token_here"

# ==================== 飞书配置 ====================
FEISHU_WEBHOOK_URL = "https://open.feishu.cn/open-apis/bot/v2/hook/c11cda84-fe0a-42b9-b75f-57c4a46432d2"  # 飞书机器人Webhook地址，例如: "https://open.feishu.cn/open-apis/bot/v2/hook/xxxxx"
FEISHU_APP_ID = "cli_a91ed5e6fca1dcee"       # 飞书应用ID（可选）
FEISHU_APP_SECRET = "l87XxpNqIPC5Z3lC7ERa9bk5b4XR72ej"   # 飞书应用密钥（可选）

# ==================== 其他配置 ====================
# 是否启用推送
ENABLE_PUSH = True

# 是否启用掘金数据
ENABLE_GM_DATA = True

# ==================== 使用说明 ====================
"""
【掘金Token获取方式】
1. 访问 https://www.myquant.cn/
2. 注册并登录
3. 进入「个人中心」→「API Token」
4. 复制Token填入上方 GM_TOKEN

【飞书Webhook获取方式】
1. 访问 https://open.feishu.cn/
2. 创建企业自建应用
3. 在群组中添加该应用为机器人
4. 获取Webhook地址填入上方 FEISHU_WEBHOOK_URL

【配置示例】
GM_TOKEN = "abc123def456..."
FEISHU_WEBHOOK_URL = "https://open.feishu.cn/open-apis/bot/v2/hook/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
"""
