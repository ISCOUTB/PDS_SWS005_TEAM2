
import { request } from "./client";

export function login(credentials) {
  return request("/auth", {
    method: "POST",
    body: credentials,
  });
}
