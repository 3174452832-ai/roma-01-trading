"""
Trading Agent with DSPy-powered AI decision making.

This agent orchestrates the complete trading cycle:
1. Fetch market data and technical indicators
2. Analyze account state and positions
3. Get AI decision via DSPy
4. Execute trades
5. Log everything for performance analysis
"""

import asyncio
from typing import Dict, List, Optional
from datetime import datetime
import dspy
from loguru import logger

from roma_trading.toolkits import AsterToolkit, TechnicalAnalysisToolkit
from roma_trading.core import DecisionLogger, PerformanceAnalyzer


class TradingDecision(dspy.Signature):
    """
    AI Trading Decision Signature.
    
    The AI receives comprehensive market data and must decide whether to:
    - Close existing positions
    - Open new positions (long/short)
    - Hold current positions
    - Wait for better opportunities
    """
    
    # Inputs
    system_prompt: str = dspy.InputField(desc="Trading rules and constraints")
    market_context: str = dspy.InputField(desc="Current market state, account, positions, performance")
    
    # Outputs
    chain_of_thought: str = dspy.OutputField(desc="Reasoning process and analysis")
    decisions_json: str = dspy.OutputField(desc="JSON array of trading decisions")


class IndicatorTradingDecision(dspy.Signature):
    """
    AI Indicator-based Trading Decision Signature.
    
    The AI receives technical indicator signals and must make precise trading decisions:
    - Execute trades based on technical analysis
    - Confirm or reject technical signals
    - Provide detailed reasoning for the decision
    """
    
    # Inputs
    system_prompt: str = dspy.InputField(desc="Trading rules and risk management constraints")
    technical_signals: str = dspy.InputField(desc="Technical indicator signals and analysis")
    market_context: str = dspy.InputField(desc="Current market state and account information")
    
    # Outputs
    chain_of_thought: str = dspy.OutputField(desc="Detailed reasoning process confirming or rejecting technical signals")
    final_decision: str = dspy.OutputField(desc="Final trading decision: EXECUTE_LONG, EXECUTE_SHORT, or REJECT")
    decision_details: str = dspy.OutputField(desc="JSON object with trade execution details if executing")


