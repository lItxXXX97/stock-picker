# coding=utf-8
"""
配置加载模块
支持从 tokens.py 或 yaml 文件读取配置
"""
import os
import sys
import yaml

# 添加配置目录到路径
config_dir = os.path.dirname(os.path.abspath(__file__))
if config_dir not in sys.path:
    sys.path.insert(0, config_dir)

# 尝试导入tokens配置
try:
    from tokens import (
        GM_TOKEN, 
        FEISHU_WEBHOOK_URL, 
        FEISHU_APP_ID, 
        FEISHU_APP_SECRET,
        ENABLE_PUSH,
        ENABLE_GM_DATA
    )
    TOKENS_AVAILABLE = True
except ImportError:
    GM_TOKEN = ""
    FEISHU_WEBHOOK_URL = ""
    FEISHU_APP_ID = ""
    FEISHU_APP_SECRET = ""
    ENABLE_PUSH = True
    ENABLE_GM_DATA = True
    TOKENS_AVAILABLE = False


def get_gm_token():
    """获取掘金Token"""
    return GM_TOKEN


def get_feishu_config():
    """获取飞书配置（优先使用tokens.py）"""
    config = {
        'webhook_url': FEISHU_WEBHOOK_URL,
        'app_id': FEISHU_APP_ID,
        'app_secret': FEISHU_APP_SECRET,
        'enabled': ENABLE_PUSH
    }
    
    # 如果tokens.py中没有配置，尝试从yaml读取
    if not config['webhook_url']:
        yaml_config = load_yaml_config('feishu_config.yaml')
        if yaml_config:
            feishu_cfg = yaml_config.get('feishu', {})
            config['webhook_url'] = feishu_cfg.get('webhook_url', '')
            config['app_id'] = feishu_cfg.get('app_id', '')
            config['app_secret'] = feishu_cfg.get('app_secret', '')
            config['enabled'] = feishu_cfg.get('enabled', True)
    
    return config


def load_yaml_config(filename):
    """加载YAML配置文件"""
    filepath = os.path.join(config_dir, filename)
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"加载配置文件失败 {filename}: {e}")
        return None


def is_push_enabled():
    """是否启用推送"""
    return ENABLE_PUSH


def is_gm_enabled():
    """是否启用掘金数据"""
    return ENABLE_GM_DATA


def check_config():
    """检查配置状态"""
    print("\n" + "="*50)
    print("配置检查")
    print("="*50)
    
    # 掘金Token
    gm_token = get_gm_token()
    if gm_token:
        print(f"✓ 掘金Token: 已配置 ({gm_token[:10]}...)")
    else:
        print("✗ 掘金Token: 未配置")
        print("  请在 config/tokens.py 中配置 GM_TOKEN")
    
    # 飞书配置
    feishu_cfg = get_feishu_config()
    if feishu_cfg['webhook_url']:
        print(f"✓ 飞书Webhook: 已配置")
    else:
        print("✗ 飞书Webhook: 未配置")
        print("  请在 config/tokens.py 中配置 FEISHU_WEBHOOK_URL")
    
    print("="*50)
    
    return bool(gm_token) and bool(feishu_cfg['webhook_url'])


if __name__ == '__main__':
    check_config()
