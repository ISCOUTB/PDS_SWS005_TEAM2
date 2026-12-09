import { useCallback, useState } from "react";
import {
  checkout,
  listByUser,
  getById,
  changeStatus,
} from "../api/ordersApi";

export function useOrders(token, userId) {
  const [orders, setOrders] = useState([]);
  const [order, setOrder] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function createOrder(orderData) {
    setLoading(true);
    setError("");

    try {
      const data = await checkout(orderData, token);
      setOrder(data.order ?? data);
      return data;
    } catch (err) {
      setError(err.message || "No fue posible crear el pedido.");
      throw err;
    } finally {
      setLoading(false);
    }
  }

  const loadOrders = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const data = await listByUser(userId, token);
      setOrders(Array.isArray(data) ? data : data.orders ?? []);
    } catch (err) {
      setError(err.message || "No fue posible cargar los pedidos.");
    } finally {
      setLoading(false);
    }
  }, [token, userId]);

  async function loadOrder(orderId) {
    setLoading(true);
    setError("");

    try {
      const data = await getById(orderId, token);
      setOrder(data.order ?? data);
    } catch (err) {
      setError(err.message || "No fue posible consultar el pedido.");
    } finally {
      setLoading(false);
    }
  }

  async function updateStatus(orderId, action) {
    setLoading(true);
    setError("");

    try {
      const data = await changeStatus(orderId, action, token);
      setOrder(data.order ?? data);
      return data;
    } catch (err) {
      setError(err.message || "No fue posible actualizar el pedido.");
      throw err;
    } finally {
      setLoading(false);
    }
  }

  return {
    orders,
    order,
    loading,
    error,
    createOrder,
    loadOrders,
    loadOrder,
    updateStatus,
  };
}