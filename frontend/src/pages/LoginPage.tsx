import { FormEvent, useState } from "react";
import { ArrowRight, Headset, LockKeyhole, Mail } from "lucide-react";

import { getCurrentUser, login } from "../api/client";
import { useAuthStore } from "../store/auth";

export default function LoginPage() {
  const setSession = useAuthStore((state) => state.setSession);
  const [email, setEmail] = useState("admin@unifieddesk.demo");
  const [password, setPassword] = useState("ChangeMe123!");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const session = await login(email, password);
      const user = await getCurrentUser(session.access_token);
      setSession(session.access_token, user);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to sign in");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-shell">
      <section className="login-aside">
        <div className="brand-lockup">
          <span className="brand-mark"><Headset size={21} /></span>
          <span>unified<span className="brand-accent">desk</span></span>
        </div>
        <div className="login-pitch">
          <div className="eyebrow"><span className="eyebrow-dot" /> CUSTOMER OPERATIONS PLATFORM</div>
          <h1>Every conversation.<br /><span>One clear view.</span></h1>
          <p>Bring customer messages, agent workflows, and team context into one focused workspace.</p>
          <div className="login-proof">
            <div className="proof-avatars"><i>AM</i><i>SK</i><i>JD</i><i>+8</i></div>
            <span>One workspace for your support team</span>
          </div>
        </div>
        <div className="aside-footer">UNIFIEDDESK · SUPPORT WORKSPACE</div>
      </section>

      <section className="login-panel">
        <div className="login-form-wrap">
          <div className="mobile-brand brand-lockup">
            <span className="brand-mark"><Headset size={21} /></span>
            <span>unified<span className="brand-accent">desk</span></span>
          </div>
          <div className="form-heading">
            <div className="eyebrow">WELCOME BACK</div>
            <h2>Sign in to your workspace</h2>
            <p>Use your UnifiedDesk demo account to continue.</p>
          </div>
          <form onSubmit={handleSubmit} className="login-form">
            <label>
              <span>Work email</span>
              <div className="input-wrap"><Mail size={17} /><input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="username" /></div>
            </label>
            <label>
              <span>Password</span>
              <div className="input-wrap"><LockKeyhole size={17} /><input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required autoComplete="current-password" /></div>
            </label>
            {error && <div className="form-error" role="alert">{error}</div>}
            <button className="primary-button login-submit" disabled={loading}>
              {loading ? "Signing in…" : "Sign in"} <ArrowRight size={17} />
            </button>
          </form>
          <div className="demo-hint">
            <span className="hint-dot" />
            <div><strong>Demo credentials prefilled</strong><small>Change them if your local seed password differs.</small></div>
          </div>
          <div className="login-legal">Independent portfolio project · Not affiliated with any third-party platform</div>
        </div>
      </section>
    </main>
  );
}
