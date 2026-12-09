import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <div className="message">
      <h2>Page not found</h2>
      <Link to="/">Back to library</Link>
    </div>
  );
}
