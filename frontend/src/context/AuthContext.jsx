
import { useState } from "react";
import { login as loginRequest } from "../api/authApi";
import { DEFAULT_USER_ID } from "../config";
import { AuthContext } from "./useAuth";

export function AuthProvider({ children }) {
  const [token, setToken] = useState(
    () => sessionStorage.getItem("token")
  );

  // una sesion con token siempre tiene usuario: si no hay user_id guardado
  // (por ejemplo, una sesion iniciada antes de este cambio) se usa el de defecto
  const [userId, setUserId] = useState(
    () =>
      sessionStorage.getItem("user_id") ??
      (sessionStorage.getItem("token") ? DEFAULT_USER_ID : null)
  );

  async function login(credentials) {
    const data = await loginRequest(credentials);

    // si algun dia /auth devuelve el id del usuario, se usa ese
    const id = String(data.user_id ?? DEFAULT_USER_ID);

    sessionStorage.setItem("token", data.token);
    sessionStorage.setItem("user_id", id);
    setToken(data.token);
    setUserId(id);

    return data;
  }

  function logout() {
    sessionStorage.removeItem("token");
    sessionStorage.removeItem("user_id");

    setToken(null);
    setUserId(null);
  }

  return (
    <AuthContext.Provider
      value={{
        token,
        userId,
        setUserId,
        login,
        logout,
        isAuthenticated: Boolean(token),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

