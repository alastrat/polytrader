import { LucideIcon } from 'lucide-react';
import { Button } from './button';
import { Card, CardContent } from './card';
import { cn } from '@/lib/utils';

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: {
    label: string;
    href?: string;
    onClick?: () => void;
  };
  className?: string;
  compact?: boolean;
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
  className,
  compact = false,
}: EmptyStateProps) {
  const content = (
    <div className={cn('text-center', compact ? 'py-8' : 'py-16')}>
      <Icon
        className={cn(
          'mx-auto text-foreground-muted mb-4',
          compact ? 'h-10 w-10' : 'h-16 w-16'
        )}
      />
      <h2 className={cn('font-semibold mb-2', compact ? 'text-lg' : 'text-xl')}>
        {title}
      </h2>
      <p className={cn('text-foreground-muted mb-4 max-w-sm mx-auto', compact ? 'text-sm' : '')}>
        {description}
      </p>
      {action && (
        action.href ? (
          <Button asChild>
            <a href={action.href}>{action.label}</a>
          </Button>
        ) : (
          <Button onClick={action.onClick}>{action.label}</Button>
        )
      )}
    </div>
  );

  if (className?.includes('card')) {
    return (
      <Card className={className}>
        <CardContent>{content}</CardContent>
      </Card>
    );
  }

  return <div className={className}>{content}</div>;
}

// Pre-configured empty states for common scenarios
export function NoBotsEmptyState() {
  return (
    <EmptyState
      icon={require('lucide-react').Bot}
      title="No bots yet"
      description="Create your first trading bot to get started with automated trading."
      action={{ label: 'Create Bot', href: '/bots/new' }}
    />
  );
}

export function NoStrategiesEmptyState() {
  return (
    <EmptyState
      icon={require('lucide-react').Lightbulb}
      title="No strategies"
      description="Add trading strategies to your bots to start generating signals."
      action={{ label: 'Create Strategy', href: '/strategies/new' }}
    />
  );
}

export function NoPositionsEmptyState() {
  return (
    <EmptyState
      icon={require('lucide-react').Layers}
      title="No open positions"
      description="Your bots will open positions when trading signals are detected."
    />
  );
}

export function NoOrdersEmptyState() {
  return (
    <EmptyState
      icon={require('lucide-react').Receipt}
      title="No orders"
      description="Orders will appear here when your bots execute trades."
    />
  );
}

export function NoMarketsEmptyState({ onSync }: { onSync?: () => void }) {
  return (
    <EmptyState
      icon={require('lucide-react').Store}
      title="No markets found"
      description="Sync markets from Polymarket to start browsing and trading."
      action={onSync ? { label: 'Sync Markets', onClick: onSync } : undefined}
    />
  );
}

export function NoTradesEmptyState() {
  return (
    <EmptyState
      icon={require('lucide-react').BarChart3}
      title="No trades yet"
      description="Your completed trades will appear here for analysis."
    />
  );
}

export function NoWithdrawalsEmptyState() {
  return (
    <EmptyState
      icon={require('lucide-react').Banknote}
      title="No withdrawals"
      description="Request a withdrawal when you have profits to collect."
    />
  );
}

export function NoActivityEmptyState() {
  return (
    <EmptyState
      icon={require('lucide-react').Activity}
      title="No recent activity"
      description="Activity from your bots will appear here."
      compact
    />
  );
}

export function SearchEmptyState({ query }: { query: string }) {
  return (
    <EmptyState
      icon={require('lucide-react').Search}
      title="No results found"
      description={`No matches found for "${query}". Try a different search term.`}
      compact
    />
  );
}

export function FilterEmptyState({ onClear }: { onClear?: () => void }) {
  return (
    <EmptyState
      icon={require('lucide-react').Filter}
      title="No matches"
      description="No items match your current filters."
      action={onClear ? { label: 'Clear Filters', onClick: onClear } : undefined}
      compact
    />
  );
}
