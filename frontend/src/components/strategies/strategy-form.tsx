'use client';

import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import {
  TrendingUp,
  BarChart2,
  MessageSquare,
  GitBranch,
  Info,
} from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Slider } from '@/components/ui/slider';
import { Switch } from '@/components/ui/switch';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { cn } from '@/lib/utils';
import type { Strategy, StrategyType, StrategyCreateInput } from '@/types';

const strategyTypes: {
  value: StrategyType;
  label: string;
  description: string;
  icon: typeof TrendingUp;
}[] = [
  {
    value: 'momentum',
    label: 'Momentum',
    description: 'Follows price trends and momentum indicators',
    icon: TrendingUp,
  },
  {
    value: 'mean_reversion',
    label: 'Mean Reversion',
    description: 'Trades when prices deviate from their mean',
    icon: BarChart2,
  },
  {
    value: 'sentiment',
    label: 'Sentiment',
    description: 'Analyzes market sentiment and news',
    icon: MessageSquare,
  },
  {
    value: 'arbitrage',
    label: 'Arbitrage',
    description: 'Exploits price differences across markets',
    icon: GitBranch,
  },
];

const baseSchema = z.object({
  name: z.string().min(1, 'Name is required').max(100),
  type: z.enum(['momentum', 'mean_reversion', 'sentiment', 'arbitrage']),
  allocation_pct: z.number().min(1).max(100),
  is_active: z.boolean(),
});

// Type-specific parameter schemas
const momentumParamsSchema = z.object({
  lookback_period: z.number().min(1).max(100),
  momentum_threshold: z.number().min(0.01).max(0.5),
  volume_multiplier: z.number().min(0.5).max(5),
});

const meanReversionParamsSchema = z.object({
  lookback_period: z.number().min(5).max(100),
  std_deviation: z.number().min(0.5).max(4),
  mean_window: z.number().min(5).max(50),
});

const sentimentParamsSchema = z.object({
  sentiment_source: z.enum(['twitter', 'news', 'reddit', 'combined']),
  sentiment_threshold: z.number().min(0.1).max(1),
  news_impact_weight: z.number().min(0).max(1),
});

const arbitrageParamsSchema = z.object({
  min_spread: z.number().min(0.001).max(0.1),
  max_exposure: z.number().min(100).max(10000),
  slippage_tolerance: z.number().min(0.001).max(0.05),
});

interface StrategyFormProps {
  onSubmit: (data: StrategyCreateInput) => void;
  isLoading?: boolean;
  defaultValues?: Partial<Strategy>;
  mode?: 'create' | 'edit';
}