class TradingAgent:
    """
    AI-powered trading agent with complete lifecycle management.
    
    Features:
    - Automated market scanning
    - Technical analysis
    - AI-driven decision making
    - Risk management
    - Performance tracking
    """

    def __init__(self, agent_id: str, config: Dict, trading_lock: asyncio.Lock = None):
        """
        Initialize trading agent.
        
        Args:
            agent_id: Unique agent identifier
            config: Agent configuration dict
            trading_lock: Shared lock to prevent concurrent trading
        """
        self.agent_id = agent_id
        self.config = config
        self.trading_lock = trading_lock or asyncio.Lock()  # Use shared or create own
        
        # Initialize DEX toolkit
        self.dex = AsterToolkit(
            user=config["exchange"]["user"],
            signer=config["exchange"]["signer"],
            private_key=config["exchange"]["private_key"],
            hedge_mode=config["exchange"].get("hedge_mode", False),
        )
        
        # Initialize technical analysis
        self.ta = TechnicalAnalysisToolkit()
        
        # Initialize decision logger
        self.logger_module = DecisionLogger(agent_id)
        
        # Initialize performance analyzer
        self.performance = PerformanceAnalyzer()
        
        # Initialize DSPy LLM
        self._init_llm()
        
        # Decision modules
        self.decision_module = dspy.ChainOfThought(TradingDecision)
        self.indicator_decision_module = dspy.ChainOfThought(IndicatorTradingDecision)
        
        # Trading state - restore cycle count from previous logs
        self.cycle_count = self.logger_module.get_last_cycle_number()
        self.start_time = datetime.now()
        self.is_running = False
        
        if self.cycle_count > 0:
            logger.info(f"Initialized TradingAgent: {agent_id} ({config['agent']['name']}) - Resuming from cycle #{self.cycle_count}")
        else:
            logger.info(f"Initialized TradingAgent: {agent_id} ({config['agent']['name']}) - Starting fresh")

    def _init_llm(self):
        """Initialize DSPy LLM based on configuration."""
        llm_config = self.config["llm"]
        provider = llm_config["provider"]
        model = llm_config.get("model", "")
        
        if provider == "deepseek":
            # DeepSeek API
            lm = dspy.LM(
                f"deepseek/{model}" if model else "deepseek/deepseek-chat",
                api_key=llm_config["api_key"],
                temperature=llm_config.get("temperature", 0.15),
                max_tokens=llm_config.get("max_tokens", 4000),
            )
        elif provider == "qwen":
            # Qwen API (Alibaba Cloud)
            lm = dspy.LM(
                f"qwen/{model}" if model else "qwen/qwen-max",
                api_key=llm_config["api_key"],
                temperature=llm_config.get("temperature", 0.15),
                max_tokens=llm_config.get("max_tokens", 4000),
            )
        elif provider == "anthropic":
            # Anthropic Claude API
            lm = dspy.LM(
                f"anthropic/{model}" if model else "anthropic/claude-sonnet-4.5",
                api_key=llm_config["api_key"],
                temperature=llm_config.get("temperature", 0.15),
                max_tokens=llm_config.get("max_tokens", 4000),
            )
        elif provider == "xai":
            # xAI Grok API
            lm = dspy.LM(
                f"xai/{model}" if model else "xai/grok-4",
                api_key=llm_config["api_key"],
                temperature=llm_config.get("temperature", 0.15),
                max_tokens=llm_config.get("max_tokens", 4000),
            )
        elif provider == "google":
            # Google Gemini API
            lm = dspy.LM(
                f"gemini/{model}" if model else "gemini/gemini-2.5-pro",
                api_key=llm_config["api_key"],
                temperature=llm_config.get("temperature", 0.15),
                max_tokens=llm_config.get("max_tokens", 4000),
            )
        elif provider == "openai":
            # OpenAI GPT API
            lm = dspy.LM(
                f"openai/{model}" if model else "openai/gpt-5",
                api_key=llm_config["api_key"],
                temperature=llm_config.get("temperature", 0.15),
                max_tokens=llm_config.get("max_tokens", 4000),
            )
        elif provider == "custom":
            # Custom LLM endpoint
            lm = dspy.LM(
                model=llm_config["model"],
                api_base=llm_config.get("base_url"),
                api_key=llm_config["api_key"],
                temperature=llm_config.get("temperature", 0.15),
                max_tokens=llm_config.get("max_tokens", 4000),
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {provider}")
        
        dspy.configure(lm=lm)
        logger.info(f"Configured DSPy with {provider}")

    async def start(self):
        """Start the trading loop."""
        self.is_running = True
        scan_interval = self.config["strategy"]["scan_interval_minutes"] * 60
        
        logger.info(f"Starting trading loop for {self.agent_id}, interval={scan_interval}s")
        
        while self.is_running:
            try:
                await self.trading_cycle()
            except Exception as e:
                logger.error(f"Error in trading cycle: {e}", exc_info=True)
            
            await asyncio.sleep(scan_interval)

    async def stop(self):
        """Stop the trading loop."""
        self.is_running = False
        await self.dex.close()
        logger.info(f"Stopped trading agent {self.agent_id}")

    async def trading_cycle(self):
        """Execute one complete trading cycle."""
        self.cycle_count += 1
        runtime_minutes = int((datetime.now() - self.start_time).total_seconds() / 60)
        
        logger.info(f"\n{'='*60}")
        logger.info(f"🔄 Agent {self.agent_id} - Cycle #{self.cycle_count} | Runtime: {runtime_minutes}min")
        logger.info(f"{'='*60}\n")
        
        # Acquire trading lock to prevent concurrent trading
        # This ensures only one agent trades at a time
        async with self.trading_lock:
            logger.debug(f"🔒 {self.agent_id} acquired trading lock")
            
            # 1. Clean up any stale orders first (free up margin)
            logger.debug("Checking for stale orders to cancel...")
            for symbol in self.config["strategy"]["default_coins"]:
                try:
                    await self.dex._cancel_all_orders(symbol)
                except Exception as e:
                    logger.debug(f"No orders to cancel for {symbol}: {e}")
            
            # 2. Fetch account and positions
            account = await self.dex.get_account_balance()
            positions = await self.dex.get_positions()
            
            # Calculate this agent's budget
            max_usage_pct = self.config["strategy"].get("max_account_usage_pct", 100)
            agent_budget = account['available_balance'] * (max_usage_pct / 100)
            
            logger.info(
                f"Account: Total=${account['total_wallet_balance']:.2f}, "
                f"Available=${account['available_balance']:.2f}, "
                f"Agent Budget=${agent_budget:.2f} ({max_usage_pct}%), "
                f"Positions: {len(positions)}"
            )
            
            # 3. Fetch market data
            market_data = await self._fetch_market_data(positions)
            
            # 4. Get performance metrics
            trades = self.logger_module.get_trade_history()
            performance_metrics = self.performance.calculate_metrics(trades)
            
            # 5. Build prompts
            system_prompt = self._build_system_prompt()
            market_context = self._build_market_context(account, positions, market_data, performance_metrics)
            
            # 6. AI Decision
            logger.info("Calling AI for decision...")
            result = self.decision_module(
                system_prompt=system_prompt,
                market_context=market_context
            )
            
            # 7. Parse and execute decisions
            decisions = self._parse_decisions(result.decisions_json)
            
            logger.info(f"AI Decision: {len(decisions)} actions")
            logger.debug(f"Chain of Thought:\n{result.chain_of_thought}")
            
            await self._execute_decisions(decisions)
            
            # 8. Log everything
            self.logger_module.log_decision(
                cycle=self.cycle_count,
                chain_of_thought=result.chain_of_thought,
                decisions=decisions,
                account=account,
                positions=positions,
            )
            
            logger.debug(f"🔓 {self.agent_id} released trading lock")
        
        logger.info(f"Cycle #{self.cycle_count} complete\n")

    async def _fetch_market_data(self, positions: List[Dict]) -> Dict:
        """Fetch market data for relevant symbols."""
        symbols = self.config["strategy"]["default_coins"]
        
        # Add position symbols
        for pos in positions:
            if pos["symbol"] not in symbols:
                symbols.append(pos["symbol"])
        
        market_data = {}
        
        for symbol in symbols:
            try:
                # Get 3m and 4h klines
                klines_3m = await self.dex.get_klines(symbol, interval="3m", limit=100)
                klines_4h = await self.dex.get_klines(symbol, interval="4h", limit=100)
                
                # Analyze
                data_3m = self.ta.analyze_klines(klines_3m, interval="3m")
                data_4h = self.ta.analyze_klines(klines_4h, interval="4h")
                
                market_data[symbol] = {
                    "3m": data_3m,
                    "4h": data_4h,
                }
            except Exception as e:
                logger.warning(f"Failed to fetch data for {symbol}: {e}")
        
        return market_data

    def _build_market_context(
        self, account: Dict, positions: List[Dict], market_data: Dict, performance: Dict
    ) -> str:
        """Build market context for AI."""
        lines = []
        
        # Account summary
        lines.append(f"💰 Account: ${account['total_wallet_balance']:.2f} total, ${account['available_balance']:.2f} available")
        
        # Performance summary
        if performance["total_trades"] > 0:
            lines.append(f"📊 Performance: {performance['win_rate']:.1f}% win rate, {performance['total_pnl']:.2f} PnL")
        
        # Positions
        if positions:
            lines.append("\n📈 Current Positions:")
            for pos in positions:
                pnl_pct = (pos["unrealized_profit"] / (pos["position_amt"] * pos["entry_price"])) * 100 if pos["position_amt"] > 0 else 0
                lines.append(
                    f"   {pos['symbol']} {pos['side'].upper()}: {pos['position_amt']} @ ${pos['entry_price']:.4f} "
                    f"(PnL: ${pos['unrealized_profit']:.2f}, {pnl_pct:+.1f}%)"
                )
        
        # Market analysis with technical signals
        lines.append("\n📊 Market Analysis:")
        for symbol, data in market_data.items():
            data_3m = data["3m"]
            data_4h = data.get("4h")
            
            # Format with technical signals
            formatted = self.ta.format_market_data(symbol, data_3m, data_4h)
            
            # Add signal indicators
            signals = data_3m.get("signals", {})
            if signals and not signals["neutral"]:
                if signals["strong_buy"]:
                    formatted += " 🟢 STRONG BUY"
                elif signals["buy"]:
                    formatted += " 🟢 BUY"
                elif signals["strong_sell"]:
                    formatted += " 🔴 STRONG SELL"
                elif signals["sell"]:
                    formatted += " 🔴 SELL"
                
                # Add signal reasons
                if signals.get("reasons"):
                    formatted += f" ({', '.join(signals['reasons'])})"
            
            lines.append(formatted)
        
        # Add signal summary
        strong_signals = []
        for symbol, data in market_data.items():
            signals = data["3m"].get("signals", {})
            if signals.get("strong_buy"):
                strong_signals.append(f"🟢 {symbol}: Strong Buy")
            elif signals.get("strong_sell"):
                strong_signals.append(f"🔴 {symbol}: Strong Sell")
        
        if strong_signals:
            lines.append("\n🎯 Strong Signals:")
            lines.extend(strong_signals)
        
        return "\n".join(lines)

    def _build_system_prompt(self) -> str:
        """Build system prompt with trading rules and optional custom prompts."""
        risk = self.config["strategy"]["risk_management"]
        
        # Base system prompt (core rules only)
        base_prompt = f"""You are a professional cryptocurrency futures trading AI.

**CORE RULES:**
1. Max positions: {risk['max_positions']}
2. Max leverage: {risk['max_leverage']}x
3. Single position limit: {risk['max_position_size_pct']}% of account
4. Total positions limit: {risk.get('max_total_position_pct', 80)}% of total balance
5. Single trade limit (no positions): {risk.get('max_single_trade_pct', 50)}% of available
6. Single trade limit (with positions): {risk.get('max_single_trade_with_positions_pct', 30)}% of available
7. Stop loss: {risk['stop_loss_pct']}%
8. Take profit: {risk['take_profit_pct']}%
9. Risk-reward ratio: Must be >= 1:3

**SHORT TRADING RISK RULES:**
10. Short max leverage: {risk.get('short_max_leverage', risk.get('max_leverage', 10))}x
11. Short position limit: {risk.get('short_max_position_size_pct', risk.get('max_position_size_pct', 30))}% of account
12. Short trade limit (no positions): {risk.get('short_max_single_trade_pct', risk.get('max_single_trade_pct', 50))}% of available
13. Short trade limit (with positions): {risk.get('short_max_single_trade_with_positions_pct', risk.get('max_single_trade_with_positions_pct', 30))}% of available
14. Short stop loss: {risk.get('short_stop_loss_pct', risk.get('stop_loss_pct', 3))}%
15. Short take profit: {risk.get('short_take_profit_pct', risk.get('take_profit_pct', 10))}%
16. Short risk-reward ratio: Must be >= {risk.get('short_risk_reward_ratio_min', 1)}:{risk.get('short_risk_reward_ratio_max', 4)}

**IMPORTANT - Minimum Order Requirements:**
- ALL coins have 0.001 minimum quantity
- Minimum margin needed (@ 10x leverage):
  * BTCUSDT @ $110k: ~$11 margin
  * ETHUSDT @ $3.9k: ~$0.4 margin  
  * BNBUSDT @ $1.1k: ~$0.11 margin
  * SOLUSDT @ $190: ~$0.02 margin

**CRITICAL - Coin Selection:**
- If available balance < $15: DO NOT trade BTCUSDT (too expensive)
- If available balance < $5: Focus on SOLUSDT, BNBUSDT, DOGEUSDT, XRPUSDT (cheaper)
- Choose coins you can ACTUALLY afford at minimum order size
- Better to skip than request impossible trades
"""
        
        # Add custom prompts if enabled
        custom_prompts = self.config["strategy"].get("custom_prompts", {})
        
        if custom_prompts.get("enabled", False):
            custom_sections = []
            
            if custom_prompts.get("trading_philosophy"):
                custom_sections.append(f"""
**YOUR TRADING PHILOSOPHY:**
{custom_prompts['trading_philosophy']}
""")
            
            if custom_prompts.get("entry_preferences"):
                custom_sections.append(f"""
**YOUR ENTRY PREFERENCES:**
{custom_prompts['entry_preferences']}
""")
            
            if custom_prompts.get("position_management"):
                custom_sections.append(f"""
**YOUR POSITION MANAGEMENT:**
{custom_prompts['position_management']}
""")
            
            if custom_prompts.get("market_preferences"):
                custom_sections.append(f"""
**YOUR MARKET PREFERENCES:**
{custom_prompts['market_preferences']}
""")
            
            if custom_prompts.get("additional_rules"):
                custom_sections.append(f"""
**YOUR ADDITIONAL RULES:**
{custom_prompts['additional_rules']}
""")
            
            if custom_sections:
                base_prompt += "\n" + "\n".join(custom_sections)
        
        # Output format
        base_prompt += """
**OUTPUT FORMAT:**
First, provide your chain of thought analysis.
Then, output a JSON array of decisions:

[
  {{"action": "open_long", "symbol": "BTCUSDT", "leverage": 5, "position_size_usd": 1000, "stop_loss": 94000, "take_profit": 98000, "confidence": 0.75, "reasoning": "..."}},
  {{"action": "close_long", "symbol": "ETHUSDT", "confidence": 0.85, "reasoning": "Take profit"}}
]

**REQUIRED FIELDS:**
- action: open_long, open_short, close_long, close_short, hold, wait
- symbol: The trading pair (e.g., "BTCUSDT")
- confidence: Your confidence level in this decision (0.0 to 1.0, where 1.0 = 100% confident)
- reasoning: Brief explanation of why this decision
- For open positions: also include leverage, position_size_usd, stop_loss, take_profit

**CONFIDENCE GUIDELINES:**
- 0.9-1.0: Very strong conviction, clear technical/fundamental signals
- 0.7-0.9: High confidence, good setup with manageable risk
- 0.5-0.7: Moderate confidence, reasonable opportunity but uncertain
- 0.3-0.5: Low confidence, exploratory or defensive action
- Below 0.3: Very uncertain, consider "wait" instead
"""
        return base_prompt

    def _parse_decisions(self, decisions_json: str) -> List[Dict]:
        """Parse AI decisions from JSON string."""
        import json
        
        try:
            # Extract JSON array from response
            start = decisions_json.find("[")
            end = decisions_json.rfind("]") + 1
            
            if start == -1 or end == 0:
                logger.warning("No JSON array found in AI response")
                return []
            
            json_str = decisions_json[start:end]
            decisions = json.loads(json_str)
            
            return decisions
        except Exception as e:
            logger.error(f"Failed to parse decisions: {e}")
            return []

    async def _execute_decisions(self, decisions: List[Dict]):
        """Execute AI decisions."""
        for decision in decisions:
            action = decision.get("action")
            symbol = decision.get("symbol")
            
            try:
                if action == "open_long":
                    await self._execute_open_long(decision)
                elif action == "open_short":
                    await self._execute_open_short(decision)
                elif action == "close_long":
                    await self._execute_close(symbol, "long")
                elif action == "close_short":
                    await self._execute_close(symbol, "short")
                elif action in ["hold", "wait"]:
                    logger.info(f"{action.upper()}: {decision.get('reasoning', '')}")
            except Exception as e:
                logger.error(f"Failed to execute {action} for {symbol}: {e}")

    async def execute_indicator_trading(self, symbol: str, interval: str = "3m"):
        """
        Execute indicator-based trading for a specific symbol.
        
        This method:
        1. Gets technical indicator signals
        2. Sends to DeepSeek for secondary analysis
        3. Executes the final decision directly
        """
        logger.info(f"🚀 Starting indicator trading for {symbol} ({interval})")
        
        try:
            # 1. Get market data
            klines = await self.dex.get_klines(symbol, interval=interval, limit=100)
            
            # 2. Generate technical signals
            signals = self.ta.generate_trading_signals(klines, interval)
            
            # 3. Get account context
            account = await self.dex.get_account_balance()
            positions = await self.dex.get_positions()
            
            # 4. Build market context
            market_context = f"""
💰 Account: ${account['total_wallet_balance']:.2f} total, ${account['available_balance']:.2f} available
📈 Positions: {len(positions)} open positions

🎯 Technical Signals for {symbol}:
{signals['summary']}

📊 Detailed Analysis:
- Overall Confidence: {signals['confidence']:.2f}
- Bullish Signals: {len(signals['bullish'])}
- Bearish Signals: {len(signals['bearish'])}
- Neutral Signals: {len(signals['neutral'])}
"""
            
            # 5. Build indicator trading prompt
            system_prompt = """You are a professional cryptocurrency futures trading AI.

**INDICATOR TRADING RULES:**
1. Analyze the technical indicator signals provided
2. Confirm or reject the trading signals based on market context
3. Only execute trades when technical signals are strong and confirmed
4. Consider current account balance and open positions
5. Provide detailed reasoning for your decision

**SHORT TRADING SPECIFIC RULES:**
- For short positions, require stronger confirmation due to higher risk
- Look for multiple bearish signals converging (RSI >70, MACD bearish, price below EMA)
- Confirm with volume analysis - declining volume on rallies, increasing on declines
- Check Bollinger Bands - price near upper band suggests potential reversal
- Williams %R below -80 indicates oversold but can continue in strong trends
- Stochastic RSI bearish divergences are particularly strong for shorts
- Consider market sentiment and overall trend direction

**DECISION OPTIONS:**
- EXECUTE_LONG: Execute a long position (confirm bullish signals)
- EXECUTE_SHORT: Execute a short position (confirm bearish signals)  
- REJECT: Reject the technical signals (insufficient confidence)

**OUTPUT FORMAT:**
First, provide your chain of thought analysis.
Then, output your final decision and execution details if applicable.

**EXECUTION DETAILS FORMAT (if executing):**
{
  "leverage": 3-10 (higher for stronger signals),
  "position_size_pct": 10-30 (percentage of available balance),
  "stop_loss_pct": 2-5 (percentage from entry),
  "take_profit_pct": 5-15 (percentage from entry)
}
"""
            
            # 6. Get AI decision
            logger.info("🤖 Calling DeepSeek for indicator trading decision...")
            result = self.indicator_decision_module(
                system_prompt=system_prompt,
                technical_signals=signals['summary'],
                market_context=market_context
            )
            
            logger.info(f"🧠 DeepSeek Analysis:\n{result.chain_of_thought}")
            
            # 7. Parse and execute decision
            final_decision = result.final_decision.strip().upper()
            
            if final_decision == "EXECUTE_LONG":
                logger.info(f"✅ DeepSeek confirmed LONG signal for {symbol}")
                await self._execute_indicator_long(symbol, signals, result.decision_details)
                
            elif final_decision == "EXECUTE_SHORT":
                logger.info(f"✅ DeepSeek confirmed SHORT signal for {symbol}")
                await self._execute_indicator_short(symbol, signals, result.decision_details)
                
            elif final_decision == "REJECT":
                logger.info(f"❌ DeepSeek rejected signals for {symbol}")
                logger.info(f"Reasoning: {result.chain_of_thought}")
                
            else:
                logger.warning(f"⚠️ Unknown decision: {final_decision}")
                
        except Exception as e:
            logger.error(f"Failed indicator trading for {symbol}: {e}", exc_info=True)

    async def _execute_indicator_long(self, symbol: str, signals: Dict, decision_details: str = None):
        """Execute long position based on indicator signals."""
        try:
            # Parse decision details if provided
            leverage = 5  # Default leverage
            position_size_pct = 20  # Default position size percentage
            
            if decision_details:
                import json
                try:
                    details = json.loads(decision_details)
                    leverage = details.get("leverage", leverage)
                    position_size_pct = details.get("position_size_pct", position_size_pct)
                except:
                    pass
            
            # Get account balance
            account = await self.dex.get_account_balance()
            available = account['available_balance']
            
            # Calculate position size
            position_size_usd = available * (position_size_pct / 100)
            
            # Create decision object
            decision = {
                "action": "open_long",
                "symbol": symbol,
                "leverage": leverage,
                "position_size_usd": position_size_usd,
                "stop_loss": signals.get('stop_loss'),
                "take_profit": signals.get('take_profit'),
                "confidence": signals['confidence'],
                "reasoning": f"Indicator-based long: {signals['summary']}"
            }
            
            # Execute the trade
            await self._execute_open_long(decision)
            
        except Exception as e:
            logger.error(f"Failed to execute indicator long for {symbol}: {e}")

    async def _execute_indicator_short(self, symbol: str, signals: Dict, decision_details: str = None):
        """Execute short position based on indicator signals."""
        try:
            # Parse decision details if provided
            leverage = 5  # Default leverage
            position_size_pct = 20  # Default position size percentage
            
            if decision_details:
                import json
                try:
                    details = json.loads(decision_details)
                    leverage = details.get("leverage", leverage)
                    position_size_pct = details.get("position_size_pct", position_size_pct)
                except:
                    pass
            
            # Get account balance
            account = await self.dex.get_account_balance()
            available = account['available_balance']
            
            # Calculate position size
            position_size_usd = available * (position_size_pct / 100)
            
            # Create decision object
            decision = {
                "action": "open_short",
                "symbol": symbol,
                "leverage": leverage,
                "position_size_usd": position_size_usd,
                "stop_loss": signals.get('stop_loss'),
                "take_profit": signals.get('take_profit'),
                "confidence": signals['confidence'],
                "reasoning": f"Indicator-based short: {signals['summary']}"
            }
            
            # Execute the trade
            await self._execute_open_short(decision)
            
        except Exception as e:
            logger.error(f"Failed to execute indicator short for {symbol}: {e}")

    async def _execute_open_long(self, decision: Dict):
        """Execute open long order."""
        symbol = decision["symbol"]
        leverage = decision["leverage"]
        position_size_usd = decision["position_size_usd"]
        
        # Get current account state
        account = await self.dex.get_account_balance()
        positions = await self.dex.get_positions()
        available = account['available_balance']
        
        # Check single trade limit
        risk = self.config["strategy"]["risk_management"]
        if positions:
            # Already have positions, use conservative limit
            max_trade_pct = risk.get("max_single_trade_with_positions_pct", 30)
        else:
            # No positions, can be more aggressive
            max_trade_pct = risk.get("max_single_trade_pct", 50)
        
        max_trade_amount = available * (max_trade_pct / 100)
        
        if position_size_usd > max_trade_amount:
            logger.warning(
                f"⚠️ Requested ${position_size_usd:.2f} exceeds {max_trade_pct}% limit "
                f"(${max_trade_amount:.2f}). Reducing position size."
            )
            position_size_usd = max_trade_amount
        
        # Check total position limit
        total_margin_used = sum(
            abs(p.get('position_amt', 0)) * p.get('entry_price', 0) / p.get('leverage', 1)
            for p in positions
        )
        max_total_pct = risk.get("max_total_position_pct", 80)
        max_total_margin = account['total_wallet_balance'] * (max_total_pct / 100)
        
        if (total_margin_used + position_size_usd) > max_total_margin:
            remaining = max_total_margin - total_margin_used
            if remaining < 0.1:  # Less than $0.1 available
                logger.error(
                    f"❌ Total position limit reached: {total_margin_used:.2f}/"
                    f"{max_total_margin:.2f} ({max_total_pct}%). Skipping trade."
                )
                return
            logger.warning(
                f"⚠️ Total position limit: reducing from ${position_size_usd:.2f} "
                f"to ${remaining:.2f} to stay within {max_total_pct}% limit."
            )
            position_size_usd = remaining
        
        # Calculate quantity
        # position_size_usd is the margin we want to use
        # Contract value = margin × leverage
        # Quantity = contract value / price
        price = await self.dex.get_market_price(symbol)
        contract_value = position_size_usd * leverage
        quantity = contract_value / price
        
        # Validate minimum quantity
        if quantity < 0.001:
            logger.warning(f"Quantity too small ({quantity:.6f}), adjusting to minimum 0.001")
            quantity = 0.001
            
            # CRITICAL: After adjusting to minimum, recalculate actual margin needed
            # This might be MUCH higher than originally planned!
            min_contract_value = quantity * price
            min_margin_needed = min_contract_value / leverage
            
            logger.info(
                f"Minimum quantity adjustment impact: "
                f"planned margin=${position_size_usd:.2f}, "
                f"actual needed=${min_margin_needed:.2f}"
            )
            
            # Check if minimum order is affordable
            if min_margin_needed > available:
                logger.error(
                    f"❌ Minimum order (0.001) requires ${min_margin_needed:.2f} margin, "
                    f"but only ${available:.2f} available. Cannot trade {symbol}."
                )
                return
            
            # Check if minimum order exceeds our risk limits
            current_max_trade = max_trade_amount
            if min_margin_needed > current_max_trade:
                logger.error(
                    f"❌ Minimum order requires ${min_margin_needed:.2f}, "
                    f"exceeds single trade limit ${current_max_trade:.2f}. "
                    f"Coin price too high for current balance."
                )
                return
            
            # Update position_size_usd to actual required amount
            position_size_usd = min_margin_needed
        
        # IMPORTANT: Exchange will format quantity (e.g., 0.074 -> 0.07 due to step_size)
        # Add 5% safety buffer for rounding
        estimated_formatted_qty = round(quantity * 0.95, 3)
        
        # Calculate actual margin needed (with buffer)
        actual_contract_value = estimated_formatted_qty * price
        required_margin = actual_contract_value / leverage
        
        # Final validation: Do we have enough balance?
        if required_margin > available:
            logger.error(
                f"❌ Final check: need ${required_margin:.2f} margin (after formatting), "
                f"but only ${available:.2f} available. Skipping trade."
            )
            return
        
        logger.info(
            f"Opening LONG {symbol}: margin=${position_size_usd:.2f}, leverage={leverage}x, "
            f"quantity={quantity:.6f} (estimated formatted: {estimated_formatted_qty:.6f})"
        )
        
        # Execute
        result = await self.dex.open_long(symbol, quantity, leverage)
        
        # Record
        self.logger_module.record_open_position(
            symbol=symbol,
            side="long",
            entry_price=price,
            quantity=quantity,
            leverage=leverage,
        )
        
        logger.info(f"✅ Opened LONG {symbol}: {quantity:.6f} @ {leverage}x")

    async def _execute_open_short(self, decision: Dict):
        """Execute open short order with specialized risk management for short positions."""
        symbol = decision["symbol"]
        leverage = decision["leverage"]
        position_size_usd = decision["position_size_usd"]
        
        # Get current account state
        account = await self.dex.get_account_balance()
        positions = await self.dex.get_positions()
        available = account['available_balance']
        
        # Check single trade limit with short-specific parameters
        risk = self.config["strategy"]["risk_management"]
        
        # Apply short-specific risk limits
        if positions:
            # Already have positions, use conservative short limit
            max_trade_pct = risk.get("short_max_single_trade_with_positions_pct", 
                                   risk.get("max_single_trade_with_positions_pct", 30))
        else:
            # No positions, use regular short limit
            max_trade_pct = risk.get("short_max_single_trade_pct", 
                                   risk.get("max_single_trade_pct", 50))
        
        # Apply short-specific leverage limit
        short_max_leverage = risk.get("short_max_leverage", risk.get("max_leverage", 10))
        if leverage > short_max_leverage:
            logger.warning(
                f"⚠️ Requested leverage {leverage}x exceeds short limit {short_max_leverage}x. "
                f"Reducing leverage to {short_max_leverage}x."
            )
            leverage = short_max_leverage
        
        # Apply short-specific position size limit
        short_max_position_pct = risk.get("short_max_position_size_pct", 
                                        risk.get("max_position_size_pct", 30))
        max_position_amount = account['total_wallet_balance'] * (short_max_position_pct / 100)
        
        if position_size_usd > max_position_amount:
            logger.warning(
                f"⚠️ Requested ${position_size_usd:.2f} exceeds short position limit {short_max_position_pct}% "
                f"(${max_position_amount:.2f}). Reducing position size."
            )
            position_size_usd = max_position_amount
        
        max_trade_amount = available * (max_trade_pct / 100)
        
        if position_size_usd > max_trade_amount:
            logger.warning(
                f"⚠️ Requested ${position_size_usd:.2f} exceeds short trade limit {max_trade_pct}% "
                f"(${max_trade_amount:.2f}). Reducing position size."
            )
            position_size_usd = max_trade_amount
        
        # Check total position limit
        total_margin_used = sum(
            abs(p.get('position_amt', 0)) * p.get('entry_price', 0) / p.get('leverage', 1)
            for p in positions
        )
        max_total_pct = risk.get("max_total_position_pct", 80)
        max_total_margin = account['total_wallet_balance'] * (max_total_pct / 100)
        
        if (total_margin_used + position_size_usd) > max_total_margin:
            remaining = max_total_margin - total_margin_used
            if remaining < 0.1:  # Less than $0.1 available
                logger.error(
                    f"❌ Total position limit reached: {total_margin_used:.2f}/"
                    f"{max_total_margin:.2f} ({max_total_pct}%). Skipping trade."
                )
                return
            logger.warning(
                f"⚠️ Total position limit: reducing from ${position_size_usd:.2f} "
                f"to ${remaining:.2f} to stay within {max_total_pct}% limit."
            )
            position_size_usd = remaining
        
        # Calculate quantity
        price = await self.dex.get_market_price(symbol)
        contract_value = position_size_usd * leverage
        quantity = contract_value / price
        
        # Validate minimum quantity
        if quantity < 0.001:
            logger.warning(f"Quantity too small ({quantity:.6f}), adjusting to minimum 0.001")
            quantity = 0.001
            
            # CRITICAL: After adjusting to minimum, recalculate actual margin needed
            # This might be MUCH higher than originally planned!
            min_contract_value = quantity * price
            min_margin_needed = min_contract_value / leverage
            
            logger.info(
                f"Minimum quantity adjustment impact: "
                f"planned margin=${position_size_usd:.2f}, "
                f"actual needed=${min_margin_needed:.2f}"
            )
            
            # Check if minimum order is affordable
            if min_margin_needed > available:
                logger.error(
                    f"❌ Minimum order (0.001) requires ${min_margin_needed:.2f} margin, "
                    f"but only ${available:.2f} available. Cannot trade {symbol}."
                )
                return
            
            # Check if minimum order exceeds our risk limits
            current_max_trade = max_trade_amount
            if min_margin_needed > current_max_trade:
                logger.error(
                    f"❌ Minimum order requires ${min_margin_needed:.2f}, "
                    f"exceeds single trade limit ${current_max_trade:.2f}. "
                    f"Coin price too high for current balance."
                )
                return
            
            # Update position_size_usd to actual required amount
            position_size_usd = min_margin_needed
        
        # IMPORTANT: Exchange will format quantity (e.g., 0.074 -> 0.07 due to step_size)
        # Add 5% safety buffer for rounding
        estimated_formatted_qty = round(quantity * 0.95, 3)
        
        # Calculate actual margin needed (with buffer)
        actual_contract_value = estimated_formatted_qty * price
        required_margin = actual_contract_value / leverage
        
        # Final validation: Do we have enough balance?
        if required_margin > available:
            logger.error(
                f"❌ Final check: need ${required_margin:.2f} margin (after formatting), "
                f"but only ${available:.2f} available. Skipping trade."
            )
            return
        
        logger.info(
            f"Opening SHORT {symbol}: margin=${position_size_usd:.2f}, leverage={leverage}x, "
            f"quantity={quantity:.6f} (estimated formatted: {estimated_formatted_qty:.6f})"
        )
        
        result = await self.dex.open_short(symbol, quantity, leverage)
        
        self.logger_module.record_open_position(
            symbol=symbol,
            side="short",
            entry_price=price,
            quantity=quantity,
            leverage=leverage,
        )
        
        logger.info(f"✅ Opened SHORT {symbol}: {quantity:.6f} @ {leverage}x")

    async def _execute_close(self, symbol: str, side: str):
        """Execute close position."""
        price = await self.dex.get_market_price(symbol)
        
        result = await self.dex.close_position(symbol, side)
        
        # Record close
        self.logger_module.record_close_position(symbol, side, price)
        
        logger.info(f"✅ Closed {side.upper()} {symbol}")

    def get_status(self) -> Dict:
        """Get agent status for API."""
        return {
            "agent_id": self.agent_id,
            "name": self.config["agent"]["name"],
            "is_running": self.is_running,
            "cycle_count": self.cycle_count,
            "runtime_minutes": int((datetime.now() - self.start_time).total_seconds() / 60),
        }

