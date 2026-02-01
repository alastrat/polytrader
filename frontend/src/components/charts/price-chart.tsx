'use client';

import { useEffect, useRef, useMemo } from 'react';
import { createChart, ColorType, IChartApi, ISeriesApi, LineData, Time } from 'lightweight-charts';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';

interface PriceChartProps {
  data?: { time: string; value: number }[];
  title?: string;
  height?: number;
  isLoading?: boolean;
  color?: 'success' | 'danger' | 'accent';
}

// Generate mock price data
function generateMockPriceData(): { time: string; value: number }[] {
  const data: { time: string; value: number }[] = [];
  const now = new Date();
  let price = 0.45 + Math.random() * 0.1;

  for (let i = 30; i >= 0; i--) {
    const date = new Date(now);
    date.setDate(date.getDate() - i);

    // Random walk
    price = price + (Math.random() - 0.48) * 0.02;
    price = Math.max(0.1, Math.min(0.9, price));

    data.push({
      time: date.toISOString().split('T')[0],
      value: price,
    });
  }

  return data;
}

export function PriceChart({
  data,
  title = 'Price History',
  height = 300,
  isLoading = false,
  color = 'accent',
}: PriceChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<'Area'> | null>(null);

  const displayData = useMemo(() => {
    if (data && data.length > 0) return data;
    return generateMockPriceData();
  }, [data]);

  const chartColor = useMemo(() => {
    switch (color) {
      case 'success':
        return '#0ecb81';
      case 'danger':
        return '#f6465d';
      default:
        return '#f0b90b';
    }
  }, [color]);

  useEffect(() => {
    if (!chartContainerRef.current || isLoading) return;

    // Create chart
    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: 'transparent' },
        textColor: '#848e9c',
      },
      grid: {
        vertLines: { color: '#2b3139' },
        horzLines: { color: '#2b3139' },
      },
      width: chartContainerRef.current.clientWidth,
      height,
      rightPriceScale: {
        borderColor: '#2b3139',
      },
      timeScale: {
        borderColor: '#2b3139',
        timeVisible: true,
      },
      crosshair: {
        vertLine: {
          color: '#848e9c',
          width: 1,
          style: 2,
        },
        horzLine: {
          color: '#848e9c',
          width: 1,
          style: 2,
        },
      },
    });

    chartRef.current = chart;

    // Create area series
    const series = chart.addAreaSeries({
      lineColor: chartColor,
      topColor: `${chartColor}40`,
      bottomColor: `${chartColor}00`,
      lineWidth: 2,
    });

    seriesRef.current = series;

    // Set data
    const formattedData: LineData[] = displayData.map((d) => ({
      time: d.time as Time,
      value: d.value,
    }));
    series.setData(formattedData);

    // Fit content
    chart.timeScale().fitContent();

    // Handle resize
    const handleResize = () => {
      if (chartContainerRef.current) {
        chart.applyOptions({ width: chartContainerRef.current.clientWidth });
      }
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      chart.remove();
    };
  }, [displayData, height, isLoading, chartColor]);

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-base">{title}</CardTitle>
        </CardHeader>
        <CardContent>
          <Skeleton className="w-full" style={{ height }} />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-base">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <div ref={chartContainerRef} className="w-full" style={{ height }} />
      </CardContent>
    </Card>
  );
}
