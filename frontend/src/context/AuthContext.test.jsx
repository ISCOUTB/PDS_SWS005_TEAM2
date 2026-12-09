/**
 * Pruebas unitarias de AuthContext: sesion en sessionStorage, login y logout.
 */
import { act, renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DEFAULT_USER_ID } from "../config";
import { installFakeBackend, startSession, TOKEN } from "../test/fakeBackend";
import { AuthProvider } from "./AuthContext";
import { useAuth } from "./useAuth";

function renderAuth() {
  return renderHook(() => useAuth(), { wrapper: AuthProvider }).result;
}

describe("AuthContext", () => {
  it("sin sesion guardada no esta autenticado", () => {
    const auth = renderAuth();
    expect(auth.current.token).toBeNull();
    expect(auth.current.userId).toBeNull();
    expect(auth.current.isAuthenticated).toBe(false);
  });

  it("recupera token y user_id desde sessionStorage", () => {
    startSession({ userId: 1 });
    const auth = renderAuth();
    expect(auth.current.token).toBe(TOKEN);
    expect(auth.current.userId).toBe("1");
    expect(auth.current.isAuthenticated).toBe(true);
  });

  it("login correcto guarda el token en estado y en sessionStorage", async () => {
    installFakeBackend();
    const auth = renderAuth();
    await act(() => auth.current.login({ username: "student", password: "desingp" }));
    expect(auth.current.token).toBe(TOKEN);
    expect(auth.current.isAuthenticated).toBe(true);
    expect(sessionStorage.getItem("token")).toBe(TOKEN);
  });

  it("F1: login correcto asigna el usuario por defecto como userId", async () => {
    installFakeBackend();
    const auth = renderAuth();
    await act(() => auth.current.login({ username: "student", password: "desingp" }));
    expect(auth.current.userId).toBe(DEFAULT_USER_ID);
    expect(sessionStorage.getItem("user_id")).toBe(DEFAULT_USER_ID);
  });

  it("F1: una sesion con token pero sin user_id usa el usuario por defecto", () => {
    sessionStorage.setItem("token", TOKEN);
    const auth = renderAuth();
    expect(auth.current.userId).toBe(DEFAULT_USER_ID);
  });

  it("si /auth devolviera user_id, el login usaria ese id", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ token: TOKEN, user_id: 3 }), { status: 200 })
    ));
    const auth = renderAuth();
    await act(() => auth.current.login({ username: "student", password: "desingp" }));
    expect(auth.current.userId).toBe("3");
    expect(sessionStorage.getItem("user_id")).toBe("3");
  });

  it("login incorrecto lanza el error y no deja sesion", async () => {
    installFakeBackend();
    const auth = renderAuth();
    await expect(
      act(() => auth.current.login({ username: "student", password: "mala" }))
    ).rejects.toMatchObject({ status: 401, message: "unauthorized" });
    expect(auth.current.isAuthenticated).toBe(false);
    expect(auth.current.userId).toBeNull();
    expect(sessionStorage.getItem("token")).toBeNull();
    expect(sessionStorage.getItem("user_id")).toBeNull();
  });

  it("logout limpia token y user_id del estado y de sessionStorage", () => {
    startSession({ userId: 1 });
    const auth = renderAuth();
    act(() => auth.current.logout());
    expect(auth.current.token).toBeNull();
    expect(auth.current.userId).toBeNull();
    expect(sessionStorage.getItem("token")).toBeNull();
    expect(sessionStorage.getItem("user_id")).toBeNull();
  });

});
