import { useState } from "react";
import { Route, Routes } from "react-router-dom";
import Header from "../components/Header";
import Sidebar from "../components/Sidebar";
import AddProduct from "../pages/AddProduct";
import Analytics from "../pages/Analytics";
import Dashboard from "../pages/Dashboard";
import MyProducts from "../pages/MyProducts";
import Platforms from "../pages/Platforms";
import PriceHistory from "../pages/PriceHistory";
import ProductComparison from "../pages/ProductComparison";
import ProductDetails from "../pages/ProductDetails";
import Settings from "../pages/Settings";

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="app-shell">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="main-area">
        <Header onOpenSidebar={() => setSidebarOpen(true)} />
        <main className="page-content">
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/products" element={<MyProducts />} />
            <Route path="/products/:id" element={<ProductDetails />} />
            <Route path="/add-product" element={<AddProduct />} />
            <Route path="/compare" element={<ProductComparison />} />
            <Route path="/history" element={<PriceHistory />} />
            <Route path="/analytics" element={<Analytics />} />
            <Route path="/platforms" element={<Platforms />} />
            <Route path="/settings" element={<Settings />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}
