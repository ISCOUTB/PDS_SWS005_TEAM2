import { request } from "./client";

export function list(token) {
  return request("/products", { token });
}

export function listByCategory(category, token) {
  return request(
    `/products?category=${encodeURIComponent(category)}`,
    { token }
  );
}