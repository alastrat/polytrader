'use client';

import { AlertTriangle, RefreshCw } from 'lucide-react';

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <html>
      <body className="bg-[#0b0e11] text-[#eaecef]">
        <div className="flex items-center justify-center min-h-screen">
          <div className="text-center p-8">
            <AlertTriangle className="h-16 w-16 mx-auto text-[#f6465d] mb-4" />
            <h1 className="text-2xl font-bold mb-2">Application Error</h1>
            <p className="text-[#848e9c] mb-6 max-w-md">
              A critical error occurred. Please refresh the page to continue.
            </p>
            <button
              onClick={reset}
              className="inline-flex items-center px-4 py-2 bg-[#f0b90b] text-[#0b0e11] font-medium rounded-lg hover:bg-[#f0b90b]/90 transition-colors"
            >
              <RefreshCw className="mr-2 h-4 w-4" />
              Try Again
            </button>
          </div>
        </div>
      </body>
    </html>
  );
}
