/// <reference types="vite/client" />
interface ImportMetaEnv {
  readonly VITE_DEMO_UI_LEGACY_URL?: string
  readonly VITE_PIB_ACADEMIC_CLOUD?: string
}
interface ImportMeta { readonly env: ImportMetaEnv }
