'use client';

import { useState } from 'react';
import { useAccount, useDisconnect } from 'wagmi';
import { toast } from 'sonner';
import {
  Settings as SettingsIcon,
  Wallet,
  Bell,
  Shield,
  LogOut,
  Moon,
  Sun,
} from 'lucide-react';

import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Separator } from '@/components/ui/separator';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { truncateAddress } from '@/lib/utils';

export default function SettingsPage() {
  const { address, isConnected } = useAccount();
  const { disconnect } = useDisconnect();

  const [notifications, setNotifications] = useState({
    trades: true,
    signals: true,
    withdrawals: true,
    errors: true,
  });

  const [riskSettings, setRiskSettings] = useState({
    maxPositionSize: '1000',
    maxDailyLoss: '500',
    stopLossDefault: '10',
  });

  const handleSaveRisk = () => {
    toast.success('Risk settings saved');
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-foreground">Settings</h1>
        <p className="text-foreground-muted">
          Manage your account and preferences
        </p>
      </div>

      {/* Wallet Section */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Wallet className="h-5 w-5" />
            Wallet Connection
          </CardTitle>
          <CardDescription>
            Manage your connected wallet
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {isConnected ? (
            <>
              <div className="flex items-center justify-between p-4 rounded-lg bg-background-tertiary">
                <div>
                  <p className="text-sm text-foreground-muted">Connected Wallet</p>
                  <p className="font-mono">{truncateAddress(address || '', 8)}</p>
                </div>
                <Button variant="outline" onClick={() => disconnect()}>
                  <LogOut className="mr-2 h-4 w-4" />
                  Disconnect
                </Button>
              </div>
              <p className="text-xs text-foreground-muted">
                Network: Polygon Mainnet
              </p>
            </>
          ) : (
            <div className="text-center py-8">
              <Wallet className="h-12 w-12 mx-auto text-foreground-muted mb-4" />
              <p className="text-foreground-muted mb-4">No wallet connected</p>
              <Button>Connect Wallet</Button>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Notifications */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Bell className="h-5 w-5" />
            Notifications
          </CardTitle>
          <CardDescription>
            Configure your notification preferences
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <Label>Trade Notifications</Label>
              <p className="text-sm text-foreground-muted">
                Get notified when trades are executed
              </p>
            </div>
            <Switch
              checked={notifications.trades}
              onCheckedChange={(checked) =>
                setNotifications((n) => ({ ...n, trades: checked }))
              }
            />
          </div>
          <Separator />
          <div className="flex items-center justify-between">
            <div>
              <Label>Signal Notifications</Label>
              <p className="text-sm text-foreground-muted">
                Get notified when new signals are generated
              </p>
            </div>
            <Switch
              checked={notifications.signals}
              onCheckedChange={(checked) =>
                setNotifications((n) => ({ ...n, signals: checked }))
              }
            />
          </div>
          <Separator />
          <div className="flex items-center justify-between">
            <div>
              <Label>Withdrawal Notifications</Label>
              <p className="text-sm text-foreground-muted">
                Get notified about withdrawal status
              </p>
            </div>
            <Switch
              checked={notifications.withdrawals}
              onCheckedChange={(checked) =>
                setNotifications((n) => ({ ...n, withdrawals: checked }))
              }
            />
          </div>
          <Separator />
          <div className="flex items-center justify-between">
            <div>
              <Label>Error Alerts</Label>
              <p className="text-sm text-foreground-muted">
                Get notified about errors and issues
              </p>
            </div>
            <Switch
              checked={notifications.errors}
              onCheckedChange={(checked) =>
                setNotifications((n) => ({ ...n, errors: checked }))
              }
            />
          </div>
        </CardContent>
      </Card>

      {/* Risk Settings */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Shield className="h-5 w-5" />
            Default Risk Settings
          </CardTitle>
          <CardDescription>
            Set default risk parameters for new bots
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label>Max Position Size (USDC)</Label>
              <Input
                type="number"
                value={riskSettings.maxPositionSize}
                onChange={(e) =>
                  setRiskSettings((r) => ({ ...r, maxPositionSize: e.target.value }))
                }
              />
            </div>
            <div className="space-y-2">
              <Label>Max Daily Loss (USDC)</Label>
              <Input
                type="number"
                value={riskSettings.maxDailyLoss}
                onChange={(e) =>
                  setRiskSettings((r) => ({ ...r, maxDailyLoss: e.target.value }))
                }
              />
            </div>
          </div>
          <div className="space-y-2">
            <Label>Default Stop Loss (%)</Label>
            <Select
              value={riskSettings.stopLossDefault}
              onValueChange={(value) =>
                setRiskSettings((r) => ({ ...r, stopLossDefault: value }))
              }
            >
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="5">5%</SelectItem>
                <SelectItem value="10">10%</SelectItem>
                <SelectItem value="15">15%</SelectItem>
                <SelectItem value="20">20%</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <Button onClick={handleSaveRisk}>Save Risk Settings</Button>
        </CardContent>
      </Card>

      {/* Danger Zone */}
      <Card className="border-danger/50">
        <CardHeader>
          <CardTitle className="text-danger">Danger Zone</CardTitle>
          <CardDescription>
            Irreversible actions
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Button variant="destructive">
            Delete Account
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
