# coding=utf-8
"""
配置检查和测试脚本
运行此脚本检查Token配置是否正确
"""
import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.config_loader import check_config, get_gm_token, get_feishu_config


def test_feishu_push():
    """测试飞书推送"""
    print("\n" + "="*50)
    print("测试飞书推送")
    print("="*50)
    
    feishu_cfg = get_feishu_config()
    
    if not feishu_cfg.get('webhook_url'):
        print("✗ 飞书Webhook未配置，跳过测试")
        return False
    
    try:
        from push.feishu_bot import FeishuBot
        bot = FeishuBot()
        
        # 发送测试消息
        success = bot.send_text("📊 选股系统测试消息\n\n配置成功！系统运行正常。")
        
        if success:
            print("✓ 飞书推送测试成功")
            return True
        else:
            print("✗ 飞书推送测试失败")
            return False
            
    except Exception as e:
        print(f"✗ 飞书推送测试异常: {e}")
        return False


def test_gm_data():
    """测试掘金数据获取"""
    print("\n" + "="*50)
    print("测试掘金数据获取")
    print("="*50)
    
    gm_token = get_gm_token()
    
    if not gm_token:
        print("✗ 掘金Token未配置，跳过测试")
        return False
    
    try:
        from gm.api import set_token, history_n
        set_token(gm_token)
        
        # 测试获取数据
        bars = history_n(
            symbol='SZSE.300750',  # 宁德时代
            frequency='1d',
            count=5,
            fields='close',
            fill_missing='Last',
            adjust=0
        )
        
        if bars is not None and len(bars) > 0:
            print(f"✓ 掘金数据获取成功，获取到 {len(bars)} 条数据")
            print(f"  最新收盘价: {bars[-1]['close']:.2f}")
            return True
        else:
            print("✗ 掘金数据获取失败：返回数据为空")
            return False
            
    except ImportError:
        print("✗ 掘金SDK未安装")
        print("  请运行: pip install gm")
        return False
    except Exception as e:
        print(f"✗ 掘金数据获取异常: {e}")
        return False


def main():
    """主函数"""
    print("\n" + "="*50)
    print("选股系统配置检查")
    print("="*50)
    
    # 检查配置文件
    config_ok = check_config()
    
    # 测试飞书推送
    feishu_ok = test_feishu_push()
    
    # 测试掘金数据
    gm_ok = test_gm_data()
    
    # 汇总结果
    print("\n" + "="*50)
    print("检查结果汇总")
    print("="*50)
    
    results = {
        "配置文件": config_ok,
        "飞书推送": feishu_ok,
        "掘金数据": gm_ok
    }
    
    for name, status in results.items():
        status_str = "✓ 通过" if status else "✗ 失败"
        print(f"  {name}: {status_str}")
    
    all_ok = all(results.values())
    
    if all_ok:
        print("\n🎉 所有检查通过！系统可以正常运行。")
    else:
        print("\n⚠️ 部分检查未通过，请根据提示配置。")
        print("\n配置方法：")
        print("  1. 编辑 config/tokens.py")
        print("  2. 填入 GM_TOKEN 和 FEISHU_WEBHOOK_URL")
        print("  3. 重新运行此脚本验证")
    
    return all_ok


if __name__ == '__main__':
    main()
