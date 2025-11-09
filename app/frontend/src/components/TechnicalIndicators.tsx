"use client";

import React from "react";
import useSWR from "swr";
import { api } from "@/lib/api";
import { fmtPercent } from "@/lib/utils/formatters";
import { getCoinIcon } from "@/lib/utils/coinIcons";
import type { TechnicalIndicator, TechnicalSignal } from "@/types";

interface TechnicalIndicatorsProps {
  agentId: string;
  symbol?: string;
}

export function TechnicalIndicators({ agentId, symbol }: TechnicalIndicatorsProps) {
  const { data: indicatorsData, isLoading } = useSWR(
    `/api/agents/${agentId}/technical-indicators${symbol ? `?symbol=${symbol}` : ''}`,
    () => api.getTechnicalIndicators(agentId, symbol, '3m', 100),
    { refreshInterval: 10000 }
  );

  const { data: signals } = useSWR(
    `/api/agents/${agentId}/technical-signals`,
    () => api.getTechnicalSignals(agentId, 10),
    { refreshInterval: 10000 }
  );

  // Transform the indicators data from object to array format
  const indicators = indicatorsData ? Object.entries(indicatorsData).map(([symbol, data]: [string, TechnicalIndicator]) => ({
    symbol,
    ...data,
    timeframe: '3m',
    timestamp: new Date().toISOString()
  })) : [];

  if (isLoading) {
    return (
      <div className="text-center py-8" style={{ color: "var(--muted-text)" }}>
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-current mx-auto"></div>
        <p className="text-xs mt-2">Loading indicators...</p>
      </div>
    );
  }

  if (!indicators || indicators.length === 0) {
    return (
      <div className="text-center py-12" style={{ color: "var(--muted-text)" }}>
        <div className="text-4xl mb-2 opacity-50">📊</div>
        <p className="text-sm">No technical indicators available</p>
        <p className="text-xs mt-1">Indicators will appear during trading cycles</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Signals Section */}
      {signals && signals.length > 0 && (
        <div>
          <h3 className="text-xs font-semibold mb-2 uppercase tracking-wider" style={{ color: "var(--foreground)" }}>
            Recent Signals
          </h3>
          <div className="space-y-2">
            {signals.slice(0, 5).map((signal: TechnicalSignal, index: number) => (
              <div
                key={index}
                className="rounded border p-2 text-[11px]"
                style={{
                  borderColor: getSignalColor(signal.signal_type),
                  background: getSignalBackground(signal.signal_type),
                }}
              >
                <div className="flex items-center justify-between mb-1">
                  <div className="flex items-center gap-1">
                    {getCoinIcon(signal.symbol) && (
                      <img
                        src={getCoinIcon(signal.symbol)}
                        alt={signal.symbol}
                        className="w-3 h-3"
                      />
                    )}
                    <span className="font-bold">{signal.symbol}</span>
                    <span
                      className="px-1 py-0.5 rounded text-[10px] font-bold uppercase"
                      style={{ color: getSignalColor(signal.signal_type) }}
                    >
                      {signal.signal_type.replace('_', ' ')}
                    </span>
                  </div>
                  <span className="tabular-nums">
                    {fmtPercent(signal.confidence / 100)}
                  </span>
                </div>
                <p className="text-[10px]" style={{ color: "var(--muted-text)" }}>
                  {signal.reasoning}
                </p>
                <div className="text-[10px] mt-1" style={{ color: "var(--muted-text)" }}>
                  {new Date(signal.timestamp).toLocaleString()}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Indicators Section */}
      <div>
        <h3 className="text-xs font-semibold mb-2 uppercase tracking-wider" style={{ color: "var(--foreground)" }}>
          Current Indicators
        </h3>
        <div className="grid grid-cols-1 gap-2">
          {indicators.map((indicator: TechnicalIndicator & { symbol: string; timeframe: string; timestamp: string }, index: number) => (
            <div
              key={index}
              className="rounded border p-2 text-[11px]"
              style={{
                borderColor: "var(--chip-border)",
                background: "rgba(255, 255, 255, 0.02)",
              }}
            >
              <div className="flex items-center justify-between mb-2">
                <div className="flex items-center gap-1">
                  {getCoinIcon(indicator.symbol) && (
                    <img
                      src={getCoinIcon(indicator.symbol)}
                      alt={indicator.symbol}
                      className="w-4 h-4"
                    />
                  )}
                  <span className="font-bold">{indicator.symbol}</span>
                  <span className="text-[10px]" style={{ color: "var(--muted-text)" }}>
                    {indicator.timeframe}
                  </span>
                </div>
                <span className="font-bold tabular-nums">
                  ${indicator.price.toFixed(2)}
                </span>
              </div>

              <div className="grid grid-cols-2 gap-x-4 gap-y-1">
                {indicator.rsi && (
                  <>
                    <span style={{ color: "var(--muted-text)" }}>RSI:</span>
                    <span className="tabular-nums" style={{ color: getRSIColor(indicator.rsi) }}>
                      {indicator.rsi.toFixed(2)}
                    </span>
                  </>
                )}
                
                {indicator.macd && (
                  <>
                    <span style={{ color: "var(--muted-text)" }}>MACD:</span>
                    <span className="tabular-nums" style={{ color: getMACDColor(indicator.macd) }}>
                      {indicator.macd.toFixed(4)}
                    </span>
                  </>
                )}

                {indicator.ema_20 && (
                  <>
                    <span style={{ color: "var(--muted-text)" }}>EMA20:</span>
                    <span className="tabular-nums" style={{ color: getTrendColor(indicator.price, indicator.ema_20) }}>
                      ${indicator.ema_20.toFixed(2)}
                    </span>
                  </>
                )}

                {indicator.ema_50 && (
                  <>
                    <span style={{ color: "var(--muted-text)" }}>EMA50:</span>
                    <span className="tabular-nums" style={{ color: getTrendColor(indicator.price, indicator.ema_50) }}>
                      ${indicator.ema_50.toFixed(2)}
                    </span>
                  </>
                )}

                {indicator.volume && (
                  <>
                    <span style={{ color: "var(--muted-text)" }}>Volume:</span>
                    <span className="tabular-nums">
                      {(indicator.volume / 1000000).toFixed(2)}M
                    </span>
                  </>
                )}

                {indicator.signal && (
                  <>
                    <span style={{ color: "var(--muted-text)" }}>Signal:</span>
                    <span className="font-bold" style={{ color: getSignalColor(indicator.signal) }}>
                      {indicator.signal.toUpperCase()}
                    </span>
                  </>
                )}
              </div>

              {indicator.trend && (
                <div className="mt-2 pt-1 border-t" style={{ borderColor: "var(--panel-border)" }}>
                  <span className="text-[10px]" style={{ color: "var(--muted-text)" }}>
                    Trend: <span style={{ color: getTrendColor(indicator.trend) }}>{indicator.trend}</span>
                  </span>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// Helper functions for styling
function getSignalColor(signalType: string): string {
  switch (signalType) {
    case 'strong_buy':
      return '#22c55e';
    case 'buy':
      return '#16a34a';
    case 'strong_sell':
      return '#ef4444';
    case 'sell':
      return '#dc2626';
    default:
      return 'var(--muted-text)';
  }
}

function getSignalBackground(signalType: string): string {
  switch (signalType) {
    case 'strong_buy':
      return 'rgba(34, 197, 94, 0.1)';
    case 'buy':
      return 'rgba(22, 163, 74, 0.1)';
    case 'strong_sell':
      return 'rgba(239, 68, 68, 0.1)';
    case 'sell':
      return 'rgba(220, 38, 38, 0.1)';
    default:
      return 'rgba(100, 116, 139, 0.1)';
  }
}

function getRSIColor(rsi: number): string {
  if (rsi > 70) return '#ef4444'; // Overbought
  if (rsi < 30) return '#22c55e'; // Oversold
  return 'var(--foreground)';
}

function getMACDColor(macd: number): string {
  if (macd > 0) return '#22c55e'; // Bullish
  if (macd < 0) return '#ef4444'; // Bearish
  return 'var(--foreground)';
}

function getTrendColor(price: number, ema: number): string;
function getTrendColor(trend: string): string;
function getTrendColor(arg1: number | string, arg2?: number): string {
  if (typeof arg1 === 'string') {
    switch (arg1.toLowerCase()) {
      case 'bullish':
        return '#22c55e';
      case 'bearish':
        return '#ef4444';
      default:
        return 'var(--foreground)';
    }
  }
  
  if (typeof arg1 === 'number' && typeof arg2 === 'number') {
    return arg1 > arg2 ? '#22c55e' : '#ef4444';
  }
  
  return 'var(--foreground)';
}