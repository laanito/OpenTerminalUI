import { Link } from "react-router-dom";
import { AuthFrame } from "../../components/auth/AuthFrame";

export function ForgotAccessPage() {
  return <AuthFrame title="Forgot access" description="Self-service password recovery is unavailable on this host.">
    <p className="text-sm leading-6 text-terminal-muted">Contact the host administrator to recover access after they verify your identity.</p>
    <p className="text-sm leading-6 text-terminal-muted">If you can sign in and know your current password, use Change password in Account.</p>
    <nav aria-label="Account access" className="flex flex-wrap gap-3 text-sm"><Link to="/login" className="text-terminal-accent underline">Back to Login</Link><Link to="/account" className="text-terminal-accent underline">Open Account</Link></nav>
  </AuthFrame>;
}
