# PolyTrader Frontend Setup Guide

## Prerequisites

- Node.js 18+
- npm or yarn
- A running backend API (default: http://localhost:8888)

## Quick Start

1. **Install dependencies**
   ```bash
   npm install
   ```

2. **Configure environment**
   ```bash
   cp .env.local.example .env.local
   ```

3. **Start development server**
   ```bash
   npm run dev
   ```

4. **Open in browser**
   ```
   http://localhost:3000
   ```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `NEXT_PUBLIC_APP_URL` | No | Your app's public URL (for OG images) |
| `NEXT_PUBLIC_API_URL` | No | Backend API URL (default: http://localhost:8888) |
| `NEXTAUTH_URL` | Yes | Your frontend URL |
| `NEXTAUTH_SECRET` | Yes | NextAuth secret key |
| `NEXT_PUBLIC_WALLETCONNECT_PROJECT_ID` | Yes* | WalletConnect Cloud project ID |

*Required for wallet authentication in production

## WalletConnect Setup

To enable wallet authentication:

### 1. Create a WalletConnect Cloud Project

1. Go to [WalletConnect Cloud](https://cloud.walletconnect.com/)
2. Sign up or log in
3. Click "Create Project"
4. Enter a project name (e.g., "PolyTrader")
5. Select "App" as the project type
6. Copy the **Project ID**

### 2. Configure Your Environment

Add your Project ID to `.env.local`:

```bash
NEXT_PUBLIC_WALLETCONNECT_PROJECT_ID=your-actual-project-id
```

### 3. Configure Allowed Domains (Production)

In WalletConnect Cloud dashboard:

1. Go to your project settings
2. Under "Allowed Domains", add your production domain
3. For development, `localhost` is automatically allowed

### 4. Supported Wallets

The app supports these wallets out of the box:
- MetaMask
- WalletConnect (QR code)
- Coinbase Wallet
- Other WalletConnect-compatible wallets

## NextAuth Secret Generation

Generate a secure secret for production:

```bash
openssl rand -base64 32
```

Add to `.env.local`:
```bash
NEXTAUTH_SECRET=your-generated-secret
```

## Building for Production

```bash
# Build the application
npm run build

# Start production server
npm start
```

## PWA Icons

To regenerate PWA icons from the SVG source:

```bash
npm run generate-icons
```

Icons will be generated in `public/icons/`.

## Project Structure

```
src/
├── app/                 # Next.js App Router pages
├── components/          # React components
│   ├── ui/             # Base UI components
│   ├── layout/         # Layout components
│   ├── bots/           # Bot-related components
│   ├── strategies/     # Strategy components
│   ├── markets/        # Market components
│   ├── positions/      # Position components
│   ├── analytics/      # Analytics components
│   └── charts/         # Chart components
├── lib/
│   ├── api/            # API client modules
│   ├── hooks/          # Custom React hooks
│   ├── stores/         # Zustand stores
│   ├── utils/          # Utility functions
│   └── auth/           # Auth configuration
└── types/              # TypeScript types
```

## API Endpoints

The frontend expects the following API structure at `{API_URL}/api/v1`:

- `/bots` - Bot management
- `/strategies` - Strategy management
- `/markets` - Market data
- `/positions` - Position management
- `/orders` - Order management
- `/analytics` - Performance data

## Troubleshooting

### Wallet Connection Issues

1. Ensure `NEXT_PUBLIC_WALLETCONNECT_PROJECT_ID` is set
2. Check browser console for errors
3. Try clearing browser cache and reconnecting

### API Connection Issues

1. Verify backend is running
2. Check `NEXT_PUBLIC_API_URL` is correct
3. Ensure CORS is configured on backend

### Build Errors

1. Clear `.next` folder: `rm -rf .next`
2. Clear node_modules: `rm -rf node_modules && npm install`
3. Check for TypeScript errors: `npm run type-check`

## Scripts

| Script | Description |
|--------|-------------|
| `npm run dev` | Start development server |
| `npm run build` | Build for production |
| `npm start` | Start production server |
| `npm run lint` | Run ESLint |
| `npm run generate-icons` | Generate PWA icons |
