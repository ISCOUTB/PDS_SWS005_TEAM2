import { useCallback, useState } from "react";
import {
  getCart,
  addItem,
  removeItem,
  getTotal,
  listPricing,
} from "../api/cartApi";

export function useCart(token, userId) {
  const [cart, setCart] = useState(null);
  const [total, setTotal] = useState(null);
  const [pricing, setPricing] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const loadCart = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const data = await getCart(userId, token);
      setCart(data.cart ?? data);
    } catch (err) {
      setError(err.message || "No fue posible cargar el carrito.");
    } finally {
      setLoading(false);
    }
  }, [token, userId]);

  async function addToCart(item) {
    const data = await addItem(item, token);
    setCart(data.cart ?? data);
  }

  async function removeFromCart(item) {
    const data = await removeItem(item, token);
    setCart(data.cart ?? data);
  }

  async function loadTotal(selectedPricing) {
    const data = await getTotal(userId, selectedPricing, token);
    setTotal(data);
  }

  async function loadPricing() {
    const data = await listPricing(token);
    setPricing(Array.isArray(data) ? data : data.pricing ?? []);
  }

  return {
    cart,
    total,
    pricing,
    loading,
    error,
    loadCart,
    addToCart,
    removeFromCart,
    loadTotal,
    loadPricing,
  };
}