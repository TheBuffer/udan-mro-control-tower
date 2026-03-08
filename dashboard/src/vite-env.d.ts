/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL: string;
  readonly VITE_BEDROCK_AGENT_ID?: string;
  readonly VITE_BEDROCK_AGENT_ALIAS_ID?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
