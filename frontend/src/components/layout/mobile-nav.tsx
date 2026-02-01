'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  LayoutDashboard,
  Bot,
  BrainCircuit,
  Store,
  Layers,
  BarChart3,
  Settings,
  X,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useUIStore } from '@/lib/stores';
import { cn } from '@/lib/utils';

interface NavItem {
  title: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
}

const navItems: NavItem[] = [
  { title: 'Dashboard', href: '/', icon: LayoutDashboard },
  { title: 'Bots', href: '/bots', icon: Bot },
  { title: 'Strategies', href: '/strategies', icon: BrainCircuit },
  { title: 'Markets', href: '/markets', icon: Store },
  { title: 'Positions', href: '/positions', icon: Layers },
  { title: 'Analytics', href: '/analytics', icon: BarChart3 },
  { title: 'Settings', href: '/settings', icon: Settings },
];

export function MobileNav() {
  const pathname = usePathname();
  const { mobileMenuOpen, setMobileMenuOpen } = useUIStore();

  const isActive = (href: string) => {
    if (href === '/') {
      return pathname === '/';
    }
    return pathname.startsWith(href);
  };

  if (!mobileMenuOpen) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 z-40 bg-black/80 lg:hidden"
        onClick={() => setMobileMenuOpen(false)}
      />

      {/* Sidebar */}
      <aside className="fixed inset-y-0 left-0 z-50 w-72 bg-background-secondary border-r border-border lg:hidden animate-slide-in">
        {/* Header */}
        <div className="flex h-16 items-center justify-between px-4 border-b border-border">
          <Link
            href="/"
            className="flex items-center gap-2 font-semibold"
            onClick={() => setMobileMenuOpen(false)}
          >
            <div className="h-8 w-8 rounded-lg bg-accent flex items-center justify-center">
              <span className="text-primary-foreground font-bold text-lg">P</span>
            </div>
            <span className="text-foreground">PolyTrader</span>
          </Link>
          <Button
            variant="ghost"
            size="icon"
            onClick={() => setMobileMenuOpen(false)}
          >
            <X className="h-5 w-5" />
          </Button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-1 p-4">
          {navItems.map((item) => {
            const active = isActive(item.href);
            const Icon = item.icon;

            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileMenuOpen(false)}
                className={cn(
                  'flex items-center gap-3 rounded-lg px-3 py-3 transition-all',
                  active
                    ? 'bg-accent-muted text-accent'
                    : 'text-foreground-muted hover:bg-background-tertiary hover:text-foreground'
                )}
              >
                <Icon className={cn('h-5 w-5', active && 'text-accent')} />
                <span className="font-medium">{item.title}</span>
              </Link>
            );
          })}
        </nav>
      </aside>
    </>
  );
}
