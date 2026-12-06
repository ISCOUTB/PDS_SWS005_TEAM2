
import { request } from "./client";

export function checkout(orderData, token) {
  return request("/orders", {
    method: "POST",
    body: orderData,
    token,
  });
}

export function listByUser(userId, token) {
  return request(`/orders?user_id=${encodeURIComponent(userId)}`, {
    token,
  });
}

export function getById(orderId, token) {
  return request(`/orders/${orderId}`, { token });
}

export function changeStatus(orderId, action, token) {
  return request(`/orders/${orderId}`, {
    method: "PATCH",
    body: { action },
    token,
  });
}
