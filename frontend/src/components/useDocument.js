import { useEffect, useState } from "react";

import { api } from "../api.js";

// Loads one document's status; keeps polling while it is still processing.
export function useDocument(id) {
  const [doc, setDoc] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    let timer;
    let cancelled = false;
    const load = () =>
      api
        .getDocument(id)
        .then((d) => {
          if (cancelled) return;
          setDoc(d);
          if (d.status === "processing") timer = setTimeout(load, 2000);
        })
        .catch((e) => !cancelled && setError(e.message));
    load();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [id]);

  return { doc, error };
}
