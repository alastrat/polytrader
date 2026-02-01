'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import {
  ArrowLeft,
  TrendingUp,
  TrendingDown,
  ExternalLink,
  Clock,
  Target,
  AlertTriangle,
} from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { PriceChart } from '@/components/charts';
import { formatCurrency, formatPercent, formatDate, cn } from '@/lib/utils';
import type { Position, Order } from '@/types';

// Mock position data
const mockPosition: Position = {
  id: '1',
  bot_id: '1',
  market_id: '1',
  outcome_id: '1a',
  side: 'buy',
  quantity: '100',
  avg_entry_price: '0.45',
  current_price: '0.52',
  unrealized_pnl: '7',
  status: 'open',
  created_at: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString(),
};

// Mock orders for this position
const mockOrders: Order[] = [
  {
    id: '1',
    position_id: '1',
    bot_id: '1',
    market_id: '1',
    outcome_id: '1a',
    side: 'buy',
    type: 'limit',
    quantity: '50',
    price: '0.44',
    filled_quantity: '50',
    status: 'filled',
    created_at: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString(),
  },
  {
    id: '2',
    position_id: '1',
    bot_id: '1',
    market_id: '1',
    outcome_id: '1a',
    side: 'buy',
    type: 'limit',
    quantity: '50',
    price: '0.46',
    filled_quantity: '50',
    status: 'filled',
    created_at: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toISOString(),
  },
];

interface PositionDetailPageProps {
  params: { id: string };
}

