import { useState } from "react";
import type { SubmitEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import type { Role } from "../api/client";
import { useAuth } from "../auth";

function field(form: FormData, name: string): string {
  const v = form.get(name);
  return typeof v === "string" ? v : "";
}

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    const err = await login(field(form, "email"), field(form, "password"));
    setBusy(false);
    if (err !== null) setError(err);
    else void navigate("/");
  }

  return (
    <section className="narrow">
      <h1>Log in</h1>
      <form onSubmit={(e) => void onSubmit(e)} className="stack">
        <label>
          Email
          <input name="email" type="email" autoComplete="email" required />
        </label>
        <label>
          Password
          <input name="password" type="password" autoComplete="current-password" required />
        </label>
        {error ? (
          <p className="error" role="alert">
            {error}
          </p>
        ) : null}
        <button type="submit" disabled={busy}>
          Log in
        </button>
      </form>
      <p>
        No account? <Link to="/register">Create one</Link>
      </p>
    </section>
  );
}

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const role: Role = field(form, "role") === "lister" ? "lister" : "renter";
    setBusy(true);
    const err = await register({
      email: field(form, "email"),
      password: field(form, "password"),
      display_name: field(form, "display_name"),
      role,
    });
    setBusy(false);
    if (err !== null) setError(err);
    else void navigate(role === "lister" ? "/lister/new" : "/");
  }

  return (
    <section className="narrow">
      <h1>Create an account</h1>
      <form onSubmit={(e) => void onSubmit(e)} className="stack">
        <fieldset>
          <legend>I want to</legend>
          <label className="checkbox">
            <input type="radio" name="role" value="renter" defaultChecked />
            Rent a flat (renter)
          </label>
          <label className="checkbox">
            <input type="radio" name="role" value="lister" />
            List a flat (landlord or agent)
          </label>
        </fieldset>
        <label>
          Name
          <input name="display_name" autoComplete="name" required maxLength={80} />
        </label>
        <label>
          Email
          <input name="email" type="email" autoComplete="email" required />
        </label>
        <label>
          Password (at least 10 characters)
          <input
            name="password"
            type="password"
            autoComplete="new-password"
            required
            minLength={10}
            maxLength={128}
          />
        </label>
        {error ? (
          <p className="error" role="alert">
            {error}
          </p>
        ) : null}
        <button type="submit" disabled={busy}>
          Create account
        </button>
      </form>
      <p>
        Already registered? <Link to="/login">Log in</Link>
      </p>
    </section>
  );
}