export function StrategyForm({
  onSubmit,
  isLoading,
  defaultValues,
  mode = 'create',
}: StrategyFormProps) {
  const [selectedType, setSelectedType] = useState<StrategyType>(
    (defaultValues?.type as StrategyType) || 'momentum'
  );

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(baseSchema),
    defaultValues: {
      name: defaultValues?.name || '',
      type: defaultValues?.type || 'momentum',
      allocation_pct: parseFloat(defaultValues?.allocation_pct || '25'),
      is_active: defaultValues?.is_active ?? true,
    },
  });

  const allocation = watch('allocation_pct');
  const isActive = watch('is_active');

  // Type-specific parameters state
  const [params, setParams] = useState<Record<string, unknown>>(
    (defaultValues?.parameters as Record<string, unknown>) || getDefaultParams('momentum')
  );

  function getDefaultParams(type: StrategyType): Record<string, unknown> {
    switch (type) {
      case 'momentum':
        return { lookback_period: 14, momentum_threshold: 0.05, volume_multiplier: 1.5 };
      case 'mean_reversion':
        return { lookback_period: 20, std_deviation: 2, mean_window: 10 };
      case 'sentiment':
        return { sentiment_source: 'combined', sentiment_threshold: 0.7, news_impact_weight: 0.5 };
      case 'arbitrage':
        return { min_spread: 0.02, max_exposure: 1000, slippage_tolerance: 0.01 };
      default:
        return {};
    }
  }

  useEffect(() => {
    if (!defaultValues?.parameters) {
      setParams(getDefaultParams(selectedType));
    }
  }, [selectedType, defaultValues?.parameters]);

  const handleFormSubmit = (data: z.infer<typeof baseSchema>) => {
    onSubmit({
      ...data,
      parameters: params,
    });
  };

  const updateParam = (key: string, value: unknown) => {
    setParams((prev) => ({ ...prev, [key]: value }));
  };

  const renderParamField = (
    key: string,
    label: string,
    tooltip: string,
    type: 'number' | 'slider' | 'select',
    options?: { min?: number; max?: number; step?: number; selectOptions?: { value: string; label: string }[] }
  ) => (
    <div className="space-y-2" key={key}>
      <div className="flex items-center gap-2">
        <Label>{label}</Label>
        <Tooltip>
          <TooltipTrigger>
            <Info className="h-4 w-4 text-foreground-muted" />
          </TooltipTrigger>
          <TooltipContent className="max-w-xs">{tooltip}</TooltipContent>
        </Tooltip>
      </div>
      {type === 'number' && (
        <Input
          type="number"
          value={params[key] as number}
          onChange={(e) => updateParam(key, parseFloat(e.target.value))}
          min={options?.min}
          max={options?.max}
          step={options?.step}
        />
      )}
      {type === 'slider' && (
        <div className="flex items-center gap-4">
          <Slider
            value={[params[key] as number]}
            onValueChange={([value]) => updateParam(key, value)}
            min={options?.min}
            max={options?.max}
            step={options?.step}
            className="flex-1"
          />
          <span className="w-16 text-right text-sm font-medium">
            {(params[key] as number).toFixed(options?.step && options.step < 1 ? 2 : 0)}
          </span>
        </div>
      )}
      {type === 'select' && options?.selectOptions && (
        <Select
          value={params[key] as string}
          onValueChange={(value) => updateParam(key, value)}
        >
          <SelectTrigger>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {options.selectOptions.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      )}
    </div>
  );

  const renderTypeSpecificParams = () => {
    switch (selectedType) {
      case 'momentum':
        return (
          <>
            {renderParamField('lookback_period', 'Lookback Period', 'Number of days to look back for momentum calculation', 'number', { min: 1, max: 100 })}
            {renderParamField('momentum_threshold', 'Momentum Threshold', 'Minimum momentum value to trigger a signal', 'slider', { min: 0.01, max: 0.5, step: 0.01 })}
            {renderParamField('volume_multiplier', 'Volume Multiplier', 'Required volume above average to confirm signal', 'slider', { min: 0.5, max: 5, step: 0.1 })}
          </>
        );
      case 'mean_reversion':
        return (
          <>
            {renderParamField('lookback_period', 'Lookback Period', 'Number of days for mean calculation', 'number', { min: 5, max: 100 })}
            {renderParamField('std_deviation', 'Std Deviation', 'Number of standard deviations from mean to trigger', 'slider', { min: 0.5, max: 4, step: 0.1 })}
            {renderParamField('mean_window', 'Mean Window', 'Moving average window for mean calculation', 'number', { min: 5, max: 50 })}
          </>
        );
      case 'sentiment':
        return (
          <>
            {renderParamField('sentiment_source', 'Sentiment Source', 'Source of sentiment data', 'select', {
              selectOptions: [
                { value: 'twitter', label: 'Twitter/X' },
                { value: 'news', label: 'News Articles' },
                { value: 'reddit', label: 'Reddit' },
                { value: 'combined', label: 'Combined Sources' },
              ],
            })}
            {renderParamField('sentiment_threshold', 'Sentiment Threshold', 'Minimum sentiment score to trigger signal', 'slider', { min: 0.1, max: 1, step: 0.05 })}
            {renderParamField('news_impact_weight', 'News Impact Weight', 'Weight given to news sentiment vs social', 'slider', { min: 0, max: 1, step: 0.1 })}
          </>
        );
      case 'arbitrage':
        return (
          <>
            {renderParamField('min_spread', 'Min Spread', 'Minimum price spread to consider for arbitrage', 'slider', { min: 0.001, max: 0.1, step: 0.001 })}
            {renderParamField('max_exposure', 'Max Exposure ($)', 'Maximum capital to use per arbitrage opportunity', 'number', { min: 100, max: 10000 })}
            {renderParamField('slippage_tolerance', 'Slippage Tolerance', 'Maximum acceptable slippage', 'slider', { min: 0.001, max: 0.05, step: 0.001 })}
          </>
        );
      default:
        return null;
    }
  };

  return (
    <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-6">
      {/* Basic Info */}
      <Card>
        <CardHeader>
          <CardTitle>Basic Information</CardTitle>
          <CardDescription>Name and type of your trading strategy</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="name">Strategy Name</Label>
            <Input
              id="name"
              placeholder="My Trading Strategy"
              {...register('name')}
              error={!!errors.name}
            />
            {errors.name && (
              <p className="text-sm text-danger">{errors.name.message as string}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label>Strategy Type</Label>
            <div className="grid grid-cols-2 gap-3">
              {strategyTypes.map((type) => {
                const Icon = type.icon;
                const isSelected = selectedType === type.value;
                return (
                  <button
                    key={type.value}
                    type="button"
                    onClick={() => {
                      setSelectedType(type.value);
                      setValue('type', type.value);
                    }}
                    className={cn(
                      'flex items-start gap-3 p-4 rounded-lg border-2 text-left transition-all',
                      isSelected
                        ? 'border-accent bg-accent-muted'
                        : 'border-border hover:border-border-light'
                    )}
                  >
                    <Icon className={cn('h-5 w-5 mt-0.5', isSelected ? 'text-accent' : 'text-foreground-muted')} />
                    <div>
                      <p className="font-medium">{type.label}</p>
                      <p className="text-xs text-foreground-muted">{type.description}</p>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Parameters */}
      <Card>
        <CardHeader>
          <CardTitle>Strategy Parameters</CardTitle>
          <CardDescription>Configure the parameters for your {selectedType.replace('_', ' ')} strategy</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {renderTypeSpecificParams()}
        </CardContent>
      </Card>

      {/* Allocation & Settings */}
      <Card>
        <CardHeader>
          <CardTitle>Allocation & Settings</CardTitle>
          <CardDescription>Set how much capital this strategy can use</CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="space-y-4">
            <div className="flex justify-between">
              <Label>Capital Allocation</Label>
              <span className="text-sm font-medium tabular-nums">{allocation}%</span>
            </div>
            <Slider
              value={[allocation]}
              onValueChange={([value]) => setValue('allocation_pct', value)}
              min={1}
              max={100}
              step={1}
            />
            <p className="text-xs text-foreground-muted">
              Percentage of bot capital allocated to this strategy
            </p>
          </div>

          <div className="flex items-center justify-between">
            <div>
              <Label>Active</Label>
              <p className="text-sm text-foreground-muted">
                Enable or disable this strategy
              </p>
            </div>
            <Switch
              checked={isActive}
              onCheckedChange={(checked) => setValue('is_active', checked)}
            />
          </div>
        </CardContent>
      </Card>

      {/* Submit */}
      <div className="flex justify-end gap-4">
        <Button type="button" variant="outline">
          Cancel
        </Button>
        <Button type="submit" loading={isLoading}>
          {mode === 'create' ? 'Create Strategy' : 'Save Changes'}
        </Button>
      </div>
    </form>
  );
}
