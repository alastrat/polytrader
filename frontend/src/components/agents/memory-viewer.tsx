'use client';

import { useState } from 'react';
import { FileText, FolderOpen, RefreshCw, Search } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import ReactMarkdown from 'react-markdown';

import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Skeleton } from '@/components/ui/skeleton';
import { cn } from '@/lib/utils';
import { agentsApi } from '@/lib/api';

interface MemoryViewerProps {
  agentId: string;
}

export function MemoryViewer({ agentId }: MemoryViewerProps) {
  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  const {
    data: memory,
    isLoading,
    refetch,
    isRefetching,
  } = useQuery({
    queryKey: ['agent-memory', agentId],
    queryFn: () => agentsApi.getMemory(agentId),
  });

  const files = memory?.files ? Object.keys(memory.files) : [];
  const filteredFiles = searchQuery
    ? files.filter((f) => f.toLowerCase().includes(searchQuery.toLowerCase()))
    : files;

  const selectedContent = selectedFile && memory?.files
    ? memory.files[selectedFile]
    : null;

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <Skeleton className="h-6 w-32" />
        </CardHeader>
        <CardContent className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <div className="grid grid-cols-4 gap-4">
            <Skeleton className="h-[400px]" />
            <Skeleton className="h-[400px] col-span-3" />
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="flex items-center gap-2">
          <FolderOpen className="h-5 w-5" />
          Agent Memory
        </CardTitle>
        <Button
          variant="outline"
          size="sm"
          onClick={() => refetch()}
          disabled={isRefetching}
        >
          <RefreshCw className={cn('h-4 w-4 mr-2', isRefetching && 'animate-spin')} />
          Refresh
        </Button>
      </CardHeader>

      <CardContent>
        <div className="mb-4">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-foreground-muted" />
            <Input
              placeholder="Search memory files..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10"
            />
          </div>
        </div>

        <div className="grid grid-cols-4 gap-4 h-[500px]">
          {/* File list */}
          <div className="border border-border rounded-lg overflow-hidden">
            <div className="bg-background-secondary px-3 py-2 border-b border-border">
              <span className="text-sm font-medium">
                Files ({filteredFiles.length})
              </span>
            </div>
            <ScrollArea className="h-[calc(100%-40px)]">
              {filteredFiles.length === 0 ? (
                <div className="p-4 text-center text-foreground-muted text-sm">
                  {files.length === 0 ? 'No memory files yet' : 'No matching files'}
                </div>
              ) : (
                <div className="p-2">
                  {filteredFiles.map((file) => (
                    <button
                      key={file}
                      onClick={() => setSelectedFile(file)}
                      className={cn(
                        'w-full flex items-center gap-2 px-3 py-2 rounded-md text-left text-sm transition-colors',
                        selectedFile === file
                          ? 'bg-accent text-accent-foreground'
                          : 'hover:bg-background-secondary'
                      )}
                    >
                      <FileText className="h-4 w-4 flex-shrink-0" />
                      <span className="truncate">{file}</span>
                    </button>
                  ))}
                </div>
              )}
            </ScrollArea>
          </div>

          {/* File content */}
          <div className="col-span-3 border border-border rounded-lg overflow-hidden">
            <div className="bg-background-secondary px-3 py-2 border-b border-border">
              <span className="text-sm font-medium">
                {selectedFile || 'Select a file'}
              </span>
            </div>
            <ScrollArea className="h-[calc(100%-40px)]">
              {selectedContent ? (
                <div className="p-4 prose prose-sm prose-invert max-w-none">
                  <ReactMarkdown>{selectedContent}</ReactMarkdown>
                </div>
              ) : (
                <div className="flex items-center justify-center h-full text-foreground-muted">
                  <div className="text-center">
                    <FileText className="h-12 w-12 mx-auto mb-4 opacity-50" />
                    <p>Select a file to view its contents</p>
                  </div>
                </div>
              )}
            </ScrollArea>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
