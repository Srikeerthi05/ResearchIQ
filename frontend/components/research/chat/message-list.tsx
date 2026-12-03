"use client";

import { AssistantMessage } from "@/components/research/chat/assistant-message";
import { Bubble, BubbleContent } from "@/components/ui/bubble";
import { Message, MessageContent } from "@/components/ui/message";
import {
  MessageScroller,
  MessageScrollerButton,
  MessageScrollerContent,
  MessageScrollerItem,
  MessageScrollerProvider,
  MessageScrollerViewport,
} from "@/components/ui/message-scroller";
import type { ChatMessage } from "@/lib/types";

export function MessageList({ messages }: { messages: ChatMessage[] }) {
  const lastAssistantId = [...messages]
    .reverse()
    .find((m) => m.role === "assistant")?.id;

  return (
    <MessageScrollerProvider>
      <MessageScroller>
        <MessageScrollerViewport aria-label="Conversation">
          <MessageScrollerContent className="mx-auto w-full max-w-3xl gap-8 px-4 pt-8 pb-10 sm:px-6">
            {messages.map((message) => (
              <MessageScrollerItem
                key={message.id}
                scrollAnchor={message.role === "user"}
              >
                {message.role === "user" ? (
                  <Message align="end" className="riq-fade-up">
                    <MessageContent>
                      <Bubble
                        align="end"
                        variant="secondary"
                        className="max-w-[85%] sm:max-w-[75%]"
                      >
                        <BubbleContent className="rounded-2xl rounded-br-md px-4 py-2.5 text-[15px] leading-relaxed">
                          {message.content}
                        </BubbleContent>
                      </Bubble>
                    </MessageContent>
                  </Message>
                ) : (
                  <AssistantMessage
                    message={message}
                    isLatest={message.id === lastAssistantId}
                  />
                )}
              </MessageScrollerItem>
            ))}
          </MessageScrollerContent>
        </MessageScrollerViewport>
        <MessageScrollerButton />
      </MessageScroller>
    </MessageScrollerProvider>
  );
}
