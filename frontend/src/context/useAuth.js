import { createContext, useContext } from "react";

// El contexto y el hook viven aparte del provider: un .jsx que exporta un
// componente y tambien funciones rompe el Fast Refresh de Vite
// (regla react-refresh/only-export-components).
export const AuthContext = createContext(null);

export function useAuth() {
  return useContext(AuthContext);
}
