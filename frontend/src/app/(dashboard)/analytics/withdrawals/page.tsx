'use client';

import { useState } from 'react';
import Link from 'next/link';
import {
  Clock,
  CheckCircle,
  XCircle,
  AlertCircle,
  ArrowUpRight,
  ExternalLink,
  Plus,
} from 'lucide-react';
import { toast } from 'sonner';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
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
import { Skeleton } from '@/components/ui/skeleton';
import { useBots, useWithdrawals, useRequestWithdrawal, usePerformance } from '@/lib/hooks';
import { formatCurrency, formatDate, truncateAddress } from '@/lib/utils';
import type { WithdrawalStatus } from '@/types';

function getStatusBadge(status: WithdrawalStatus) {
  switch (status) {
    case 'completed':
      return (
        <Badge variant="success" className="gap-1">
          <CheckCircle className="h-3 w-3" />
          Completed
        </Badge>
      );
    case 'processing':
      return (
        <Badge variant="warning" className="gap-1">
          <AlertCircle className="h-3 w-3" />
          Processing
        </Badge>
      );
    case 'pending':
      return (
        <Badge variant="outline" className="gap-1">
          <Clock className="h-3 w-3" />
          Pending
        </Badge>
      );
    case 'failed':
      return (
        <Badge variant="destructive" className="gap-1">
          <XCircle className="h-3 w-3" />
          Failed
        </Badge>
      );
    default:
      return <Badge variant="outline">{status}</Badge>;
  }
}

export default function WithdrawalsPage() {
  const { data: bots, isLoading: botsLoading } = useBots();
  const firstBotId = bots?.[0]?.id || '';
  const { data: withdrawalsData, isLoading: withdrawalsLoading } = useWithdrawals(firstBotId);
  const { data: performance, isLoading: perfLoading } = usePerformance(firstBotId);
  const requestWithdrawal = useRequestWithdrawal();

  const isLoading = botsLoading || withdrawalsLoading || perfLoading;

  const withdrawals = withdrawalsData || [];
  const totalWithdrawn = withdrawals
    .filter((w) => w.status === 'completed')
    .reduce((sum, w) => sum + parseFloat(w.amount), 0);
  const pendingAmount = withdrawals
    .filter((w) => w.status === 'pending' || w.status === 'processing')
    .reduce((sum, w) => sum + parseFloat(w.amount), 0);

  // Get available balance from performance data
  const availableBalance = performance?.current_capital ? parseFloat(performance.current_capital) : 0;
  const totalPnL = performance?.total_pnl ? parseFloat(performance.total_pnl) : 0;
  const withdrawableAmount = totalPnL > 0 ? totalPnL * 0.5 : 0; // 50% of profit

  const handleWithdraw = async () => {
    if (!firstBotId) {
      toast.error('No bot selected');
      return;
    }
    if (withdrawableAmount <= 0) {
      toast.error('No profits available to withdraw');
      return;
    }

    try {
      const result = await requestWithdrawal.mutateAsync(firstBotId);
      if (result.status === 'calculated') {
        toast.success(`Withdrawal of ${formatCurrency(parseFloat(result.withdrawable || '0'))} requested`);
      } else {
        toast.error(result.reason || 'Withdrawal not available');
      }
    } catch (error) {
      toast.error('Failed to request withdrawal');
    }
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-8 w-48" />
        <div className="grid gap-4 sm:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <Skeleton key={i} className="h-24" />
          ))}
        </div>
        <Skeleton className="h-96" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Analytics</h1>
          <p className="text-foreground-muted">Manage profit withdrawals</p>
        </div>
        <AlertDialog>
          <AlertDialogTrigger asChild>
            <Button disabled={withdrawableAmount <= 0}>
              <Plus className="mr-2 h-4 w-4" />
              Request Withdrawal
            </Button>
          </AlertDialogTrigger>
          <AlertDialogContent>
            <AlertDialogHeader>
              <AlertDialogTitle>Request Withdrawal</AlertDialogTitle>
              <AlertDialogDescription>
                Withdraw available profits to your connected wallet
              </AlertDialogDescription>
            </AlertDialogHeader>
            <div className="py-4">
              <div className="p-4 rounded-lg bg-background-tertiary space-y-2">
                <div className="flex justify-between">
                  <span className="text-foreground-muted">Current Balance</span>
                  <span className="font-medium">{formatCurrency(availableBalance)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-foreground-muted">Total Profit</span>
                  <span className="font-medium">{formatCurrency(totalPnL)}</span>
                </div>
                <div className="flex justify-between pt-2 border-t border-border">
                  <span className="text-foreground-muted">Withdrawable (50%)</span>
                  <span className="font-bold text-success">{formatCurrency(withdrawableAmount)}</span>
                </div>
              </div>
            </div>
            <AlertDialogFooter>
              <AlertDialogCancel>Cancel</AlertDialogCancel>
              <AlertDialogAction
                onClick={handleWithdraw}
                disabled={requestWithdrawal.isPending}
              >
                <ArrowUpRight className="mr-2 h-4 w-4" />
                {requestWithdrawal.isPending ? 'Processing...' : 'Withdraw'}
              </AlertDialogAction>
            </AlertDialogFooter>
          </AlertDialogContent>
        </AlertDialog>
      </div>

      {/* Stats */}
      <div className="grid gap-4 sm:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Total Withdrawn
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-success">{formatCurrency(totalWithdrawn)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Pending
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-accent">{formatCurrency(pendingAmount)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Available
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold">{formatCurrency(availableBalance)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-foreground-muted">
              Withdrawable
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-success">{formatCurrency(withdrawableAmount)}</p>
          </CardContent>
        </Card>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="withdrawals">
        <TabsList>
          <TabsTrigger value="performance" asChild>
            <Link href="/analytics">Performance</Link>
          </TabsTrigger>
          <TabsTrigger value="trades" asChild>
            <Link href="/analytics/trades">Trades</Link>
          </TabsTrigger>
          <TabsTrigger value="withdrawals">Withdrawals</TabsTrigger>
        </TabsList>
      </Tabs>

      {/* Table */}
      <Card>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Amount</TableHead>
              <TableHead>Destination</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Requested</TableHead>
              <TableHead>Completed</TableHead>
              <TableHead>Transaction</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {withdrawals.map((withdrawal) => (
              <TableRow key={withdrawal.id}>
                <TableCell className="font-medium tabular-nums">
                  {formatCurrency(parseFloat(withdrawal.amount))}
                </TableCell>
                <TableCell className="font-mono text-sm">
                  {truncateAddress(withdrawal.destination_address, 6)}
                </TableCell>
                <TableCell>{getStatusBadge(withdrawal.status)}</TableCell>
                <TableCell className="text-foreground-muted">
                  {formatDate(withdrawal.requested_at, 'MMM d, HH:mm')}
                </TableCell>
                <TableCell className="text-foreground-muted">
                  {withdrawal.completed_at
                    ? formatDate(withdrawal.completed_at, 'MMM d, HH:mm')
                    : '-'}
                </TableCell>
                <TableCell>
                  {withdrawal.tx_hash ? (
                    <a
                      href={`https://polygonscan.com/tx/${withdrawal.tx_hash}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-1 text-accent hover:underline"
                    >
                      {truncateAddress(withdrawal.tx_hash, 4)}
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  ) : (
                    '-'
                  )}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Card>
    </div>
  );
}
