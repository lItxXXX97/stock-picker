# coding=utf-8
"""
定时任务脚本
每天下午4点自动执行选股分析并推送到飞书
"""
import schedule
import time
import os
import sys

def run_stock_picker():
    """执行选股并推送"""
    print("=" * 50)
    print("开始执行定时任务...")
    print("=" * 50)
    os.system("python run_daily.py --mode push")
    print("定时任务完成")

def main():
    print("选股推送定时任务已启动")
    print("每天下午16:00自动执行")
    print("按Ctrl+C退出")
    print("-" * 50)
    
    schedule.every().day.at("16:00").do(run_stock_picker)
    
    run_stock_picker()
    
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    main()
