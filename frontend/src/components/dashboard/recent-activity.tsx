'use client';

import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  Bot,
  AlertTriangle,
  Banknote,
  Zap,
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Skeleton } from '@/components/ui/skeleton';
import { formatTimeAgo, cn } from '@/lib/utils';
import type { Activity as ActivityType } from '@/types';

interface ActivityItemProps {
  activity: ActivityType;
}

function getActivityIcon(type: ActivityType['type']) {
  switch (type) {
    case 'trade':
      return Activity;
    case 'signal':
      return Zap;
    case 'bot_start':
    case 'bot_stop':
      return Bot;
    case 'withdrawal':
      return Banknote;
    case 'error':
      return AlertTriangle;
    default:
      return Activity;
  }
}

function getActivityColor(type: ActivityType['type']) {
  switch (type) {
    case 'trade':
      return 'text-accent';
    case 'signal':
      return 'text-success';
    case 'bot_start':
      return 'text-success';
    case 'bot_stop':
      return 'text-foreground-muted';
    case 'withdrawal':
      return 'text-accent';
    case 'error':
      return 'text-danger';
    default:
      return 'text-foreground-muted';
  }
}

function ActivityItem({ activity }: ActivityItemProps) {
  const Icon = getActivityIcon(activity.type);
  const iconColor = getActivityColor(activity.type);

  return (
    <div className="flex items-start gap-3 py-3 first:pt-0 last:pb-0">
      <div
        className={cn(
          'p-2 rounded-lg bg-background-tertiary',
          iconColor === 'text-success' && 'bg-success-muted',
          iconColor === 'text-danger' && 'bg-danger-muted',
          iconColor === 'text-accent' && 'bg-accent-muted'
        )}
      >
        <Icon className={cn('h-4 w-4', iconColor)} />
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-foreground">{activity.title}</p>
        {activity.description && (
          <p className="text-xs text-foreground-muted truncate">
            {activity.description}
          </p>
        )}
      </div>
      <span className="text-xs text-foreground-muted whitespace-nowrap">
        {formatTimeAgo(activity.timestamp)}
      </span>
    </div>
  );
}

interface RecentActivityProps {
  activities?: ActivityType[];
  isLoading?: boolean;
}

// Mock data for demonstration
const mockActivities: ActivityType[] = [
  {
    id: '1',
    type: 'trade',
    title: 'Bought YES on "BTC above 100k"',
    description: '100 shares @ $0.45',
    timestamp: new Date(Date.now() - 1000 * 60 * 5).toISOString(),
  },
  {
    id: '2',
    type: 'signal',
    title: 'New signal: Momentum detected',
    description: 'High confidence buy signal on market #xyz',
    timestamp: new Date(Date.now() - 1000 * 60 * 15).toISOString(),
  },
  {
    id: '3',
    type: 'bot_start',
    title: 'Bot "Alpha Trader" started',
    timestamp: new Date(Date.now() - 1000 * 60 * 60).toISOString(),
  },
  {
    id: '4',
    type: 'trade',
    title: 'Sold NO on "ETH merge success"',
    description: '50 shares @ $0.82',
    timestamp: new Date(Date.now() - 1000 * 60 * 60 * 2).toISOString(),
  },
  {
    id: '5',
    type: 'withdrawal',
    title: 'Profit withdrawal requested',
    description: '$125.50 to 0x1234...5678',
    timestamp: new Date(Date.now() - 1000 * 60 * 60 * 24).toISOString(),
  },
];

export function RecentActivity({
  activities = mockActivities,
  isLoading = false,
}: RecentActivityProps) {
  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Recent Activity</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {[1, 2, 3, 4, 5].map((i) => (
              <div key={i} className="flex items-start gap-3">
                <Skeleton className="h-8 w-8 rounded-lg" />
                <div className="flex-1 space-y-2">
                  <Skeleton className="h-4 w-48" />
                  <Skeleton className="h-3 w-32" />
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">Recent Activity</CardTitle>
      </CardHeader>
      <CardContent>
        {activities.length === 0 ? (
          <div className="text-center py-8">
            <Activity className="h-12 w-12 mx-auto text-foreground-muted mb-3" />
            <p className="text-foreground-muted">No recent activity</p>
          </div>
        ) : (
          <div className="divide-y divide-border">
            {activities.map((activity) => (
              <ActivityItem key={activity.id} activity={activity} />
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
