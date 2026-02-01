/**
 * Environment variable configuration and validation
 * This file provides type-safe access to environment variables
 */

// Client-side environment variables (must be prefixed with NEXT_PUBLIC_)
export const env = {
  // API Configuration
  apiUrl: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8888',

  // WalletConnect
  walletConnectProjectId: process.env.NEXT_PUBLIC_WALLETCONNECT_PROJECT_ID || '',

  // Feature flags
  enableLiveTrading: process.env.NEXT_PUBLIC_ENABLE_LIVE_TRADING === 'true',

  // Environment
  isDevelopment: process.env.NODE_ENV === 'development',
  isProduction: process.env.NODE_ENV === 'production',
  isTest: process.env.NODE_ENV === 'test',
} as const;

// Validate required environment variables
export function validateEnv() {
  const requiredVars = [
    { key: 'NEXT_PUBLIC_API_URL', value: env.apiUrl },
  ];

  const warnings: string[] = [];

  // Check WalletConnect in production
  if (env.isProduction && !env.walletConnectProjectId) {
    warnings.push('NEXT_PUBLIC_WALLETCONNECT_PROJECT_ID is not set - wallet connection may not work');
  }

  // Log warnings in development
  if (!env.isProduction && warnings.length > 0) {
    console.warn('Environment warnings:', warnings);
  }

  return {
    isValid: true,
    warnings,
  };
}

// API endpoints helper
export const apiEndpoints = {
  base: env.apiUrl,
  api: `${env.apiUrl}/api/v1`,

  // Auth
  auth: {
    login: `${env.apiUrl}/api/v1/auth/login`,
    logout: `${env.apiUrl}/api/v1/auth/logout`,
    verify: `${env.apiUrl}/api/v1/auth/verify`,
  },

  // Bots
  bots: {
    list: `${env.apiUrl}/api/v1/bots`,
    detail: (id: string) => `${env.apiUrl}/api/v1/bots/${id}`,
    start: (id: string) => `${env.apiUrl}/api/v1/bots/${id}/start`,
    stop: (id: string) => `${env.apiUrl}/api/v1/bots/${id}/stop`,
    pause: (id: string) => `${env.apiUrl}/api/v1/bots/${id}/pause`,
  },

  // Markets
  markets: {
    list: `${env.apiUrl}/api/v1/markets`,
    sync: `${env.apiUrl}/api/v1/markets/sync`,
    detail: (id: string) => `${env.apiUrl}/api/v1/markets/${id}`,
  },
} as const;
