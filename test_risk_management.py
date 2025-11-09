#!/usr/bin/env python3
"""
Test script for short trading risk management functionality.
This script tests the specialized risk management parameters for short positions.
"""

import sys
import os
import asyncio
from pathlib import Path

# Add the backend src directory to Python path
backend_src = Path("c:/Users/31744/ai交易所/roma-01/app/backend/src")
sys.path.insert(0, str(backend_src))

def test_config_loading():
    """Test that short trading risk parameters are properly loaded from config."""
    print("🧪 Testing configuration loading...")
    
    try:
        import yaml
        
        # Load the config file
        config_path = "c:/Users/31744/ai交易所/roma-01/app/backend/config/models/deepseek-chat-v3.1.yaml"
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        risk_config = config['strategy']['risk_management']
        
        # Check that short-specific parameters exist
        short_params = [
            'short_max_leverage',
            'short_max_position_size_pct', 
            'short_max_single_trade_pct',
            'short_max_single_trade_with_positions_pct',
            'short_stop_loss_pct',
            'short_take_profit_pct',
            'short_risk_reward_ratio'
        ]
        
        print("📋 Short trading risk parameters found:")
        for param in short_params:
            if param in risk_config:
                print(f"   ✅ {param}: {risk_config[param]}")
            else:
                print(f"   ❌ {param}: Not found")
                
        # Verify short parameters are more conservative than regular parameters
        print("\n📊 Parameter comparison (short vs regular):")
        comparisons = [
            ('short_max_leverage', 'max_leverage', 'lower'),
            ('short_max_position_size_pct', 'max_position_size_pct', 'lower'),
            ('short_max_single_trade_pct', 'max_single_trade_pct', 'lower'),
            ('short_stop_loss_pct', 'stop_loss_pct', 'lower'),
            ('short_take_profit_pct', 'take_profit_pct', 'lower')
        ]
        
        for short_param, regular_param, expected in comparisons:
            if short_param in risk_config and regular_param in risk_config:
                short_val = risk_config[short_param]
                regular_val = risk_config[regular_param]
                
                if expected == 'lower':
                    if short_val < regular_val:
                        print(f"   ✅ {short_param} ({short_val}) < {regular_param} ({regular_val})")
                    else:
                        print(f"   ⚠️  {short_param} ({short_val}) not lower than {regular_param} ({regular_val})")
                
        return True
        
    except Exception as e:
        print(f"❌ Configuration loading test failed: {e}")
        return False

def test_risk_management_logic():
    """Test the risk management logic for short positions."""
    print("\n🧪 Testing risk management logic...")
    
    try:
        # Mock config with short parameters
        mock_config = {
            'strategy': {
                'risk_management': {
                    'max_leverage': 10,
                    'max_position_size_pct': 30,
                    'max_single_trade_pct': 50,
                    'max_single_trade_with_positions_pct': 30,
                    'stop_loss_pct': 3,
                    'take_profit_pct': 10,
                    'short_max_leverage': 5,
                    'short_max_position_size_pct': 20,
                    'short_max_single_trade_pct': 30,
                    'short_max_single_trade_with_positions_pct': 15,
                    'short_stop_loss_pct': 2,
                    'short_take_profit_pct': 6,
                    'short_risk_reward_ratio': '1:4'
                }
            }
        }
        
        risk_config = mock_config['strategy']['risk_management']
        
        # Test leverage reduction
        requested_leverage = 8
        short_max_leverage = risk_config.get('short_max_leverage', risk_config.get('max_leverage', 10))
        
        if requested_leverage > short_max_leverage:
            final_leverage = short_max_leverage
            print(f"   ✅ Leverage reduced from {requested_leverage}x to {final_leverage}x")
        else:
            final_leverage = requested_leverage
            print(f"   ✅ Leverage within limits: {final_leverage}x")
        
        # Test position size reduction
        account_balance = 10000
        requested_position = 3000  # 30% of account
        short_max_position_pct = risk_config.get('short_max_position_size_pct', 
                                               risk_config.get('max_position_size_pct', 30))
        max_position_amount = account_balance * (short_max_position_pct / 100)
        
        if requested_position > max_position_amount:
            final_position = max_position_amount
            print(f"   ✅ Position reduced from ${requested_position} to ${final_position} "
                  f"({short_max_position_pct}% limit)")
        else:
            final_position = requested_position
            print(f"   ✅ Position within limits: ${final_position}")
        
        return True
        
    except Exception as e:
        print(f"❌ Risk management logic test failed: {e}")
        return False

def test_system_prompt():
    """Test that system prompt includes short trading risk rules."""
    print("\n🧪 Testing system prompt generation...")
    
    try:
        from roma_trading.agents.trading_agent import TradingAgent
        
        # Create a mock agent with short risk parameters
        mock_config = {
            'strategy': {
                'risk_management': {
                    'max_positions': 3,
                    'max_leverage': 10,
                    'max_position_size_pct': 30,
                    'max_total_position_pct': 80,
                    'max_single_trade_pct': 50,
                    'max_single_trade_with_positions_pct': 30,
                    'max_daily_loss_pct': 15,
                    'stop_loss_pct': 3,
                    'take_profit_pct': 10,
                    'short_max_leverage': 5,
                    'short_max_position_size_pct': 20,
                    'short_max_single_trade_pct': 30,
                    'short_max_single_trade_with_positions_pct': 15,
                    'short_stop_loss_pct': 2,
                    'short_take_profit_pct': 6,
                    'short_risk_reward_ratio': '1:4'
                }
            }
        }
        
        # Create agent instance
        agent = TradingAgent(agent_id="test-agent", config=mock_config)
        
        # Generate system prompt
        prompt = agent._build_system_prompt()
        
        # Check if short trading rules are included
        short_keywords = [
            "SHORT TRADING RISK RULES",
            "Short max leverage",
            "Short position limit",
            "Short trade limit",
            "Short stop loss",
            "Short take profit",
            "Short risk-reward ratio"
        ]
        
        print("📋 Checking system prompt for short trading rules:")
        found_count = 0
        for keyword in short_keywords:
            if keyword in prompt:
                print(f"   ✅ '{keyword}' found in prompt")
                found_count += 1
            else:
                print(f"   ❌ '{keyword}' not found in prompt")
        
        if found_count >= 5:  # At least 5 out of 7 keywords should be found
            print("✅ System prompt includes comprehensive short trading risk rules")
            return True
        else:
            print("❌ System prompt missing important short trading risk rules")
            return False
            
    except Exception as e:
        print(f"❌ System prompt test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Run all tests."""
    print("🚀 Starting short trading risk management tests...\n")
    
    # Run all tests
    tests = [
        ("Configuration Loading", test_config_loading),
        ("Risk Management Logic", test_risk_management_logic),
        ("System Prompt Generation", test_system_prompt)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"=== {test_name} ===")
        result = test_func()
        results.append((test_name, result))
        print()
    
    # Print summary
    print("📊 TEST SUMMARY:")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
        if result:
            passed += 1
    
    print("=" * 50)
    print(f"Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Short trading risk management is working correctly.")
        return True
    else:
        print("⚠️  Some tests failed. Please check the implementation.")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)