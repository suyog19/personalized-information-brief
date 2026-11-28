/// <reference types="vite/client" />
interface ImportMetaEnv {
  readonly VITE_PIB_ACADEMIC_CLOUD?: string
  readonly VITE_PIB_ACADEMIC_DEMO?: string
  readonly VITE_PIB_BROWSER_SESSION?: string
  readonly VITE_PIB_LOCAL_AUTH?: string
  readonly VITE_PIB_SIMULATED?: string
}
interface ImportMeta { readonly env: ImportMetaEnv }
