// Krótki komunikat na dole ekranu (znika sam po kilku sekundach).
import { useEffect } from "react";

export default function Toast({ message, onClose }) {
  useEffect(() => {
    if (!message) return undefined;
    const timer = setTimeout(onClose, 3200);
    return () => clearTimeout(timer);
  }, [message, onClose]);
  return message ? <div className="toast pop" role="status">{message}</div> : null;
}
