import { request } from "./client";

export function getCart(userId, token) {
  return request(`/cart/${userId}`, { token });
}

export function addItem(item, token) {
  return request("/cart/items", {
    method: "POST",
    body: item,
    token,
  });
}

export function removeItem(item, token) {
  return request("/cart/items", {
    method: "DELETE",
    body: item,
    token,
  });
}

export function getTotal(userId, pricing, token) {
  return request(
    `/cart/${userId}/total?pricing=${encodeURIComponent(pricing)}`,
    { token }
  );
}

export function listPricing(token) {
  return request("/pricing", { token });
}