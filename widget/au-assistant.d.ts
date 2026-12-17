/**
 * Types for <au-assistant> (AU Bank website assistant web component).
 * Importing the package registers the element:   import "@au-assistant/widget";
 */

export type AUAssistantLanguage = "english" | "hindi" | "hinglish";
export type AUAssistantMode = "chat" | "searchbar";

export interface AUAssistantOptions {
  /** Base address of the assistant API, e.g. "https://assistant.example.com" ("" = same origin). */
  apiBase?: string;
  mode?: AUAssistantMode;
  language?: AUAssistantLanguage;
  /** Main colour, e.g. "#6d28d9". */
  primaryColor?: string;
  /** Side of the screen for the chat button. */
  position?: "right" | "left";
}

export interface AUAssistantSource {
  n: number;
  title: string;
  url: string;
  date: string | null;
  date_kind: "effective" | "checked" | string;
}

export interface AUAssistantAction {
  label: string;
  url: string;
  kind: string;
}

/** The verified answer, as sent by POST /v1/chat and the 'answer' event of /v1/chat/stream. */
export interface AUAssistantAnswer {
  session_id: string;
  message_id: number | null;
  answer: string;
  status: "answered" | "not_found" | "unverified" | "guarded" | "error" | string;
  route: string;
  language: AUAssistantLanguage | "other";
  sources: AUAssistantSource[];
  follow_ups: string[];
  actions: AUAssistantAction[];
  index_version: number | null;
  cached: boolean;
  latency_ms: number;
}

export interface AUAssistantElement extends HTMLElement {
  configure(options: AUAssistantOptions): this;
  open(): void;
  close(): void;
  toggle(): void;
  ask(text: string): Promise<void>;
  /** Journey ids come from GET /v1/config, e.g. "fd", "savings", "lost_card", "loans". */
  startJourney(id: string): void;
  setLanguage(language: AUAssistantLanguage): Promise<void>;
  newChat(): void;

  addEventListener(type: "au-answer", listener: (e: CustomEvent<AUAssistantAnswer>) => void, options?: boolean | AddEventListenerOptions): void;
  addEventListener(type: "au-feedback", listener: (e: CustomEvent<{ message_id: number; helpful: boolean }>) => void, options?: boolean | AddEventListenerOptions): void;
  addEventListener(type: "au-open" | "au-close", listener: (e: CustomEvent<void>) => void, options?: boolean | AddEventListenerOptions): void;
  addEventListener(type: string, listener: EventListenerOrEventListenerObject, options?: boolean | AddEventListenerOptions): void;
}

/** Attributes accepted in HTML / JSX. */
export interface AUAssistantAttributes {
  "api-base"?: string;
  mode?: AUAssistantMode;
  language?: AUAssistantLanguage;
  position?: "right" | "left";
  "primary-color"?: string;
  /** Start open (chat mode). */
  open?: boolean | "";
}

declare global {
  interface HTMLElementTagNameMap {
    "au-assistant": AUAssistantElement;
  }
  interface Window {
    AU_ASSISTANT_CONFIG?: AUAssistantOptions;
  }
  // React / Preact JSX: <au-assistant api-base="..." mode="searchbar" />
  namespace JSX {
    interface IntrinsicElements {
      "au-assistant": AUAssistantAttributes & { ref?: unknown; class?: string; className?: string; id?: string };
    }
  }
}

export {};