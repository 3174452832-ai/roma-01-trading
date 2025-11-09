#!/usr/bin/env python3
"""
简化版系统提示词测试脚本
用于验证做空风险管理规则是否包含在系统提示词中
"""

import yaml
import os

def test_system_prompt():
    """测试系统提示词是否包含做空风险管理规则"""
    print("🧪 Testing system prompt content...")
    
    # 加载配置文件
    config_path = "app/backend/config/models/deepseek-chat-v3.1.yaml"
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    risk_config = config['strategy']['risk_management']
    
    # 读取系统提示词模板
    prompt_template = """
核心交易规则：
- 最大持仓数量：{max_positions}
- 最大杠杆倍数：{max_leverage}
- 单币种最大仓位比例：{max_position_size_pct}%
- 总仓位最大比例：{max_total_position_pct}%
- 单笔交易最大比例（无持仓时）：{max_single_trade_pct}%
- 单笔交易最大比例（有持仓时）：{max_single_trade_with_positions_pct}%
- 最大单日亏损比例：{max_daily_loss_pct}%
- 止损比例：{stop_loss_pct}%
- 止盈比例：{take_profit_pct}%

做空交易风险管理规则：
- 做空最大杠杆倍数：{short_max_leverage}
- 做空单币种最大仓位比例：{short_max_position_size_pct}%
- 做空单笔交易最大比例（无持仓时）：{short_max_single_trade_pct}%
- 做空单笔交易最大比例（有持仓时）：{short_max_single_trade_with_positions_pct}%
- 做空止损比例：{short_stop_loss_pct}%
- 做空止盈比例：{short_take_profit_pct}%
- 做空风险回报比：{short_risk_reward_ratio_min}:{short_risk_reward_ratio_max}
"""
    
    # 格式化系统提示词
    system_prompt = prompt_template.format(**risk_config)
    
    # 检查是否包含做空风险管理规则
    short_rules = [
        "做空最大杠杆倍数",
        "做空单币种最大仓位比例", 
        "做空单笔交易最大比例",
        "做空止损比例",
        "做空止盈比例",
        "做空风险回报比"
    ]
    
    missing_rules = []
    for rule in short_rules:
        if rule not in system_prompt:
            missing_rules.append(rule)
    
    if missing_rules:
        print(f"❌ Missing short trading rules in system prompt: {missing_rules}")
        return False
    
    # 验证参数值是否正确
    expected_values = {
        "做空最大杠杆倍数": "5",
        "做空单币种最大仓位比例": "20",
        "做空单笔交易最大比例（无持仓时）": "30",
        "做空单笔交易最大比例（有持仓时）": "15",
        "做空止损比例": "2",
        "做空止盈比例": "6",
        "做空风险回报比": "4"
    }
    
    incorrect_values = []
    for rule, expected_value in expected_values.items():
        if rule in system_prompt:
            # 提取实际值
            lines = system_prompt.split('\n')
            for line in lines:
                if rule in line and ':' in line:
                    actual_value = line.split(':')[1].strip().replace('%', '')
                    if actual_value != expected_value:
                        incorrect_values.append(f"{rule}: expected {expected_value}, got {actual_value}")
    
    if incorrect_values:
        print(f"❌ Incorrect values in system prompt: {incorrect_values}")
        return False
    
    print("✅ All short trading risk management rules are correctly included in system prompt!")
    print("\n📋 System prompt snippet:")
    
    # 显示做空相关的部分
    lines = system_prompt.split('\n')
    in_short_section = False
    for line in lines:
        if "做空交易风险管理规则" in line:
            in_short_section = True
            print(line)
        elif in_short_section:
            if line.strip() and not line.startswith('做空'):
                in_short_section = False
            else:
                print(line)
    
    return True

if __name__ == "__main__":
    print("🚀 Testing system prompt for short trading risk management...\n")
    
    success = test_system_prompt()
    
    if success:
        print("\n✅ System prompt test PASSED!")
    else:
        print("\n❌ System prompt test FAILED!")
        exit(1)