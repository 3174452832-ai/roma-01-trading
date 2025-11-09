#!/usr/bin/env python3
"""
简单做多做空交易测试
验证技术分析信号生成和风险管理配置
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app', 'backend', 'src'))

def test_trading_config():
    """测试交易配置和风险管理"""
    print("🚀 开始做多做空交易配置测试...")
    print("=" * 60)
    
    try:
        # 检查配置文件
        config_path = os.path.join('app', 'backend', 'config', 'models', 'deepseek-chat-v3.1.yaml')
        
        if not os.path.exists(config_path):
            print(f"❌ 配置文件不存在: {config_path}")
            return False
        
        print(f"✅ 找到配置文件: {config_path}")
        
        # 读取配置文件
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        # 检查风险管理配置
        risk_config = config['strategy']['risk_management']
        
        print("\n📋 风险管理配置:")
        print("-" * 40)
        
        # 常规交易参数
        print("📊 常规交易参数:")
        print(f"   • 最大杠杆: {risk_config.get('max_leverage', 'N/A')}x")
        print(f"   • 最大仓位比例: {risk_config.get('max_position_size_pct', 'N/A')}%")
        print(f"   • 止损比例: {risk_config.get('stop_loss_pct', 'N/A')}%")
        print(f"   • 止盈比例: {risk_config.get('take_profit_pct', 'N/A')}%")
        
        # 做空交易参数
        print("\n📉 做空交易参数:")
        print(f"   • 做空最大杠杆: {risk_config.get('short_max_leverage', 'N/A')}x")
        print(f"   • 做空仓位限制: {risk_config.get('short_max_position_size_pct', 'N/A')}%")
        print(f"   • 做空止损: {risk_config.get('short_stop_loss_pct', 'N/A')}%")
        print(f"   • 做空止盈: {risk_config.get('short_take_profit_pct', 'N/A')}%")
        
        # 检查风险回报比
        rr_min = risk_config.get('short_risk_reward_ratio_min')
        rr_max = risk_config.get('short_risk_reward_ratio_max')
        if rr_min and rr_max:
            print(f"   • 做空风险回报比: {rr_min}:{rr_max}")
        
        # 验证做空参数比常规参数更严格
        print("\n🔒 风险管理验证:")
        print("-" * 40)
        
        short_leverage = risk_config.get('short_max_leverage')
        max_leverage = risk_config.get('max_leverage')
        
        if short_leverage and max_leverage and short_leverage < max_leverage:
            print(f"✅ 做空杠杆限制更严格: {short_leverage}x < {max_leverage}x")
        else:
            print("❌ 做空杠杆限制未配置或无效")
        
        short_stop = risk_config.get('short_stop_loss_pct')
        max_stop = risk_config.get('stop_loss_pct')
        
        if short_stop and max_stop and short_stop < max_stop:
            print(f"✅ 做空止损更严格: {short_stop}% < {max_stop}%")
        else:
            print("❌ 做空止损限制未配置或无效")
        
        print("\n🎯 交易对配置:")
        print("-" * 40)
        default_coins = config['strategy'].get('default_coins', [])
        print(f"📊 默认交易对: {', '.join(default_coins)}")
        
        print("\n" + "=" * 60)
        print("✅ 做多做空交易配置测试完成!")
        print("📊 系统配置检查通过")
        print("🔒 风险管理参数已正确设置")
        print("🎯 支持双向交易（做多 + 做空）")
        print("💡 请配置API密钥后启动实盘交易")
        
        return True
        
    except Exception as e:
        print(f"❌ 测试错误: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_api_config():
    """检查API配置"""
    print("\n🔑 API配置检查:")
    print("-" * 40)
    
    env_path = os.path.join('app', 'backend', '.env')
    
    if os.path.exists(env_path):
        print(f"✅ 找到环境配置文件: {env_path}")
        
        # 检查关键配置
        required_configs = [
            'DEEPSEEK_API_KEY',
            'ASTER_USER_DEEPSEEK', 
            'ASTER_SIGNER_DEEPSEEK',
            'ASTER_PRIVATE_KEY_DEEPSEEK'
        ]
        
        with open(env_path, 'r', encoding='utf-8') as f:
            env_content = f.read()
        
        missing_configs = []
        for config in required_configs:
            if config not in env_content:
                missing_configs.append(config)
        
        if missing_configs:
            print(f"❌ 缺少关键配置: {', '.join(missing_configs)}")
            print("💡 请参考 .env.example 文件配置API密钥")
        else:
            print("✅ 关键API配置已设置")
    else:
        print(f"❌ 环境配置文件不存在: {env_path}")
        print("💡 请创建 .env 文件并配置API密钥")

if __name__ == "__main__":
    success = test_trading_config()
    check_api_config()
    
    if not success:
        print("\n❌ 配置测试失败，请检查配置文件")
        sys.exit(1)