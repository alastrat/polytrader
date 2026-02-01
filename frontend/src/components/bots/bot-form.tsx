'use client';

import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useAccount } from 'wagmi';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Slider } from '@/components/ui/slider';
import type { BotCreateInput } from '@/types';

const botSchema = z.object({
  name: z.string().min(1, 'Name is required').max(100, 'Name too long'),
  initial_capital: z.number().min(1, 'Capital must be greater than 0'),
  wallet_address: z.string().min(42, 'Invalid wallet address').max(42),
  mode: z.enum(['paper', 'live']),
  max_drawdown_pct: z.number().min(1).max(50),
  profit_withdrawal_pct: z.number().min(0).max(100),
});

type BotFormData = z.infer<typeof botSchema>;

interface BotFormProps {
  onSubmit: (data: BotCreateInput) => void;
  isLoading?: boolean;
  defaultValues?: Partial<BotFormData>;
}

export function BotForm({ onSubmit, isLoading, defaultValues }: BotFormProps) {
  const { address } = useAccount();

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
  } = useForm<BotFormData>({
    resolver: zodResolver(botSchema),
    defaultValues: {
      name: '',
      initial_capital: 1000,
      wallet_address: address || '',
      mode: 'paper',
      max_drawdown_pct: 20,
      profit_withdrawal_pct: 50,
      ...defaultValues,
    },
  });

  const maxDrawdown = watch('max_drawdown_pct');
  const profitWithdrawal = watch('profit_withdrawal_pct');
  const mode = watch('mode');

  const handleFormSubmit = (data: BotFormData) => {
    onSubmit(data);
  };

  return (
    <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-6">
      {/* Basic Info */}
      <Card>
        <CardHeader>
          <CardTitle>Basic Information</CardTitle>
          <CardDescription>
            Set up the basic configuration for your trading bot
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="name">Bot Name</Label>
            <Input
              id="name"
              placeholder="My Trading Bot"
              {...register('name')}
              error={!!errors.name}
            />
            {errors.name && (
              <p className="text-sm text-danger">{errors.name.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="initial_capital">Initial Capital (USDC)</Label>
            <Input
              id="initial_capital"
              type="number"
              placeholder="1000"
              {...register('initial_capital', { valueAsNumber: true })}
              error={!!errors.initial_capital}
            />
            {errors.initial_capital && (
              <p className="text-sm text-danger">{errors.initial_capital.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="wallet_address">Wallet Address</Label>
            <Input
              id="wallet_address"
              placeholder="0x..."
              {...register('wallet_address')}
              error={!!errors.wallet_address}
            />
            {errors.wallet_address && (
              <p className="text-sm text-danger">{errors.wallet_address.message}</p>
            )}
            {address && (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                onClick={() => setValue('wallet_address', address)}
              >
                Use connected wallet
              </Button>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="mode">Trading Mode</Label>
            <Select
              value={mode}
              onValueChange={(value: 'paper' | 'live') => setValue('mode', value)}
            >
              <SelectTrigger>
                <SelectValue placeholder="Select mode" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="paper">Paper Trading (Simulated)</SelectItem>
                <SelectItem value="live">Live Trading (Real Money)</SelectItem>
              </SelectContent>
            </Select>
            {mode === 'live' && (
              <p className="text-sm text-accent">
                Live trading will use real funds. Make sure you understand the risks.
              </p>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Risk Settings */}
      <Card>
        <CardHeader>
          <CardTitle>Risk Management</CardTitle>
          <CardDescription>
            Configure risk limits and profit withdrawal settings
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="space-y-4">
            <div className="flex justify-between">
              <Label>Max Drawdown</Label>
              <span className="text-sm font-medium tabular-nums">{maxDrawdown}%</span>
            </div>
            <Slider
              value={[maxDrawdown]}
              onValueChange={([value]) => setValue('max_drawdown_pct', value)}
              min={1}
              max={50}
              step={1}
            />
            <p className="text-xs text-foreground-muted">
              Bot will stop trading if losses exceed this percentage of initial capital
            </p>
          </div>

          <div className="space-y-4">
            <div className="flex justify-between">
              <Label>Profit Withdrawal</Label>
              <span className="text-sm font-medium tabular-nums">{profitWithdrawal}%</span>
            </div>
            <Slider
              value={[profitWithdrawal]}
              onValueChange={([value]) => setValue('profit_withdrawal_pct', value)}
              min={0}
              max={100}
              step={5}
            />
            <p className="text-xs text-foreground-muted">
              Percentage of profits to automatically withdraw
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Submit */}
      <div className="flex justify-end gap-4">
        <Button type="button" variant="outline">
          Cancel
        </Button>
        <Button type="submit" loading={isLoading}>
          Create Bot
        </Button>
      </div>
    </form>
  );
}
