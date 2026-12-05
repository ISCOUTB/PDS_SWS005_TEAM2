
import { createContext, useContext, useState } from "react";
import { login as loginRequest } from "../api/authApi";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(
    () => sessionStorage.getItem("token")
  );

  const [userId, setUserId] = useState(
    () => sessionStorage.getItem("user_id")
  );

  async function login(credentials) {
    const data = await loginRequest(credentials);

    sessionStorage.setItem("token", data.token);
    setToken(data.token);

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

export function useAuth() {
  return useContext(AuthContext);
}
