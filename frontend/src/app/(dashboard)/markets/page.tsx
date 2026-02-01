'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Search, RefreshCw, Store, TrendingUp, TrendingDown, ExternalLink } from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { useMarketsPolling, useSyncMarkets, useMarketCategories } from '@/lib/hooks';
import { formatCompactNumber, truncateText } from '@/lib/utils';
import type { Market } from '@/types';

interface MarketCardProps {
  market: Market;
}

function MarketCard({ market }: MarketCardProps) {
  const yesOutcome = market.outcomes.find((o) => o.name === 'Yes');
  const noOutcome = market.outcomes.find((o) => o.name === 'No');
  const yesPrice = parseFloat(yesOutcome?.current_price || '0');
  const noPrice = parseFloat(noOutcome?.current_price || '0');

  return (
    <Link href={`/markets/${market.id}`}>
      <Card className="h-full hover:border-border-light transition-colors cursor-pointer">
        <CardHeader className="pb-3">
          <div className="flex items-start justify-between gap-2">
            <CardTitle className="text-base font-medium leading-tight">
              {truncateText(market.question, 80)}
            </CardTitle>
            <Badge variant="outline">{market.category}</Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div className="p-3 rounded-lg bg-success-muted">
              <p className="text-xs text-foreground-muted mb-1">Yes</p>
              <p className="text-xl font-bold text-success tabular-nums">
                {(yesPrice * 100).toFixed(0)}%
              </p>
            </div>
            <div className="p-3 rounded-lg bg-danger-muted">
              <p className="text-xs text-foreground-muted mb-1">No</p>
              <p className="text-xl font-bold text-danger tabular-nums">
                {(noPrice * 100).toFixed(0)}%
              </p>
            </div>
          </div>

          <div className="flex justify-between text-sm text-foreground-muted">
            <span>24h Volume: ${formatCompactNumber(parseFloat(market.volume_24h || '0'))}</span>
            <span>Liquidity: ${formatCompactNumber(parseFloat(market.liquidity || '0'))}</span>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}

export default function MarketsPage() {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState<string>('all');

  const { data: markets, isLoading } = useMarketsPolling({
    category: category !== 'all' ? category : undefined,
    search: search || undefined,
  });
  const { data: categories } = useMarketCategories();
  const syncMarkets = useSyncMarkets();

  const marketsList = markets || [];
  const categoryList = categories || ['Crypto', 'Politics', 'Economics', 'Sports'];

  const filteredMarkets = marketsList.filter((m) => {
    const matchesSearch = !search || m.question.toLowerCase().includes(search.toLowerCase());
    const matchesCategory = category === 'all' || m.category === category;
    return matchesSearch && matchesCategory;
  });

  const handleSync = async () => {
    try {
      await syncMarkets.mutateAsync();
      toast.success('Markets synced successfully');
    } catch (error) {
      toast.error('Failed to sync markets');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Markets</h1>
          <p className="text-foreground-muted">
            Browse and monitor prediction markets
          </p>
        </div>
        <Button
          variant="outline"
          onClick={handleSync}
          loading={syncMarkets.isPending}
        >
          <RefreshCw className="mr-2 h-4 w-4" />
          Sync Markets
        </Button>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-foreground-muted" />
          <Input
            placeholder="Search markets..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-10"
          />
        </div>
        <Select value={category} onValueChange={setCategory}>
          <SelectTrigger className="w-full sm:w-48">
            <SelectValue placeholder="Category" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Categories</SelectItem>
            {categoryList.map((cat) => (
              <SelectItem key={cat} value={cat}>
                {cat}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Markets Grid */}
      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <Skeleton key={i} className="h-48" />
          ))}
        </div>
      ) : filteredMarkets.length === 0 ? (
        <div className="text-center py-16">
          <Store className="h-16 w-16 mx-auto text-foreground-muted mb-4" />
          <h2 className="text-xl font-semibold mb-2">No markets found</h2>
          <p className="text-foreground-muted">
            Try adjusting your search or sync new markets
          </p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {filteredMarkets.map((market) => (
            <MarketCard key={market.id} market={market} />
          ))}
        </div>
      )}
    </div>
  );
}
