import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Edit2, Eye, PlusCircle, Search, Trash2 } from "lucide-react";
import ConfirmDialog from "../components/ConfirmDialog";
import { EmptyState, ErrorState, LoadingState } from "../components/StatusBanner";
import { deleteProduct, listProducts, updateProduct } from "../services/api";

export default function MyProducts() {
  const [products, setProducts] = useState([]);
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState("newest");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionNotice, setActionNotice] = useState("");
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [editTarget, setEditTarget] = useState(null);
  const [editName, setEditName] = useState("");
  const [editBrand, setEditBrand] = useState("");
  const [editCategory, setEditCategory] = useState("");

  async function fetchProducts() {
    setLoading(true);
    setError("");
    try {
      const data = await listProducts(0, 100);
      setProducts(data?.items || []);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchProducts();
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    let list = products.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        (p.brand && p.brand.toLowerCase().includes(q)) ||
        (p.category && p.category.toLowerCase().includes(q))
    );
    if (sortBy === "name") {
      list = [...list].sort((a, b) => a.name.localeCompare(b.name));
    } else if (sortBy === "oldest") {
      list = [...list].sort((a, b) => a.id - b.id);
    } else {
      list = [...list].sort((a, b) => b.id - a.id);
    }
    return list;
  }, [products, search, sortBy]);

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    setActionNotice("");
    try {
      await deleteProduct(deleteTarget.id);
      await fetchProducts();
    } catch (err) {
      setActionNotice(err.message);
    } finally {
      setDeleteTarget(null);
    }
  }

  function openEdit(product) {
    setEditTarget(product);
    setEditName(product.name || "");
    setEditBrand(product.brand || "");
    setEditCategory(product.category || "");
  }

  async function handleSaveEdit(e) {
    e.preventDefault();
    if (!editTarget || editName.trim().length < 2) return;
    setActionNotice("");
    try {
      await updateProduct(editTarget.id, {
        name: editName.trim(),
        brand: editBrand.trim() || null,
        category: editCategory.trim() || null,
      });
      setEditTarget(null);
      await fetchProducts();
    } catch (err) {
      setActionNotice(err.message);
    }
  }

  if (loading) return <LoadingState message="Loading tracked products..." />;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
      {error && <ErrorState message={error} onRetry={fetchProducts} />}
      {actionNotice && <ErrorState message={actionNotice} />}

      <div className="card" style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between" }}>
        <div style={{ display: "flex", gap: "0.65rem", flex: 1, minWidth: "240px", alignItems: "center" }}>
          <Search size={18} color="var(--text-muted)" />
          <input
            className="input"
            type="text"
            placeholder="Filter by product name, brand, or category..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <div style={{ display: "flex", gap: "0.65rem", alignItems: "center" }}>
          <select
            className="select"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            style={{ width: "auto" }}
            aria-label="Sort products"
          >
            <option value="newest">Newest First</option>
            <option value="oldest">Oldest First</option>
            <option value="name">Name (A-Z)</option>
          </select>
          <Link to="/add-product" className="btn">
            <PlusCircle size={16} /> Add Product
          </Link>
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          title="No matching products"
          description="Try adjusting your filter or search for new products on the Add Product page."
        />
      ) : (
        <div className="card">
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Product</th>
                  <th>Brand</th>
                  <th>Category</th>
                  <th>Added</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((p) => (
                  <tr key={p.id}>
                    <td>#{p.id}</td>
                    <td style={{ fontWeight: 600 }}>{p.name}</td>
                    <td>{p.brand || "—"}</td>
                    <td>{p.category || "—"}</td>
                    <td>{new Date(p.created_at).toLocaleDateString()}</td>
                    <td>
                      <div style={{ display: "flex", gap: "0.45rem" }}>
                        <Link to={`/products/${p.id}`} className="btn btn-secondary btn-sm">
                          <Eye size={14} /> View
                        </Link>
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => openEdit(p)}
                        >
                          <Edit2 size={14} /> Edit
                        </button>
                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          onClick={() => setDeleteTarget(p)}
                        >
                          <Trash2 size={14} /> Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Product"
        message={`Are you sure you want to delete "${deleteTarget?.name}"?`}
        confirmLabel="Delete"
        onConfirm={handleConfirmDelete}
        onCancel={() => setDeleteTarget(null)}
      />

      {editTarget && (
        <div className="modal-backdrop" role="dialog" aria-modal="true">
          <form className="modal-card" onSubmit={handleSaveEdit} style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            <h3 style={{ fontSize: "1.1rem" }}>Edit Product #{editTarget.id}</h3>
            <input
              className="input"
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
              placeholder="Product name"
              required
            />
            <input
              className="input"
              value={editBrand}
              onChange={(e) => setEditBrand(e.target.value)}
              placeholder="Brand"
            />
            <input
              className="input"
              value={editCategory}
              onChange={(e) => setEditCategory(e.target.value)}
              placeholder="Category"
            />
            <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.5rem" }}>
              <button type="button" className="btn btn-secondary" onClick={() => setEditTarget(null)}>
                Cancel
              </button>
              <button type="submit" className="btn">
                Save Changes
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
