import { useCallback, useState } from "react";
import { list, listByCategory } from "../api/productsApi";

export function useProducts(token) {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const loadProducts = useCallback(async (category = "") => {
    setLoading(true);
    setError("");

    try {
      const data = category
        ? await listByCategory(category, token)
        : await list(token);

      setProducts(Array.isArray(data) ? data : data.products ?? []);
    } catch (err) {
      setError(err.message || "No fue posible cargar los productos.");
    } finally {
      setLoading(false);
    }
  }, [token]);

  return {
    products,
    loading,
    error,
    loadProducts,
  };
}