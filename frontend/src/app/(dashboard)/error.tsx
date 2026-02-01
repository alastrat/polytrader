'use client';

import { useEffect } from 'react';
import { AlertTriangle, RefreshCw, Home } from 'lucide-react';
import Link from 'next/link';
import { Button } from '@/components/ui/button';

export default function DashboardError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    // Log the error to an error reporting service
    console.error('Dashboard error:', error);
  }, [error]);

  return (
    <div className="flex items-center justify-center min-h-[60vh]">
      <div className="text-center">
        <AlertTriangle className="h-16 w-16 mx-auto text-danger mb-4" />
        <h1 className="text-2xl font-bold mb-2">Something went wrong</h1>
        <p className="text-foreground-muted mb-2 max-w-md">
          An unexpected error occurred. Please try again or return to the dashboard.
        </p>
        {process.env.NODE_ENV === 'development' && (
          <pre className="text-left text-xs bg-background-tertiary p-4 rounded-lg mb-4 overflow-auto max-h-32 max-w-lg mx-auto">
            {error.message}
          </pre>
        )}
        <div className="flex gap-3 justify-center mt-6">
          <Button onClick={reset} variant="outline">
            <RefreshCw className="mr-2 h-4 w-4" />
            Try Again
          </Button>
          <Button asChild>
            <Link href="/">
              <Home className="mr-2 h-4 w-4" />
              Go to Dashboard
            </Link>
          </Button>
        </div>
      </div>
    </div>
  );
}
