import { NavLink } from "react-router-dom";

export default function Navbar() {
  return (
    <header className="navbar">
      <div style={{ fontWeight: 700, fontSize: "1.1rem" }}>
        PricePulse Tracker
      </div>
      <nav className="nav-links">
        <NavLink to="/" end>
          Home
        </NavLink>
        <NavLink to="/search">Search</NavLink>
        <NavLink to="/compare">Compare</NavLink>
        <NavLink to="/history">Price History</NavLink>
      </nav>
    </header>
  );
}
