import { useMutation } from "@tanstack/react-query";

import { api } from "../api.js";

export default function LoginPage() {
  const login = useMutation({
    mutationFn: (form) => api("/login", { method: "POST", body: form }),
    onSuccess: (data) => {
      sessionStorage.setItem("token", data.access_token);
      window.location.reload();
    },
  });

  function handleSubmit(event) {
    event.preventDefault();
    login.mutate(new URLSearchParams(new FormData(event.target)));
  }

  return (
    <form className="card login" onSubmit={handleSubmit}>
      <h1>Claims CRM</h1>
      <label>Username <input name="username" required autoFocus /></label>
      <label>Password <input name="password" type="password" required /></label>
      {login.error && <p className="error">{login.error.message}</p>}
      <button disabled={login.isPending}>Sign in</button>
    </form>
  );
}