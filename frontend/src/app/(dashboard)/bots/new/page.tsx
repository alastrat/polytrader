'use client';

import { useRouter } from 'next/navigation';
import { toast } from 'sonner';
import { ArrowLeft } from 'lucide-react';
import Link from 'next/link';

import { Button } from '@/components/ui/button';
import { BotForm } from '@/components/bots';
import { useCreateBot } from '@/lib/hooks';
import type { BotCreateInput } from '@/types';

export default function NewBotPage() {
  const router = useRouter();
  const createBot = useCreateBot();

  const handleSubmit = async (data: BotCreateInput) => {
    try {
      const result = await createBot.mutateAsync(data);
      toast.success('Bot created successfully');
      router.push(`/bots/${result.id}`);
    } catch (error) {
      toast.error('Failed to create bot');
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="icon" asChild>
          <Link href="/bots">
            <ArrowLeft className="h-5 w-5" />
          </Link>
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-foreground">Create Bot</h1>
          <p className="text-foreground-muted">
            Set up a new trading bot
          </p>
        </div>
      </div>

      {/* Form */}
      <BotForm onSubmit={handleSubmit} isLoading={createBot.isPending} />
    </div>
  );
}
