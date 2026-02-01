'use client';

import * as React from 'react';
import { cn } from '@/lib/utils';
import { Card, CardContent } from './card';

interface ResponsiveTableProps<T> {
  data: T[];
  columns: {
    key: keyof T | string;
    header: string;
    render?: (item: T) => React.ReactNode;
    hideOnMobile?: boolean;
    className?: string;
  }[];
  keyExtractor: (item: T) => string;
  mobileCard?: (item: T) => React.ReactNode;
  emptyState?: React.ReactNode;
  className?: string;
}

export function ResponsiveTable<T>({
  data,
  columns,
  keyExtractor,
  mobileCard,
  emptyState,
  className,
}: ResponsiveTableProps<T>) {
  if (data.length === 0 && emptyState) {
    return <>{emptyState}</>;
  }

  // Mobile card view
  if (mobileCard) {
    return (
      <>
        {/* Mobile view - cards */}
        <div className={cn('md:hidden space-y-3', className)}>
          {data.map((item) => (
            <Card key={keyExtractor(item)}>
              <CardContent className="p-4">{mobileCard(item)}</CardContent>
            </Card>
          ))}
        </div>

        {/* Desktop view - table */}
        <Card className={cn('hidden md:block', className)}>
          <div className="relative w-full overflow-auto">
            <table className="w-full caption-bottom text-sm">
              <thead className="[&_tr]:border-b">
                <tr className="border-b border-border">
                  {columns.map((col) => (
                    <th
                      key={col.key as string}
                      className={cn(
                        'h-12 px-4 text-left align-middle font-medium text-foreground-muted',
                        col.hideOnMobile && 'hidden lg:table-cell',
                        col.className
                      )}
                    >
                      {col.header}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="[&_tr:last-child]:border-0">
                {data.map((item) => (
                  <tr
                    key={keyExtractor(item)}
                    className="border-b border-border transition-colors hover:bg-background-tertiary/50"
                  >
                    {columns.map((col) => (
                      <td
                        key={col.key as string}
                        className={cn(
                          'p-4 align-middle',
                          col.hideOnMobile && 'hidden lg:table-cell',
                          col.className
                        )}
                      >
                        {col.render
                          ? col.render(item)
                          : String(item[col.key as keyof T] ?? '')}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </>
    );
  }

  // Default table view with horizontal scroll
  return (
    <Card className={className}>
      <div className="relative w-full overflow-auto">
        <table className="w-full caption-bottom text-sm">
          <thead className="[&_tr]:border-b">
            <tr className="border-b border-border">
              {columns.map((col) => (
                <th
                  key={col.key as string}
                  className={cn(
                    'h-12 px-4 text-left align-middle font-medium text-foreground-muted whitespace-nowrap',
                    col.hideOnMobile && 'hidden sm:table-cell',
                    col.className
                  )}
                >
                  {col.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="[&_tr:last-child]:border-0">
            {data.map((item) => (
              <tr
                key={keyExtractor(item)}
                className="border-b border-border transition-colors hover:bg-background-tertiary/50"
              >
                {columns.map((col) => (
                  <td
                    key={col.key as string}
                    className={cn(
                      'p-4 align-middle',
                      col.hideOnMobile && 'hidden sm:table-cell',
                      col.className
                    )}
                  >
                    {col.render
                      ? col.render(item)
                      : String(item[col.key as keyof T] ?? '')}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

// Stat card that stacks vertically on mobile
interface StatGridProps {
  children: React.ReactNode;
  className?: string;
}

export function StatGrid({ children, className }: StatGridProps) {
  return (
    <div
      className={cn(
        'grid gap-4 grid-cols-2 sm:grid-cols-2 lg:grid-cols-4',
        className
      )}
    >
      {children}
    </div>
  );
}

// Mobile-friendly action bar
interface ActionBarProps {
  children: React.ReactNode;
  className?: string;
}

export function ActionBar({ children, className }: ActionBarProps) {
  return (
    <div
      className={cn(
        'flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4',
        className
      )}
    >
      {children}
    </div>
  );
}
