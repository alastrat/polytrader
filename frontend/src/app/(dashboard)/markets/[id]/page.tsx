'use client';

import { useState } from 'react';
import Link from 'next/link';
import {
  ArrowLeft,
  ExternalLink,
  Clock,
  TrendingUp,
  BarChart3,
  Droplets,
} from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Progress } from '@/components/ui/progress';
import { Skeleton } from '@/components/ui/skeleton';
import { Orderbook } from '@/components/markets';
import { PriceChart } from '@/components/charts';
import { useMarketPolling } from '@/lib/hooks';
import { formatCompactNumber, formatDate, cn } from '@/lib/utils';
import type { MarketOutcome } from '@/types';

interface OutcomeCardProps {
  outcome: MarketOutcome;
  isSelected: boolean;
  onSelect: () => void;
}

function OutcomeCard({ outcome, isSelected, onSelect }: OutcomeCardProps) {
  const price = parseFloat(outcome.current_price || '0');
  const isYes = outcome.name.toLowerCase() === 'yes';

  return (
    <button
      onClick={onSelect}
      className={cn(
        'w-full p-4 rounded-lg border-2 transition-all text-left',
        isSelected
          ? isYes
            ? 'border-success bg-success-muted'
            : 'border-danger bg-danger-muted'
          : 'border-border hover:border-border-light bg-background-tertiary'
      )}
    >
      <div className="flex items-center justify-between mb-2">
        <span className="font-semibold text-lg">{outcome.name}</span>
        <Badge variant={isYes ? 'success' : 'destructive'}>
          {(price * 100).toFixed(0)}%
        </Badge>
      </div>
      <Progress
        value={price * 100}
        className="h-2"
        indicatorClassName={isYes ? 'bg-success' : 'bg-danger'}
      />
      <p className="text-sm text-foreground-muted mt-2">
        ${price.toFixed(2)} per share
      </p>
    </button>
  );
}

interface MarketDetailPageProps {
  params: { id: string };
}

export default function MarketDetailPage({ params }: MarketDetailPageProps) {
  const { id } = params;
  const [selectedOutcome, setSelectedOutcome] = useState<string | null>(null);

  const { data: market, isLoading } = useMarketPolling(id);

  if (isLoading || !market) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-10 w-96" />
        <div className="grid gap-4 sm:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <Skeleton className="h-96" />
      </div>
    );
  }

  const yesOutcome = market.outcomes?.find((o) => o.name === 'Yes');
  const noOutcome = market.outcomes?.find((o) => o.name === 'No');

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start gap-4">
        <Button variant="ghost" size="icon" asChild>
          <Link href="/markets">
            <ArrowLeft className="h-5 w-5" />
          </Link>
        </Button>
        <div className="flex-1">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold text-foreground">
                {market.question}
              </h1>
              <div className="flex items-center gap-3 mt-2">
                <Badge variant="outline">{market.category}</Badge>
                {market.tags?.map((tag) => (
                  <Badge key={tag} variant="secondary">
                    {tag}
                  </Badge>
                ))}
              </div>
            </div>
            <Button variant="outline" size="sm" asChild>
              <a
                href={`https://polymarket.com`}
                target="_blank"
                rel="noopener noreferrer"
              >
                <ExternalLink className="mr-2 h-4 w-4" />
                Polymarket
              </a>
            </Button>
          </div>
        </div>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted flex items-center gap-2">
              <BarChart3 className="h-4 w-4" />
              24h Volume
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">
              ${formatCompactNumber(parseFloat(market.volume_24h || '0'))}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted flex items-center gap-2">
              <Droplets className="h-4 w-4" />
              Liquidity
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">
              ${formatCompactNumber(parseFloat(market.liquidity || '0'))}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-success" />
              Yes Price
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-success">
              {((parseFloat(yesOutcome?.current_price || '0')) * 100).toFixed(0)}%
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted flex items-center gap-2">
              <Clock className="h-4 w-4" />
              End Date
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-lg font-bold">
              {market.end_date ? formatDate(market.end_date, 'MMM d, yyyy') : 'N/A'}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Main content */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left column - Chart and Description */}
        <div className="lg:col-span-2 space-y-6">
          <Tabs defaultValue="yes">
            <TabsList>
              <TabsTrigger value="yes">Yes Price</TabsTrigger>
              <TabsTrigger value="no">No Price</TabsTrigger>
            </TabsList>
            <TabsContent value="yes" className="mt-4">
              <PriceChart title="Yes Token Price" height={350} color="success" />
            </TabsContent>
            <TabsContent value="no" className="mt-4">
              <PriceChart title="No Token Price" height={350} color="danger" />
            </TabsContent>
          </Tabs>

          {/* Description */}
          <Card>
            <CardHeader>
              <CardTitle>Market Description</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-foreground-muted leading-relaxed">
                {market.description}
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Right column - Outcomes and Orderbook */}
        <div className="space-y-6">
          {/* Outcome Selection */}
          <Card>
            <CardHeader>
              <CardTitle>Outcomes</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {market.outcomes.map((outcome) => (
                <OutcomeCard
                  key={outcome.id}
                  outcome={outcome}
                  isSelected={selectedOutcome === outcome.id}
                  onSelect={() => setSelectedOutcome(outcome.id)}
                />
              ))}
            </CardContent>
          </Card>

          {/* Orderbook */}
          <Orderbook />
        </div>
      </div>
    </div>
  );
}
