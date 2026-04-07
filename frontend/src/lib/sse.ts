/**
 * SSE (Server-Sent Events) hook for streaming agent events.
 */

export interface AgentEvent {
  agent: string;
  status: string;
  message: string;
  timestamp: string;
}

export type SSEStatus = "idle" | "connecting" | "connected" | "done" | "error";

export function createSSEConnection(
  url: string,
  onEvent: (event: AgentEvent) => void,
  onDone: () => void,
  onError: (error: string) => void,
): () => void {
  const eventSource = new EventSource(url);

  eventSource.addEventListener("agent", (e: MessageEvent) => {
    try {
      const data: AgentEvent = JSON.parse(e.data);
      onEvent(data);
    } catch {
      console.error("Failed to parse SSE event:", e.data);
    }
  });

  eventSource.addEventListener("done", () => {
    eventSource.close();
    onDone();
  });

  eventSource.onerror = () => {
    eventSource.close();
    onError("SSE connection lost");
  };

  // Return cleanup function
  return () => eventSource.close();
}
