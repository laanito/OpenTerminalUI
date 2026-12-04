import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../../contexts/AuthContext";
import { AUTH_BUTTON_CLASS, AUTH_INPUT_CLASS } from "./AuthFrame";

export function PasswordChangeForm() {
  const { changePassword, logout } = useAuth();
  const navigate = useNavigate();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const busy = useRef(false), mounted = useRef(true);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (busy.current) return;
    setError(null);
    if (!currentPassword || Array.from(newPassword).length < 8 || new TextEncoder().encode(newPassword).length > 72 || newPassword !== confirmation) {
      setError("Enter your current password and matching new passwords (at least 8 characters, at most 72 UTF-8 bytes).");
      return;
    }
    busy.current = true;
    setPending(true);
    try { await changePassword(currentPassword, newPassword); }
    catch {
      if (mounted.current) setError("Could not change your password. Check your current password and session, then retry manually.");
      return;
    } finally {
      busy.current = false;
      if (mounted.current) setPending(false);
    }
    const visible = mounted.current;
    if (visible) { setCurrentPassword(""); setNewPassword(""); setConfirmation(""); }
    logout();
    if (visible) navigate("/login", { replace: true, state: { passwordChanged: true } });
  };
  return <details className="rounded border border-terminal-border p-3">
    <summary className="cursor-pointer text-sm">Change password</summary>
    <section aria-label="Change password" className="mt-3 space-y-3">
      <p className="text-sm text-terminal-muted">Change the password for your signed-in account by verifying your current password.</p>
      <form onSubmit={event => void submit(event)} className="max-w-xl space-y-3" aria-busy={pending}>
        <label className="block space-y-1"><span>Current password</span><input type="password" className={AUTH_INPUT_CLASS} value={currentPassword} onChange={event => setCurrentPassword(event.target.value)} autoComplete="current-password" disabled={pending} /></label>
        <label className="block space-y-1"><span>New password</span><input type="password" className={AUTH_INPUT_CLASS} value={newPassword} onChange={event => setNewPassword(event.target.value)} autoComplete="new-password" disabled={pending} /></label>
        <label className="block space-y-1"><span>Confirm new password</span><input type="password" className={AUTH_INPUT_CLASS} value={confirmation} onChange={event => setConfirmation(event.target.value)} autoComplete="new-password" disabled={pending} /></label>
        <p className="text-xs leading-5 text-terminal-muted">At least 8 characters, at most 72 UTF-8 bytes. Success signs this browser out and revokes stored refresh tokens and agent connections. Existing access tokens expire within their normal 15-minute lifetime.</p>
        {error && <p role="alert" className="text-sm text-terminal-neg">{error}</p>}
        <button type="submit" className={AUTH_BUTTON_CLASS} disabled={pending}>{pending ? "Changing password…" : "Change password and sign out"}</button>
      </form>
    </section>
  </details>;
}
