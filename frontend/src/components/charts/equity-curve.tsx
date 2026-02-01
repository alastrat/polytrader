'use client';

import { useMemo } from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { formatCurrency, formatDate } from '@/lib/utils';
import type { DailySnapshot } from '@/types';

interface EquityCurveProps {
  snapshots?: DailySnapshot[];
  isLoading?: boolean;
  title?: string;
  height?: number;
}

// Generate mock data for demonstration
function generateMockData(): DailySnapshot[] {
  const data: DailySnapshot[] = [];
  let capital = 10000;
  const now = new Date();

  for (let i = 30; i >= 0; i--) {
    const date = new Date(now);
    date.setDate(date.getDate() - i);

    // Random daily change between -3% and +5%
    const change = (Math.random() - 0.4) * 0.05;
    capital = capital * (1 + change);

    data.push({
      date: date.toISOString().split('T')[0],
      ending_capital: capital.toFixed(2),
      starting_capital: (capital / (1 + change)).toFixed(2),
      total_pnl: (capital - 10000).toFixed(2),
      realized_pnl: ((capital - 10000) * 0.7).toFixed(2),
      unrealized_pnl: ((capital - 10000) * 0.3).toFixed(2),
      num_trades: Math.floor(Math.random() * 10),
      win_rate: (50 + Math.random() * 30).toFixed(1),
    });
  }

  return data;
}

export function EquityCurve({
  snapshots,
  isLoading = false,
  title = 'Equity Curve',
  height = 300,
}: EquityCurveProps) {
  const data = useMemo(() => {
    if (snapshots && snapshots.length > 0) {
      return snapshots
        .map((s) => ({
          date: s.date,
          value: parseFloat(s.ending_capital || '0'),
          pnl: parseFloat(s.total_pnl || '0'),
        }))
        .reverse();
    }
    return generateMockData().map((s) => ({
      date: s.date,
      value: parseFloat(s.ending_capital || '0'),
      pnl: parseFloat(s.total_pnl || '0'),
    }));
  }, [snapshots]);

  const isPositive = data.length > 0 && data[data.length - 1].pnl >= 0;

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>{title}</CardTitle>
        </CardHeader>
        <CardContent>
          <Skeleton className="w-full" style={{ height }} />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <ResponsiveContainer width="100%" height={height}>
          <AreaChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
            <defs>
              <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                <stop
                  offset="5%"
                  stopColor={isPositive ? '#0ecb81' : '#f6465d'}
                  stopOpacity={0.3}
                />
                <stop
                  offset="95%"
                  stopColor={isPositive ? '#0ecb81' : '#f6465d'}
                  stopOpacity={0}
                />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#2b3139" vertical={false} />
            <XAxis
              dataKey="date"
              tick={{ fill: '#848e9c', fontSize: 12 }}
              tickLine={{ stroke: '#2b3139' }}
              axisLine={{ stroke: '#2b3139' }}
              tickFormatter={(value) => formatDate(value, 'MMM d')}
            />
            <YAxis
              tick={{ fill: '#848e9c', fontSize: 12 }}
              tickLine={{ stroke: '#2b3139' }}
              axisLine={{ stroke: '#2b3139' }}
              tickFormatter={(value) => formatCurrency(value, 'USD', { notation: 'compact' })}
              width={60}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#1e2329',
                border: '1px solid #2b3139',
                borderRadius: '8px',
                color: '#eaecef',
              }}
              labelFormatter={(label) => formatDate(label, 'MMM d, yyyy')}
              formatter={(value: number) => [formatCurrency(value), 'Value']}
            />
            <Area
              type="monotone"
              dataKey="value"
              stroke={isPositive ? '#0ecb81' : '#f6465d'}
              strokeWidth={2}
              fillOpacity={1}
              fill="url(#colorValue)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
}
