// Everything a host app needs. Copy the chat/ folder into another React
// project, or import from here.
export { ChatWidget } from "./ChatWidget";
export type { ChatWidgetProps } from "./ChatWidget";
export { contextSearchAdapter } from "./adapters/contextSearch";
export type { ContextSearchOptions } from "./adapters/contextSearch";
export { mockAdapter } from "./adapters/mock";
export type { ChatAdapter, Message, Reply, Source } from "./types";
