# coding=utf-8
"""
飞书机器人推送模块
核心功能：发送选股报告和交易信号到飞书
"""
import os
import sys
import json
import yaml
import requests
from datetime import datetime
from typing import Dict, List, Optional

# 添加配置目录到路径
config_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config')
if config_dir not in sys.path:
    sys.path.insert(0, config_dir)

try:
    from config_loader import get_feishu_config
    CONFIG_LOADER_AVAILABLE = True
except ImportError:
    CONFIG_LOADER_AVAILABLE = False


class FeishuBot:
    """飞书机器人"""
    
    def __init__(self, config_path=None):
        """
        初始化飞书机器人
        
        Args:
            config_path: 配置文件路径（可选，优先使用tokens.py）
        """
        self.config = self._load_config(config_path)
        self.webhook_url = self.config.get('webhook_url', '')
        self.enabled = self.config.get('enabled', True)
        
    def _load_config(self, config_path):
        """加载配置（优先使用tokens.py）"""
        # 首先尝试从config_loader获取
        if CONFIG_LOADER_AVAILABLE:
            config = get_feishu_config()
            if config.get('webhook_url'):
                return config
        
        # 其次从yaml文件读取
        if config_path is None:
            config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
                                       'config', 'feishu_config.yaml')
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f).get('feishu', {})
        except Exception as e:
            print(f"加载飞书配置失败: {e}")
            return {}
    
    def send_message(self, content: Dict) -> bool:
        """
        发送消息到飞书
        
        Args:
            content: 消息内容
        
        Returns:
            bool: 是否发送成功
        """
        if not self.enabled or not self.webhook_url:
            print("飞书推送未启用或未配置webhook_url")
            return False
        
        try:
            response = requests.post(
                self.webhook_url,
                json=content,
                headers={'Content-Type': 'application/json'},
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('code') == 0:
                    return True
                else:
                    print(f"飞书推送失败: {result}")
                    return False
            else:
                print(f"飞书推送失败: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            print(f"飞书推送异常: {e}")
            return False
    
    def send_text(self, text: str) -> bool:
        """
        发送文本消息
        
        Args:
            text: 文本内容
        
        Returns:
            bool: 是否成功
        """
        content = {
            "msg_type": "text",
            "content": {
                "text": text
            }
        }
        return self.send_message(content)
    
    def send_card(self, title: str, elements: List[Dict], template: str = "blue") -> bool:
        """
        发送消息卡片
        
        Args:
            title: 卡片标题
            elements: 卡片元素列表
            template: 卡片颜色模板
        
        Returns:
            bool: 是否成功
        """
        content = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {
                        "content": title,
                        "tag": "plain_text"
                    },
                    "template": template
                },
                "elements": elements
            }
        }
        return self.send_message(content)
    
    def send_morning_report(self, report: Dict) -> bool:
        """
        发送早报（美化版）
        
        Args:
            report: 选股报告
        
        Returns:
            bool: 是否成功
        """
        date_str = datetime.now().strftime('%Y-%m-%d')
        
        elements = []
        
        summary = report.get('summary', {})
        sector_analysis = report.get('sector_analysis', {})
        stock_selection = report.get('stock_selection', {})
        market_state = report.get('market_state', {})
        
        # 标题和概览
        elements.append({
            "tag": "div",
            "text": {
                "content": f"📊 **每日选股早报** | {date_str}",
                "tag": "lark_md"
            },
            "text_align": "center",
            "text_color": "blue"
        })
        
        elements.append({"tag": "hr"})
        
        # 大盘状态
        if market_state:
            state = market_state.get('state', '未知')
            signal = market_state.get('signal', '观望')
            change = market_state.get('index_change', 0)
            score = market_state.get('score', 0)
            
            if score >= 65:
                status_icon = "🟢"
                status_text = "强势上涨"
            elif score >= 45:
                status_icon = "🟡"
                status_text = "震荡整理"
            else:
                status_icon = "🔴"
                status_text = "走势较弱"
            
            market_text = (
                f"**📈 大盘状态**\n\n"
                f"{status_icon} {state} · {signal}\n"
                f"今日涨跌: **{change:+.2f}%**\n"
                f"市场评分: {score}/100"
            )
            
            elements.append({
                "tag": "div",
                "text": {
                    "content": market_text,
                    "tag": "lark_md"
                }
            })
        
        # 概览统计
        buy_count = len(report.get('buy_signals', []))
        watch_count = len(report.get('watch_signals', []))
        
        summary_text = (
            f"**📊 今日概览**\n\n"
            f"🟢 买入信号: **{buy_count}** 只\n"
            f"🟡 趋势预备队: **{watch_count}** 只"
        )
        
        elements.append({
            "tag": "div",
            "text": {
                "content": summary_text,
                "tag": "lark_md"
            }
        })
        
        elements.append({"tag": "hr"})
        
        # 强势板块
        strong_sectors = sector_analysis.get('strong_sectors', [])
        if strong_sectors:
            sector_text = "**🔥 强势板块 TOP 8**\n\n"
            for s in strong_sectors[:8]:
                name = s.get('sector_name', '')[:12]
                score = s.get('score', 0)
                sector_text += f"• {name} · {score}分\n"
            
            elements.append({
                "tag": "div",
                "text": {
                    "content": sector_text,
                    "tag": "lark_md"
                }
            })
        
        # 趋势向上板块
        uptrend_sectors = sector_analysis.get('uptrend_sectors', [])
        if uptrend_sectors:
            sector_text = "**🟠 趋势向上板块 TOP 8**\n\n"
            for s in uptrend_sectors[:8]:
                name = s.get('sector_name', '')[:12]
                score = s.get('score', 0)
                sector_text += f"• {name} · {score}分\n"
            
            elements.append({
                "tag": "div",
                "text": {
                    "content": sector_text,
                    "tag": "lark_md"
                }
            })
        
        elements.append({"tag": "hr"})
        
        # 买入信号
        buy_signals = report.get('buy_signals', [])
        
        if buy_signals:
            stock_text = "🟢 **买入信号** (强势突破)\n\n"
            
            for i, stock in enumerate(buy_signals[:15], 1):
                name = stock.get('name', '')[:8]
                symbol = stock.get('symbol', '')
                sector = stock.get('sector', '')[:8]
                score = stock.get('score', 0)
                stock_text += f"{i}. {name}({symbol}) · {sector} · {score}分\n"
            
            elements.append({
                "tag": "div",
                "text": {
                    "content": stock_text,
                    "tag": "lark_md"
                }
            })
        
        # 趋势预备队
        watch_signals = report.get('watch_signals', [])
        
        if watch_signals:
            stock_text = "🟡 **趋势预备队** (横盘震荡·准备突破)\n\n"
            
            for i, stock in enumerate(watch_signals[:15], 1):
                name = stock.get('name', '')[:8]
                symbol = stock.get('symbol', '')
                sector = stock.get('sector', '')[:8]
                score = stock.get('score', 0)
                stock_text += f"{i}. {name}({symbol}) · {sector} · {score}分\n"
            
            elements.append({
                "tag": "div",
                "text": {
                    "content": stock_text,
                    "tag": "lark_md"
                }
            })
        
        elements.append({"tag": "hr"})
        
        # 底部提示
        footer_text = (
            "💡 **操作建议**\n\n"
            "• 买入信号：技术面强势，可考虑建仓\n"
            "• 关注股票：趋势向好，可加入观察\n"
            "• 仅供参考，不构成投资建议\n"
            "• 入场前务必设置止损"
        )
        
        elements.append({
            "tag": "div",
            "text": {
                "content": footer_text,
                "tag": "lark_md"
            },
            "text_color": "grey"
        })
        
        return self.send_card(f"📊 每日选股早报 {date_str}", elements, "blue")
    
    def send_signal_alert(self, signal_type: str, stock_info: Dict) -> bool:
        """
        发送交易信号提醒
        
        Args:
            signal_type: 信号类型 BUY/SELL
            stock_info: 股票信息
        
        Returns:
            bool: 是否成功
        """
        time_str = datetime.now().strftime('%H:%M')
        
        if signal_type == 'BUY':
            title = f"📈 买入信号提醒 {time_str}"
            template = "blue"
            emoji = "🟢"
        else:
            title = f"📉 卖出信号提醒 {time_str}"
            template = "red"
            emoji = "🔴"
        
        signal = stock_info.get('signal', {})
        reasons = '\n'.join([f"• {r}" for r in signal.get('reason', [])])
        
        content_text = f"{emoji} **{stock_info['name']}({stock_info['symbol']})**\n\n"
        content_text += f"**当前价格**: {stock_info['close']:.2f}\n"
        content_text += f"**趋势评分**: {stock_info['score']}分\n"
        content_text += f"**股票状态**: {stock_info['state']}\n\n"
        content_text += f"**信号原因**:\n{reasons}\n\n"
        content_text += f"**置信度**: {signal.get('confidence', 0)}%"
        
        elements = [{
            "tag": "div",
            "text": {
                "content": content_text,
                "tag": "lark_md"
            }
        }]
        
        return self.send_card(title, elements, template)
    
    def send_evening_report(self, report: Dict, positions: List[Dict] = None) -> bool:
        """
        发送晚报/复盘
        
        Args:
            report: 选股报告
            positions: 持仓信息
        
        Returns:
            bool: 是否成功
        """
        date_str = datetime.now().strftime('%Y-%m-%d')
        
        elements = []
        
        # 今日概况
        summary_text = f"**📊 今日概况**\n"
        summary_text += f"├─ 分析股票: {report['summary']['total_analyzed']}只\n"
        summary_text += f"├─ 买入信号: {report['summary']['buy_signals']}只\n"
        summary_text += f"├─ 卖出信号: {report['summary']['sell_signals']}只\n"
        summary_text += f"└─ 平均评分: {report['summary']['avg_score']:.1f}分"
        
        elements.append({
            "tag": "div",
            "text": {
                "content": summary_text,
                "tag": "lark_md"
            }
        })
        
        # 持仓状态（如果有）
        if positions:
            pos_text = "**📋 持仓状态**\n"
            for pos in positions:
                state = pos.get('state', '未知')
                pnl = pos.get('pnl_pct', 0)
                pnl_str = f"+{pnl:.1f}%" if pnl >= 0 else f"{pnl:.1f}%"
                pos_text += f"• {pos['name']} | {state} | {pnl_str}\n"
            
            elements.append({
                "tag": "div",
                "text": {
                    "content": pos_text,
                    "tag": "lark_md"
                }
            })
        
        # 明日关注
        top_stocks = report.get('top_stocks', [])
        if top_stocks:
            tomorrow_text = "**📅 明日关注**\n"
            for stock in top_stocks[:5]:
                tomorrow_text += f"• {stock['name']} | {stock['state']} | {stock['score']}分\n"
            
            elements.append({
                "tag": "div",
                "text": {
                    "content": tomorrow_text,
                    "tag": "lark_md"
                }
            })
        
        return self.send_card(f"📊 每日复盘报告 {date_str}", elements, "turquoise")
    
    def send_risk_warning(self, stock_info: Dict, risk_type: str) -> bool:
        """
        发送风险预警
        
        Args:
            stock_info: 股票信息
            risk_type: 风险类型
        
        Returns:
            bool: 是否成功
        """
        time_str = datetime.now().strftime('%H:%M')
        
        content_text = f"⚠️ **风险预警**\n\n"
        content_text += f"**股票**: {stock_info['name']}({stock_info['symbol']})\n"
        content_text += f"**风险类型**: {risk_type}\n"
        content_text += f"**当前价格**: {stock_info['close']:.2f}\n"
        content_text += f"**股票状态**: {stock_info['state']}\n"
        content_text += f"**建议操作**: {stock_info['action']}"
        
        elements = [{
            "tag": "div",
            "text": {
                "content": content_text,
                "tag": "lark_md"
            }
        }]
        
        return self.send_card(f"⚠️ 风险预警 {time_str}", elements, "red")


def format_stock_list(stocks: List[Dict], show_detail: bool = True) -> str:
    """
    格式化股票列表为文本
    
    Args:
        stocks: 股票列表
        show_detail: 是否显示详情
    
    Returns:
        str: 格式化后的文本
    """
    if not stocks:
        return "暂无数据"
    
    lines = []
    for i, stock in enumerate(stocks, 1):
        line = f"{i}. {stock.get('name', '')}({stock.get('symbol', '')})"
        if show_detail:
            line += f" | {stock.get('state', '')} | {stock.get('score', 0)}分"
        lines.append(line)
    
    return '\n'.join(lines)