export default function PositionDetailPage({ params }: PositionDetailPageProps) {
  const { id } = params;
  const router = useRouter();
  const [isClosing, setIsClosing] = useState(false);

  // Using mock data
  const position = mockPosition;
  const orders = mockOrders;

  const pnl = parseFloat(position.unrealized_pnl || '0');
  const entryPrice = parseFloat(position.avg_entry_price);
  const currentPrice = parseFloat(position.current_price || '0');
  const quantity = parseFloat(position.quantity);
  const pnlPct = entryPrice > 0 ? ((currentPrice - entryPrice) / entryPrice) * 100 : 0;
  const isPositive = pnl >= 0;
  const positionValue = quantity * currentPrice;
  const costBasis = quantity * entryPrice;

  const handleClose = async () => {
    setIsClosing(true);
    // Simulate API call
    await new Promise((resolve) => setTimeout(resolve, 1000));
    toast.success(`Position closed (${isPositive ? '+' : ''}${formatCurrency(pnl)})`);
    router.push('/positions');
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-4">
          <Button variant="ghost" size="icon" asChild>
            <Link href="/positions">
              <ArrowLeft className="h-5 w-5" />
            </Link>
          </Button>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold text-foreground">
                Position #{id.slice(0, 8)}
              </h1>
              <Badge variant={position.status === 'open' ? 'success' : 'secondary'}>
                {position.status.toUpperCase()}
              </Badge>
            </div>
            <p className="text-foreground-muted">
              Market #{position.market_id} · Opened {formatDate(position.created_at || new Date().toISOString(), 'MMM d, yyyy')}
            </p>
          </div>
        </div>

        {position.status === 'open' && (
          <AlertDialog>
            <AlertDialogTrigger asChild>
              <Button variant="destructive">Close Position</Button>
            </AlertDialogTrigger>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>Close Position</AlertDialogTitle>
                <AlertDialogDescription>
                  Are you sure you want to close this position at market price?
                </AlertDialogDescription>
              </AlertDialogHeader>
              <div className="py-4">
                <div className="p-4 rounded-lg bg-background-tertiary space-y-2">
                  <div className="flex justify-between">
                    <span className="text-foreground-muted">Current Price</span>
                    <span className="font-medium tabular-nums">${currentPrice.toFixed(4)}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-foreground-muted">Quantity</span>
                    <span className="font-medium tabular-nums">{quantity}</span>
                  </div>
                  <div className="flex justify-between pt-2 border-t border-border">
                    <span className="text-foreground-muted">Estimated P&L</span>
                    <span className={cn('font-bold tabular-nums', isPositive ? 'text-success' : 'text-danger')}>
                      {formatCurrency(pnl)} ({formatPercent(pnlPct)})
                    </span>
                  </div>
                </div>
              </div>
              <AlertDialogFooter>
                <AlertDialogCancel>Cancel</AlertDialogCancel>
                <AlertDialogAction
                  onClick={handleClose}
                  disabled={isClosing}
                  className="bg-danger hover:bg-danger/90"
                >
                  {isClosing ? 'Closing...' : 'Close Position'}
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        )}
      </div>

      {/* Stats Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted flex items-center gap-2">
              <Target className="h-4 w-4" />
              Side
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Badge
              variant={position.side === 'buy' ? 'success' : 'destructive'}
              className="text-lg px-3 py-1"
            >
              {position.side === 'buy' ? 'LONG' : 'SHORT'}
            </Badge>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Position Value
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold tabular-nums">{formatCurrency(positionValue)}</p>
            <p className="text-sm text-foreground-muted">
              {quantity} shares @ ${currentPrice.toFixed(4)}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Cost Basis
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold tabular-nums">{formatCurrency(costBasis)}</p>
            <p className="text-sm text-foreground-muted">
              Avg entry: ${entryPrice.toFixed(4)}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Unrealized P&L
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              {isPositive ? (
                <TrendingUp className="h-5 w-5 text-success" />
              ) : (
                <TrendingDown className="h-5 w-5 text-danger" />
              )}
              <p className={cn('text-2xl font-bold tabular-nums', isPositive ? 'text-success' : 'text-danger')}>
                {formatCurrency(pnl)}
              </p>
            </div>
            <p className={cn('text-sm tabular-nums', isPositive ? 'text-success' : 'text-danger')}>
              {formatPercent(pnlPct)}
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Price Progress */}
      <Card>
        <CardHeader>
          <CardTitle>Price Movement</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div className="flex justify-between text-sm">
              <span className="text-foreground-muted">Entry: ${entryPrice.toFixed(4)}</span>
              <span className="text-foreground-muted">Current: ${currentPrice.toFixed(4)}</span>
            </div>
            <div className="relative">
              <Progress
                value={Math.min(Math.max((currentPrice / entryPrice) * 50, 0), 100)}
                className="h-3"
                indicatorClassName={isPositive ? 'bg-success' : 'bg-danger'}
              />
              <div
                className="absolute top-0 h-3 w-0.5 bg-foreground-muted"
                style={{ left: '50%' }}
              />
            </div>
            <div className="flex justify-between text-xs text-foreground-muted">
              <span>-50%</span>
              <span>Entry</span>
              <span>+50%</span>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Price Chart */}
      <Card>
        <CardHeader>
          <CardTitle>Price History</CardTitle>
        </CardHeader>
        <CardContent>
          <PriceChart height={300} />
        </CardContent>
      </Card>

      {/* Orders Table */}
      <Card>
        <CardHeader>
          <CardTitle>Order History</CardTitle>
        </CardHeader>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Type</TableHead>
              <TableHead>Side</TableHead>
              <TableHead>Quantity</TableHead>
              <TableHead>Price</TableHead>
              <TableHead>Filled</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Date</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {orders.map((order) => (
              <TableRow key={order.id}>
                <TableCell className="capitalize">{order.type}</TableCell>
                <TableCell>
                  <Badge variant={order.side === 'buy' ? 'success' : 'destructive'}>
                    {order.side.toUpperCase()}
                  </Badge>
                </TableCell>
                <TableCell className="tabular-nums">{order.quantity}</TableCell>
                <TableCell className="tabular-nums">${order.price}</TableCell>
                <TableCell className="tabular-nums">{order.filled_quantity || '0'}</TableCell>
                <TableCell>
                  <Badge
                    variant={
                      order.status === 'filled'
                        ? 'success'
                        : order.status === 'pending'
                          ? 'warning'
                          : 'secondary'
                    }
                  >
                    {order.status}
                  </Badge>
                </TableCell>
                <TableCell className="text-foreground-muted">
                  {formatDate(order.created_at || new Date().toISOString(), 'MMM d, HH:mm')}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
    </div>
  );
}
